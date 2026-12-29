"""Opt-in checks of HA states and bounded night light and lullaby timers."""

import asyncio
from datetime import timedelta
import logging
from math import ceil, isfinite
import time

_LOGGER = logging.getLogger(__name__)

_RESTORE_WAIT = 120
_MAX_OVERDUE = 300


def _value(state):
    if (state is None or state.state in ("unknown", "unavailable")
            or state.attributes.get("restored")):
        return None
    return state.state


def _reading(state, kind):
    """Use HA's display units, including temperatures converted from the camera."""
    try:
        value = float(_value(state))
    except (ValueError, TypeError):
        return None
    if not isfinite(value) or state.attributes.get("device_class") != kind:
        return None
    unit = state.attributes.get("unit_of_measurement")
    if kind == "humidity":
        return value if unit == "%" and 0 <= value <= 100 else None
    if unit in ("°F", "F"):
        return (value - 32) / 1.8
    if unit == "K":
        return value - 273.15
    return value if unit in ("°C", "C") else None


class _Alarm:
    """Commit a change only after one continuous period in the new state."""

    def __init__(self):
        self.active = 0
        self.pending = None
        self.since = 0

    def update(self, target, now, delay):
        if target is None or target == self.active:
            self.pending = None
        elif target != self.pending:
            self.pending, self.since = target, now
        elif now - self.since >= delay:
            self.active, self.pending = target, None
            return True
        return False

    def climate(self, value, low, high, margin):
        if value is None:
            return None
        if value < low or (self.active == -1 and value < low + margin):
            return -1
        if value > high or (self.active == 1 and value > high - margin):
            return 1
        return 0


class _Timer:
    """Dim in bounded steps. A manual brightness change ends the fade."""

    def __init__(self, now, duration, fade, *, entity, manual=False):
        self.end = now + duration * 60
        self.deadline = time.time() + duration * 60
        self.entity = entity
        self.manual = manual
        self.restoring = False
        self.consumed = False
        self.fade = fade * 60
        self.last = None
        self.initial = None
        self.next_step = now
        self.task = None

    @classmethod
    def restore(cls, saved, now, key, prefs):
        """Recover only a bounded switch-off, never a turn-on or a dimming step."""
        if not isinstance(saved, dict):
            return None
        end = saved.get("deadline")
        entity = saved.get("entity")
        manual = saved.get("manual")
        if (type(end) not in (int, float) or not isinstance(entity, str) or not entity
                or type(manual) is not bool or (manual and key != "lullaby")
                or (not manual and (not prefs.get(key) or saved.get("minutes") != prefs[key]))):
            return None
        stamp = time.time()
        if not stamp - _MAX_OVERDUE <= end <= stamp + 60 * (180 if manual else prefs[key]):
            return None
        timer = cls(now, 0, 0, entity=entity, manual=manual)
        timer.end = now + (end - stamp)
        timer.deadline = end
        timer.restoring = True
        return timer

    def brightness(self, state, now):
        left = self.end - now
        if not (0 < left <= self.fade) or now < self.next_step:
            return None
        current = state.attributes.get("brightness")
        if (type(current) is not int or not 1 <= current <= 255
                or state.attributes.get("effect") not in (None, "Постоянный свет", "Steady")
                or (self.last is not None and abs(current - self.last) > 2)):
            self.fade = 0
            return None
        if self.initial is None:
            self.initial = current
        target = max(1, round(self.initial * left / self.fade))
        if target >= current:
            return None
        self.next_step = now + max(5, self.fade / 20)
        self.last = target
        return target


def _messages(key, value, active, en):
    if key == "power":
        if en:
            return "External power", "Power disconnected." if active else "Power restored."
        return "Внешнее питание", "Питание отключено." if active else "Питание восстановлено."
    if key in ("onvif", "tuya"):
        title = "ONVIF" if key == "onvif" else "Tuya Local"
        if en:
            return title, "Connection lost." if active else "Connection restored."
        return title, "Связь потеряна." if active else "Связь восстановлена."
    if key == "temperature":
        title, unit = ("Temperature" if en else "Температура"), "°C"
    else:
        title, unit = ("Humidity" if en else "Влажность"), "%"
    english = {-1: "below the limit", 0: "back in range", 1: "above the limit"}
    russian = {-1: "ниже минимума", 0: "снова в норме", 1: "выше максимума"}
    return title, f"{value:.1f} {unit}, {(english if en else russian)[active]}."


