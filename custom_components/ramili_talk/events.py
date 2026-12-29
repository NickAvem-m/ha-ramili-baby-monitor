"""Local Ramili alerts from the paired Tuya Local profiles."""

import re
from time import time


# The suffixes come from Tuya Local's unique_id(), independent of entity names.
_EVENTS = {
    "ring": ("-event_vyzov_s_kamery", "Нажата кнопка вызова"),
    "motion": ("-event_dvizhenie_v_kadre", "Обнаружено движение"),
    "sound": ("-event_obnaruzhen_zvuk", "Обнаружен звук"),
    "cry": ("-event_obnaruzhen_plach", "Обнаружен плач"),
}


def _epoch(state):
    """Extract only the device time, as in the event-alert blueprint."""
    if state is None or state.state in ("unknown", "unavailable"):
        return 0
    attrs = state.attributes
    try:
        if attrs.get("event_type") in ("ring", "motion", "missed"):
            clock = b"".join(
                int(attrs[f"clock_{i}"]).to_bytes(6, "little") for i in range(5)
            )
            match = re.search(rb'"time":([0-9]{10}),', clock)
            return int(match[1]) if match else 0
        if attrs.get("event_type") in ("sound", "cry"):
            return int(attrs["reported_at"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return 0
    return 0


class _History:
    """Track a single camera and event kind across reconnects and renames."""

    def __init__(self, started):
        self.seen = int(started) - 1
        self.sent = 0

    def remember(self, state, now):
        stamp = _epoch(state)
        if self.seen < stamp <= now + 5:
            self.seen = stamp

    def accept(self, kind, old, new, now):
        # A restore or reconnect can set a fresh HA timestamp on an old report.
        self.remember(old, now)
        previous = self.seen
        self.remember(new, now)
        if (old is None or old.state == "unavailable" or new is None
                or old.state == new.state or new.attributes.get("event_type") != kind):
            return False
        if (self.seen <= previous or self.seen <= self.sent
                or now - self.seen > (20 if kind == "ring" else 45)
                or now - self.sent < 5):
            return False
        self.sent = now
        return True


def _low_battery(old, new, powered, threshold):
    """Return the new level only on a known downward crossing, unplugged."""
    if powered != "off":
        return None
    try:
        limit = float(threshold)
    except (ValueError, TypeError):
        limit = 20
    if not 10 <= limit <= 50:  # Profile range for DP 147
        limit = 20
    try:
        before, level = float(old), float(new)
    except (ValueError, TypeError):
        return None
    # A single sample may cross both thresholds. Deliver one critical alert.
    crossed = level <= limit < before or level <= 10 < before
    return int(level) if 0 <= level < before <= 100 and crossed else None


def _threshold(options, slot, record, camera_level):
    """Apply a local alert override only to its original camera pair."""
    prefs = options.get("monitor", {}).get(slot, {})
    if prefs.get("binding") == record:
        return prefs.get("status", {}).get("battery", camera_level)
    return camera_level


def setup_events(hass, entry, deliver):
    """Subscribe after HA startup and return a synchronous unload callback."""
    from homeassistant.core import async_noop, callback
    from homeassistant.helpers import entity_registry as er
    from homeassistant.helpers.event import async_track_state_change_event
    from homeassistant.helpers.start import async_at_started

    from .roles import ROLES
    from .camera_slots import valid_slot, model_for
    from .settings import profile_suffix, resolve

    registry = er.async_get(hass)
    cameras = entry.data["cameras"]
    profiles = {kind: ("event", suffix) for kind, (suffix, _) in _EVENTS.items()}
    profiles.update({key: ROLES[key] for key in ("battery", "powered", "threshold")})
    for kind, role in (("motion", "motion"), ("sound", "sound"), ("cry", "crying")):
        profiles[f"enabled_{kind}"] = ROLES[role]
    sources = {}
    history = {}
    pending = set()
    closed = False
    stop_states = stop_registry = async_noop

    def entity_id(local, kind, model):
        domain, suffix = profiles[kind]
        return registry.async_get_entity_id(domain, "tuya_local", local.unique_id + profile_suffix(cameras[model], suffix))

    @callback
    def changed(event):
        data = event.data
        eid = data["entity_id"]
        if closed or hass.is_stopping or eid not in sources:
            return
        model, kind = sources[eid]
        try:
            targets, local, _ = resolve(hass, model, cameras[model])
        except (ValueError, KeyError):
            return
        speaker = registry.async_get(targets["volume"])

        def sibling(role):
            current = entity_id(local, role, model)
            item = registry.async_get(current) if current else None
            if (item and not item.disabled_by and item.config_entry_id == local.entry_id
                    and speaker.device_id and item.device_id == speaker.device_id):
                return current
            return None

        def value(role):
            if (related := sibling(role)) and (state := hass.states.get(related)):
                return state.state
            return None

        if sibling(kind) != eid:
            return
        old, new = data["old_state"], data["new_state"]
        if kind == "battery":
            if (old is None or new is None
                    or old.attributes.get("restored") or new.attributes.get("restored")):
                return
            threshold = _threshold(entry.options, model, cameras[model], value("threshold"))
            level = _low_battery(old.state, new.state, value("powered"), threshold)
            if level is None:
                return
            if level <= 10:
                kind = "critical"
            title = "Критический заряд" if kind == "critical" else "Низкий заряд"
            message = f"Осталось {level} %. Подключите камеру к питанию."
        else:
            if kind != "ring" and value(f"enabled_{kind}") != "on":
                history[model, kind].remember(new, time())
                return
            if not history[model, kind].accept(kind, old, new, time()):
                return
            title = "Вызов" if kind == "ring" else "Видеоняня"
            message = _EVENTS[kind][1]

        tag = f"ramili_{model.lower()}_{kind}"
        if kind == "ring":
            tag = f"ramili_call_{model.lower()}_{_epoch(new)}"
        task = hass.async_create_task(deliver(model, kind, f"{title} · {model}", message, tag))
        pending.add(task)
        task.add_done_callback(pending.discard)

    @callback
    def refresh(event=None):
        nonlocal sources, stop_states
        if closed or (event and not event.data["entity_id"].startswith(("event.", "sensor."))):
            return
        updated = {}
        now = time()
        for model, record in cameras.items():
            local = hass.config_entries.async_get_entry(record["entry"])
            if not valid_slot(model) or not local or not local.unique_id:
                continue
            for kind in _EVENTS:
                if eid := entity_id(local, kind, model):
                    updated[eid] = (model, kind)
                    if eid not in sources:
                        tracker = history.setdefault((model, kind), _History(now))
                        tracker.remember(hass.states.get(eid), now)
            if model_for(model) == "VRC400" and (eid := entity_id(local, "battery", model)):
                updated[eid] = (model, "battery")
        if updated != sources:
            stop_states()
            sources = updated
            stop_states = async_track_state_change_event(hass, sources, changed)

    @callback
    def start(_hass):
        nonlocal stop_registry
        if not closed:
            stop_registry = hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, refresh)
            refresh()

    stop_start = async_at_started(hass, start)

    @callback
    def unsubscribe():
        nonlocal closed
        if closed:
            return
        closed = True
        stop_start()
        stop_registry()
        stop_states()
        for task in pending:
            task.cancel()

    return unsubscribe