def _watch(hass, entry, manager, slot, saved, save, flush):
    from homeassistant.core import async_noop, callback
    from homeassistant.helpers import entity_registry as er
    from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
    from homeassistant.helpers.start import async_at_started

    from .recipients import destinations, push_monitor
    from .roles import dashboard_entities
    from .transport import LanError

    record = entry.data["cameras"][slot]
    original = entry.options.get("monitor", {}).get(slot)
    prefs = original if original and original.get("binding") == record else {}
    status = prefs.get("status", {})
    climate = prefs.get("climate", {})
    timers = prefs.get("timers", {})
    phones = entry.options.get("phones", ())
    alarms = {key: {phone["phone"]: _Alarm() for phone in phones}
              for key in ("onvif", "tuya", "power", "temperature", "humidity")
              if phones and (status.get(key) or climate.get(key))}
    registry = er.async_get(hass)
    entities = {}
    countdowns = {}
    tasks = set()
    stop_states = stop_registry = stop_tick = async_noop
    ready = resume = restore_until = 0
    private = closed = power_seen = False

    def current():
        return (not closed and not hass.is_stopping and manager.available
                and entry.data["cameras"].get(slot) == record
                and entry.options.get("monitor", {}).get(slot) == original)

    def state(key):
        return hass.states.get(entities[key]) if key in entities else None

    def identity(key):
        row = registry.async_get(entities[key]) if key in entities else None
        return row.id if row and not row.disabled_by else None

    def persist():
        active = {
            key: {"deadline": t.deadline, "entity": t.entity, "manual": t.manual,
                  "minutes": 0 if t.manual else timers[key]}
            for key, t in countdowns.items() if not t.consumed
        }
        save(slot, {"binding": dict(record), **active} if active else None)

    if isinstance(saved, dict) and saved.get("binding") == record:
        for key in ("nightlight", "lullaby"):
            if timer := _Timer.restore(saved.get(key), hass.loop.time(), key, timers):
                countdowns[key] = timer
    persist()

    def spawn(coroutine):
        task = hass.async_create_task(coroutine)
        tasks.add(task)
        task.add_done_callback(tasks.discard)
        return task

    def cancel(key):
        timer = countdowns.pop(key, None)
        if timer and timer.task and not timer.task.done():
            timer.task.cancel()
        if timer:
            persist()
            schedule()

    def schedule():
        nonlocal stop_tick
        if alarms or timers.get("nightlight") or timers.get("lullaby") or countdowns:
            if stop_tick is async_noop:
                stop_tick = async_track_time_interval(hass, tick, timedelta(seconds=5))
        elif stop_tick is not async_noop:
            stop_tick()
            stop_tick = async_noop

    def arm(key, minutes, *, manual=False):
        target = identity(key)
        if not target:
            raise LanError("timer_unavailable")
        cancel(key)
        fade = timers.get("fade", 0) if key == "nightlight" else 0
        countdowns[key] = _Timer(hass.loop.time(), minutes, fade, entity=target, manual=manual)
        persist()
        schedule()

    def set_default(minutes):
        """Update the same option used by the options flow, without a reload."""
        nonlocal original, timers
        if minutes == timers.get("lullaby", 0):
            return
        mode = manager.notification_mode
        options = entry.options
        if mode is not None and mode._prefs != options:
            raise LanError("timer_unavailable")
        monitors = dict(options.get("monitor", {}))
        monitors[slot] = {**prefs, "binding": dict(record), "timers": {**timers, "lullaby": minutes}}
        hass.config_entries.async_update_entry(entry, options={**options, "monitor": monitors})
        original = entry.options["monitor"][slot]
        timers = original["timers"]
        if mode is not None:
            mode._prefs = entry.options
        schedule()

    @callback
    def lullaby_timer(minutes=None, *, default_minutes=None):
        """Change future playback while stopped, or this countdown while playing."""
        if (not current() or (minutes is not None and default_minutes is not None)
                or (minutes is not None and (type(minutes) is not int or not 0 <= minutes <= 180))
                or (default_minutes is not None and
                    (type(default_minutes) is not int or not 0 <= default_minutes <= 720))):
            raise LanError("timer_unavailable")
        if minutes == 0:
            cancel("lullaby")
        elif minutes is not None or default_minutes is not None:
            expected = "off" if default_minutes is not None else "on"
            if (manager.is_talking(slot) or hass.loop.time() < resume
                    or _value(state("privacy")) != "off" or _value(state("lullaby")) != expected):
                raise LanError("timer_unavailable")
            manager.targets(slot)
            roles = dashboard_entities(hass, record, lambda *_: True)
            if any(not identity(key) or roles.get(key) != entities.get(key) for key in ("privacy", "lullaby")):
                raise LanError("timer_unavailable")
            if default_minutes is not None:
                set_default(default_minutes)
            else:
                arm("lullaby", minutes, manual=True)
        timer = countdowns.get("lullaby")
        return {
            "remaining": max(0, ceil(timer.end - hass.loop.time())) if timer else 0,
            "default_minutes": timers.get("lullaby", 0),
        }

    manager.lullaby_timers[slot] = lullaby_timer

    def check(now):
        nonlocal power_seen
        mode = manager.notification_mode
        if now < ready or not alarms:
            return
        # A phone joining later has its own delay and never inherits a recovery.
        selection = mode._active() if mode else None
        enabled = {phone["phone"] for phone in phones
                   if any(destinations([phone], selection, registry, hass.states))}
        for key, per_phone in alarms.items():
            if key in ("onvif", "tuya"):
                value = _value(state("camera" if key == "onvif" else "volume"))
                target = int(value is None or value == "off")
                if key == "onvif" and _value(state("onvif")) == "off":
                    target = None
                kind, delay = "connectivity", status["seconds"]
            elif key == "power":
                # A portable monitor can legitimately start unplugged. A missing
                # Tuya state or a reboot is not proof of an unplug event.
                value = _value(state("powered"))
                power_seen = power_seen or value == "on"
                target = int(value == "off") if power_seen and value in ("on", "off") else None
                kind, delay = "connectivity", status["seconds"]
            else:
                value = _reading(state(key), key)
                kind, delay = "climate", climate["minutes"] * 60
            notices = {}
            for phone in phones:
                ref = phone["phone"]
                alarm = per_phone[ref]
                if ref not in enabled:
                    alarm.pending = None
                    continue
                if kind == "climate":
                    target = alarm.climate(value, climate[key + "_min"], climate[key + "_max"],
                                           1 if key == "temperature" else 3)
                if alarm.update(target, now, delay):
                    notices.setdefault(target, []).append(phone)
            for change, targets in notices.items():
                notices_by_locale = [_messages(key, value, change, en) for en in (False, True)]
                title, body = notices_by_locale[(hass.config.language or "en").lower().split("-")[0] != "ru"]
                phrases = tuple(f"{name}. {text}" for name, text in notices_by_locale)
                tag = f"ramili_{slot.lower()}_{key}"
                if len(targets) == len(phones):
                    spawn(mode.async_deliver_monitor(slot, kind, title, body, tag, phrases=phrases))
                else:
                    spawn(push_monitor(hass, registry, {**entry.options, "phones": targets},
                                       mode._active, kind, title, body, model=slot, tag=tag, phrases=phrases))

    async def command(key, timer, level):
        """Recheck the pair and device identity immediately before any write."""
        if (not current() or countdowns.get(key) is not timer or manager.is_talking(slot)
                or _value(state("privacy")) != "off" or _value(state(key)) != "on"):
            return
        try:
            if level is None:
                # Consume the stored deadline before dispatch, including on an
                # interrupted or unacknowledged turn-off. Never replay a command.
                timer.consumed = True
                persist()
                await flush()
                if (not current() or countdowns.get(key) is not timer or manager.is_talking(slot)
                        or _value(state("privacy")) != "off" or _value(state(key)) != "on"):
                    return
            manager.targets(slot)
            roles = dashboard_entities(hass, record, lambda *_: True)
            if (not roles.get(key) or roles[key] != entities.get(key)
                    or roles.get("privacy") != entities.get("privacy") or identity(key) != timer.entity):
                return
            domain = "light" if key == "nightlight" else "switch"
            action = "turn_off" if level is None else "turn_on"
            data = {} if level is None else {"brightness": level}
            async with asyncio.timeout(10):
                await hass.services.async_call(
                    domain, action, data, target={"entity_id": roles[key]}, blocking=True,
                )
        except LanError:
            if countdowns.get(key) is timer:
                countdowns.pop(key)
                persist()
                schedule()
            _LOGGER.warning("Ramili timer stopped because the camera pair changed")
        except Exception:
            _LOGGER.warning("Ramili %s timer command failed on %s", key, slot)
            timer.fade = 0
        finally:
            if level is None and countdowns.get(key) is timer:
                countdowns.pop(key)
                persist()
                schedule()

    @callback
    def tick(_event=None):
        nonlocal private, resume
        if not current():
            return
        now = hass.loop.time()
        privacy = _value(state("privacy"))
        if privacy is not None:
            private = privacy == "on"
        if manager.is_talking(slot):
            # The local profile may disappear and return during the handover.
            resume = now + 15
        if private or now < resume:
            for per_phone in alarms.values():
                for alarm in per_phone.values():
                    alarm.pending = None
            if private:
                for key in list(countdowns):
                    cancel(key)
            return
        check(now)
        for key, timer in list(countdowns.items()):
            item = state(key)
            ref = identity(key)
            if timer.restoring:
                if (now > timer.end + _MAX_OVERDUE or now > restore_until
                        or _value(item) == "off" or (ref is not None and ref != timer.entity)):
                    cancel(key)
                    continue
                if privacy != "off" or _value(item) != "on" or not ref:
                    continue
                timer.restoring = False
            if privacy != "off" or _value(item) != "on" or ref != timer.entity:
                cancel(key)
            elif not timer.task or timer.task.done():
                level = timer.brightness(item, now)
                if now >= timer.end or level is not None:
                    timer.task = spawn(command(key, timer, level))

    @callback
    def changed(event):
        if not current():
            return
        data = event.data
        for key in ("nightlight", "lullaby"):
            if data["entity_id"] != entities.get(key):
                continue
            old, new = _value(data["old_state"]), _value(data["new_state"])
            if new == "off" or (old == "off" and new == "on"):
                cancel(key)
            if (timers.get(key) and old == "off" and new == "on" and not manager.is_talking(slot)
                    and identity(key) and _value(state("privacy")) == "off"):
                arm(key, timers[key])
        tick()

    @callback
    def refresh(_event=None):
        nonlocal entities, stop_states
        if not current():
            return
        roles = dashboard_entities(hass, record, lambda *_: True)
        updated = {key: roles[key] for key in (
            "nightlight", "lullaby", "onvif", "powered", "privacy", "temperature", "humidity"
        ) if key in roles}
        # A missing speaker must not hide an otherwise healthy ONVIF camera.
        for key in ("camera", "volume", "temperature", "humidity"):
            ref = record[key] if key in ("camera", "volume") else climate.get(key + "_source")
            if ref:
                updated.pop(key, None)
                row = registry.async_get(ref)
                if row and row.id == ref and not row.disabled_by:
                    updated[key] = row.entity_id
        if updated != entities:
            stop_states()
            entities = updated
            stop_states = (async_track_state_change_event(hass, set(entities.values()), changed)
                           if entities else async_noop)
        tick()

    @callback
    def start(_hass):
        nonlocal stop_registry, ready, restore_until
        if not current():
            return
        ready = hass.loop.time() + 60
        restore_until = hass.loop.time() + _RESTORE_WAIT
        stop_registry = hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, refresh)
        schedule()
        refresh()

    stop_start = async_at_started(hass, start)

    @callback
    def stop():
        nonlocal closed
        if closed:
            return
        closed = True
        stop_start()
        stop_tick()
        stop_states()
        stop_registry()
        for task in tasks:
            task.cancel()
        countdowns.clear()

    return stop


async def setup_monitoring(hass, entry, manager):
    """Keep local deadlines separate from settings, credentials and pairing data."""
    from homeassistant.helpers.storage import Store

    from .camera_slots import valid_slot
    from .settings import DOMAIN

    store = Store(hass, 1, f"{DOMAIN}.timers.{entry.entry_id}", private=True, atomic_writes=True)
    loaded = await store.async_load()
    saved = dict(loaded) if isinstance(loaded, dict) else {}
    dirty = False
    flushing = asyncio.Lock()

    def save(slot, row):
        nonlocal dirty
        if row is None:
            if slot not in saved:
                return
            del saved[slot]
        elif saved.get(slot) == row:
            return
        else:
            saved[slot] = row
        dirty = True
        # Coalesce simultaneous changes and register HA's final-write listener.
        store.async_delay_save(saved.copy, 0)

    async def flush():
        nonlocal dirty
        async with flushing:
            if dirty:
                dirty = False
                await store.async_save(saved.copy())

    manager.flush_timers = flush
    manager.lullaby_timers = {}
    stops = []
    for slot in entry.data["cameras"]:
        if valid_slot(slot):
            stops.append(_watch(hass, entry, manager, slot, saved.get(slot), save, flush))
    for slot in saved.keys() - manager.lullaby_timers.keys():
        save(slot, None)

    def stop():
        for remove in stops:
            remove()
        manager.lullaby_timers.clear()

    return stop
