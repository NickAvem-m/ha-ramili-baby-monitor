"""Coordinate camera controls, talkback and alerts for Ramili baby monitors."""

import asyncio
from contextlib import suppress
import hashlib
import logging
import secrets
import socket

import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.storage import Store

from .camera_slots import valid_slot
from .settings import DOMAIN, integration_title, resolve
from .pairing import Pairing, PairingError
from .transport import LanError, LanTalk

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

DEFAULT_TALK_VOLUME = 7
_LOGGER = logging.getLogger(__name__)


class RamiliCoordinator:
    def __init__(self, hass, config, talk_volumes=None):
        self.cameras = config["cameras"]
        self.talk_volumes = dict(talk_volumes or {})
        self.hass = hass
        self.store = Store(hass, 1, DOMAIN, private=True)
        self.profiles = {}
        self.pair = None
        self.owner = None
        self.expiry = None
        self.pair_lock = asyncio.Lock()
        self.call = None
        self.ptz = {}
        self.lullaby_timers = {}
        self.climate_graphs = {}
        self.times = {}
        self.notification_mode = None
        self.available = True
        self.stopping = False

    def is_talking(self, model):
        """Keep timers on other cameras independent during a Tuya handover."""
        return self.call is not None and self.call[2] == model

    def _resolve(self, model):
        try:
            targets, local, cfg = resolve(self.hass, model, self.cameras[model])
            # Reconfiguration of another Tuya Local entry must not make
            # two slots control the same device, even after setup.
            for slot, record in self.cameras.items():
                if slot == model:
                    continue
                other = self.hass.config_entries.async_get_entry(record["entry"])
                if other and (other.unique_id == local.unique_id
                              or other.options.get("host", other.data.get("host")) == cfg["host"]):
                    raise LanError("camera_changed")
            return targets, local, cfg
        except (ValueError, KeyError) as exc:
            raise LanError("camera_unavailable") from exc

    def targets(self, model):
        return self._resolve(model)[0]

    def camera(self, model):
        return self._resolve(model)[1:]

    def visible_targets(self, conn):
        check = conn.user.permissions.check_entity
        result = {}
        for model in self.cameras:
            try:
                targets = self.targets(model)
            except LanError:
                continue
            if check(targets["camera"], POLICY_CONTROL):
                result[model] = {key: eid for key, eid in targets.items()
                                 if check(eid, POLICY_CONTROL)}
        return result

    def ids(self):
        return {model: self.camera(model)[1]["device_id"] for model in self.cameras}

    def profile(self, model):
        p = self.profiles.get(model)
        if p:
            device = self.camera(model)[1]["device_id"]
            if p["binding"] == hashlib.sha256(device.encode()).hexdigest():
                return p
        return None

    def pairing_status(self, model):
        """Check the saved grant against the current camera without using the cloud."""
        try:
            self._resolve(model)
            return bool(self.profile(model))
        except (LanError, KeyError, TypeError):
            return None

    async def forget_login(self):
        if self.expiry:
            self.expiry.cancel()
            self.expiry = None
        pair, self.pair, self.owner = self.pair, None, None
        if pair:
            await pair.close()

    async def expire(self, pair):
        async with self.pair_lock:
            if self.pair is pair:
                await self.forget_login()

    async def login(self, conn, msg):
        if not conn.user.is_admin:
            raise LanError("admin_required")
        async with self.pair_lock:
            if self.call:
                raise LanError("busy")
            if msg["type"] == DOMAIN + "/qr":
                if self.owner is not None and self.owner is not conn:
                    raise LanError("busy")
                await self.forget_login()
                ids = self.ids()
                self.pair = pair = Pairing(msg["region"], ids)
                self.owner = conn
                self.pair_ids = ids
                self.expiry = self.hass.loop.call_later(
                    110, lambda: self.hass.async_create_task(self.expire(pair))
                )
                try:
                    return {"image": await pair.qr()}
                except BaseException:
                    await self.forget_login()
                    raise
            if self.owner is not conn or not self.pair:
                raise LanError("qr_expired")
            if msg["type"] == DOMAIN + "/cancel":
                await self.forget_login()
                return {"ok": True}
            try:
                result = await self.pair.poll()
                if result is None:
                    return {"paired": False}
                if self.ids() != self.pair_ids or set(result) != set(self.cameras):
                    raise LanError("camera_changed")
                profiles = {}
                for model, p in result.items():
                    profiles[model] = {
                        "uid": p["uid"], "auth": p["auth"], "moto_id": p["moto_id"],
                        "binding": hashlib.sha256(self.pair_ids[model].encode()).hexdigest(),
                    }
                await self.store.async_save(profiles)
                self.profiles = profiles
            except BaseException:
                await self.forget_login()
                raise
            await self.forget_login()
            return {"paired": True}

    async def restore(self, entry):
        manager = self.hass.config_entries
        for delay in (0, 1, 3):
            if delay:
                await asyncio.sleep(delay)
            if self.stopping or entry.disabled_by or manager.async_get_entry(entry.entry_id) is not entry:
                return
            if entry.state in (ConfigEntryState.LOADED, ConfigEntryState.SETUP_RETRY):
                return
            try:
                if entry.state == ConfigEntryState.NOT_LOADED:
                    await manager.async_setup(entry.entry_id)
                elif entry.state == ConfigEntryState.SETUP_ERROR:
                    await manager.async_reload(entry.entry_id)
            except Exception:
                continue
        if entry.state != ConfigEntryState.LOADED:
            _LOGGER.error("Tuya Local camera has not resumed after talk")

    def volume_level(self, entity_id, entry):
        """Read only this camera's Tuya Local number. Never assume a missing level."""
        item = er.async_get(self.hass).async_get(entity_id)
        if (not item or item.platform != "tuya_local" or item.disabled_by
                or item.config_entry_id != entry.entry_id):
            return None
        state = self.hass.states.get(entity_id)
        try:
            level = float(state.state) if state else None
        except (TypeError, ValueError):
            return None
        if level is not None and 1 <= level <= 10 and level.is_integer():
            return int(level)
        return None

    async def set_volume(self, entity_id, entry, level):
        # Tuya Local takes the same lock as pause_target. Never call this
        # while the talk transport owns the socket. Wait for HA's state echo.
        try:
            async with asyncio.timeout(3):
                await self.hass.services.async_call(
                    "number", "set_value", {"value": level},
                    target={"entity_id": entity_id}, blocking=True,
                )
                for _ in range(16):
                    if self.volume_level(entity_id, entry) == level:
                        return True
                    await asyncio.sleep(0.05)
                return self.volume_level(entity_id, entry) == level
        except Exception:
            # A missing reply doesn't mean the camera ignored the write.
            return False

    async def restore_volume(self, entity_id, entry, saved, raised, minimum):
        # A reloaded Tuya Local entry can take a moment to become available.
        # Keep ownership of the session until cleanup is complete.
        for delay in (0.10, 0.40, 1.5, 3.2):
            await asyncio.sleep(delay)
            current = self.volume_level(entity_id, entry)
            if current is None:
                continue
            if current == saved and raised:
                return "restored"
            if current not in (minimum, saved):
                return "manual"
            # Even with a lost ACK on the raise, reassert the saved value if
            # HA still shows it. Never overwrite another selected level.
            if await self.set_volume(entity_id, entry, saved):
                return "restored"
        _LOGGER.warning("Ramili Baby Monitor: talkback: could not confirm volume restore for %s", entity_id)
        return "unconfirmed"

    def pause_target(self, cfg):
        """Use the same pause hook as Tuya Local's connection test."""
        bucket = self.hass.data.get("tuya_local", {}).get(cfg["device_id"], {})
        device = bucket.get("device")
        api = bucket.get("tuyadevice")
        lock = bucket.get("tuyadevicelock")
        if (not device or not api or not isinstance(lock, asyncio.Lock)
                or not callable(getattr(device, "pause", None))
                or not callable(getattr(device, "resume", None))
                or getattr(device, "unique_id", None) != cfg["device_id"]
                or getattr(api, "parent", None) is not None):
            return None
        if lock.locked() or getattr(device, "_temporary_poll", False):
            raise LanError("busy")
        return device, api, lock

    async def open(self, conn, msg):
        model = msg["model"]
        if self.call or self.pair or model in self.ptz:
            raise LanError("busy")
        p = self.profile(model)
        if not p:
            raise LanError("pair_first")
        entry, cfg = self.camera(model)
        if entry.state != ConfigEntryState.LOADED:
            raise LanError("camera_offline")
        target = self.pause_target(cfg)
        peer = LanTalk(cfg["host"], cfg["device_id"], cfg["local_key"], p["uid"], p["auth"], p["moto_id"])
        volume_entity = self.targets(model)["volume"]
        # Keep the threshold fixed until this call has released the camera.
        minimum = self.talk_volumes.get(model, DEFAULT_TALK_VOLUME)
        if type(minimum) is not int or not 0 <= minimum <= 10:
            minimum = 0
        start = self.hass.loop.time()
        times = self.times[model] = {"mode": "pause" if target else "unload"}

        def elapsed():
            return round((self.hass.loop.time() - start) * 1000)

        session = secrets.token_hex(16)
        stop = asyncio.Event()
        ready = self.hass.loop.create_future()
        self.call = (conn, session, model, peer, elapsed, stop)
        conn.subscriptions[session] = stop.set

        async def run():
            acquired = False
            saved = None
            raised = False
            volume = volume_entity
            try:
                if stop.is_set() or ready.cancelled():
                    return
                # The session is reserved, but Tuya Local still owns the
                # socket. Save the original before the first possible write.
                times["volume"] = "unchanged"
                if minimum and conn.user.permissions.check_entity(volume, POLICY_CONTROL):
                    level = self.volume_level(volume, entry)
                    if level is not None and level < minimum:
                        saved = level
                        raised = await self.set_volume(volume, entry, minimum)
                        times["volume"] = "raised" if raised else "no_ack"
                        if not raised:
                            _LOGGER.warning("Ramili Baby Monitor: talkback: volume raise not confirmed for %s", model)
                if stop.is_set() or ready.cancelled():
                    return
                if target:
                    device, api, lock = target
                    async with asyncio.timeout(1):
                        await lock.acquire()
                    acquired = True
                    # Wake a pending receive before pause() closes the socket.
                    # Otherwise Linux can keep the descriptor alive until recv times out.
                    sock = getattr(api, "socket", None)
                    if sock is not None:
                        with suppress(OSError):
                            sock.shutdown(socket.SHUT_RDWR)
                    device.pause()
                    await asyncio.sleep(0.20)
                elif not await self.hass.config_entries.async_unload(entry.entry_id):
                    raise LanError("busy")
                times["release_ms"] = elapsed()
                if stop.is_set() or ready.cancelled():
                    return
                async with asyncio.timeout(35):
                    answer = await peer.offer(msg["sdp"])
                    times["answer_ms"] = elapsed()
                    if ready.cancelled() or stop.is_set():
                        return
                    ready.set_result({"session": session, **answer})
                    while not stop.is_set() and not peer.closed.is_set():
                        try:
                            await asyncio.wait_for(stop.wait(), 0.3)
                        except TimeoutError:
                            pass
            except LanError as exc:
                times["error"] = str(exc)
                if not ready.done():
                    ready.set_exception(exc)
            except Exception:
                times["error"] = "connection_failed"
                if not ready.done():
                    ready.set_exception(LanError("connection_failed"))
            finally:
                if not ready.done():
                    ready.set_exception(LanError("closed"))
                conn.subscriptions.pop(session, None)
                try:
                    with suppress(Exception):
                        async with asyncio.timeout(2):
                            await peer.close()
                finally:
                    try:
                        if acquired:
                            try:
                                device.resume()
                            finally:
                                lock.release()
                        elif not target:
                            await self.restore(entry)
                    finally:
                        try:
                            if saved is not None:
                                times["volume"] = await self.restore_volume(
                                    volume, entry, saved, raised, minimum
                                )
                        finally:
                            times["end_ms"] = elapsed()
                            self.call = None

        self.worker = self.hass.async_create_background_task(run(), "Ramili Baby Monitor: talkback")
        try:
            return await ready
        except asyncio.CancelledError:
            stop.set()
            raise

    async def handle(self, conn, msg):
        if not self.available:
            raise LanError("unavailable")
        action = msg["type"].split("/")[1]
        if action == "lullaby_timer":
            from homeassistant.auth.permissions.const import POLICY_READ
            slot = msg["model"]
            targets = self.targets(slot)
            if targets["camera"] != msg["camera"] or targets.get("play") != msg["entity"]:
                raise LanError("camera_changed")
            if not all(conn.user.permissions.check_entity(eid, policy)
                       for eid in (targets["camera"], targets["play"])
                       for policy in (POLICY_READ, POLICY_CONTROL)):
                raise LanError("forbidden")
            if slot not in self.lullaby_timers:
                raise LanError("timer_unavailable")
            timer = self.lullaby_timers[slot]
            if "default_minutes" in msg:
                default = msg["default_minutes"]
                if "minutes" in msg or type(default) is not int or not 0 <= default <= 720:
                    raise LanError("timer_unavailable")
                return timer(default_minutes=default)
            minutes = msg.get("minutes")
            if "minutes" in msg and (type(minutes) is not int or not 0 <= minutes <= 180):
                raise LanError("timer_unavailable")
            return timer(minutes)
        if action == "ptz":
            from .ptz import async_ptz

            return await async_ptz(self, conn, msg)
        if action == "panel":
            from homeassistant.auth.permissions.const import POLICY_READ
            from .presets import presets
            from .roles import dashboard_entities, matching_ptz_scripts, ptz_entities

            panel = {
                model: dashboard_entities(self.hass, self.cameras[model],
                                          conn.user.permissions.check_entity)
                for model in self.visible_targets(conn)
            }

            check = conn.user.permissions.check_entity
            positions = {}
            pads = []
            for slot in self.cameras:
                if not slot.startswith("RV100"):
                    continue
                row = panel.get(slot)
                if not row:
                    continue
                # Report capability independently of transient privacy or talk state.
                # Recheck both the registry and live states for every movement.
                if ptz_entities(self.hass, self.cameras[slot], check):
                    pads.append(slot)
                # A script chosen for the other RV100 must never move this one.
                # Preserve custom scripts on existing single-RV100 installs.
                if any(key.startswith("RV100_") for key in self.cameras):
                    row["ptz_scripts"] = matching_ptz_scripts(self.hass, row.get("ptz_stop"), check)
                # dashboard_entities and visible_targets already checked
                # read/control on both entities. Unknown privacy fails closed.
                if (row.get("camera") and row.get("privacy")
                        and self.hass.states.is_state(row["privacy"], "off")
                        and (saved := presets(self.hass, self.cameras[slot]))):
                    positions[slot] = saved
            if positions:
                panel["presets"] = positions
            mode = self.notification_mode
            if (panel and mode and mode.entity_id and check(mode.entity_id, POLICY_READ)
                    and check(mode.entity_id, POLICY_CONTROL)):
                panel["notifications"] = mode.entity_id
            graphs = {}
            for slot, sources in self.climate_graphs.items():
                if slot not in panel:
                    continue
                for field in ("temperature", "humidity"):
                    if not (ref := sources.get(field + "_source")):
                        continue
                    item = er.async_get(self.hass).async_get(ref)
                    if (item and item.id == ref and not item.disabled_by
                            and item.entity_id.startswith("sensor.")
                            and check(item.entity_id, POLICY_READ)):
                        graphs.setdefault(slot, {})[field] = item.entity_id
            if graphs:
                panel["climate_graphs"] = graphs
            panel["ptz"] = pads
            return panel
        if action == "targets":
            return self.visible_targets(conn)
        if action in ("qr", "poll", "cancel"):
            return await self.login(conn, msg)
        if action in ("status", "open"):
            model = msg["model"]
            camera = self.targets(model)["camera"]
            if not conn.user.permissions.check_entity(camera, POLICY_CONTROL):
                raise LanError("forbidden")
            if action == "status":
                # A Tuya Local entity can disappear during the short handover.
                paired = model in self.profiles if self.call else bool(self.profile(model))
                return {"paired": paired, "busy": self.call is not None,
                        "last": dict(self.times.get(model, {}))}
            # Older clients omit the camera. Updated clients send the entity
            # they actually displayed, closing the race with a changed slot.
            if "camera" in msg and msg["camera"] != camera:
                raise LanError("camera_changed")
            return await self.open(conn, msg)
        if not self.call or self.call[0] is not conn or self.call[1] != msg["session"]:
            raise LanError("closed")
        _, _, model, peer, elapsed, stop = self.call
        if action == "close":
            stop.set()
            return {"ok": True}
        if action == "speaker" and not stop.is_set():
            try:
                await peer.speaker(True)
                self.times[model]["speaker_ms"] = elapsed()
            except BaseException:
                stop.set()
                raise
            return {"ok": True}
        raise LanError("closed")

    async def shutdown(self, event=None):
        self.available = False
        self.stopping = event is not None
        motors = list(self.ptz.values())
        for motor in motors:
            motor.stop()
        if self.call:
            self.call[-1].set()
        if motors:
            await asyncio.gather(*(asyncio.shield(motor.task) for motor in motors))
        if self.call:
            with suppress(asyncio.CancelledError):
                await self.worker
        async with self.pair_lock:
            await self.forget_login()
        if flush := getattr(self, "flush_timers", None):
            await flush()


async def dispatch(hass, conn, msg):
    try:
        result = await hass.data[DOMAIN].handle(conn, msg)
    except LanError as exc:
        message = {"ptz": "Поворот недоступен", "lullaby_timer": "Таймер недоступен"}.get(
            msg["type"].split("/")[-1], "Рация недоступна")
        conn.send_error(msg["id"], str(exc), message + " · " + str(exc))
    except PairingError as exc:
        conn.send_error(msg["id"], "pairing_failed", str(exc))
    except Exception:
        conn.send_error(msg["id"], "ramili_error", "Ошибка связи с видеоняней")
    else:
        conn.send_result(msg["id"], result)


def register(hass, name, fields):
    # Each command needs a separate decorated function and schema.
    @websocket_api.websocket_command({vol.Required("type"): DOMAIN + "/" + name, **fields})
    @websocket_api.async_response
    async def command(hass, conn, msg):
        await dispatch(hass, conn, msg)

    websocket_api.async_register_command(hass, command)


async def async_setup(hass, config):
    from .frontend import register_file
    from .ptz import DIRECTIONS

    await register_file(hass)
    def slot_key(value):
        if not valid_slot(value):
            raise vol.Invalid("Invalid Ramili camera")
        return value

    model = {vol.Required("model"): slot_key}
    session = {vol.Required("session"): vol.All(str, vol.Length(min=32,max=32))}
    register(hass, "targets", {})
    register(hass, "panel", {})
    register(hass, "lullaby_timer", {
        **model, vol.Required("camera"): cv.entity_id, vol.Required("entity"): cv.entity_id,
        vol.Exclusive("minutes", "duration"): vol.All(int, vol.Range(min=0, max=180)),
        vol.Exclusive("default_minutes", "duration"): vol.All(int, vol.Range(min=0, max=720)),
    })
    register(hass, "ptz", {
        **model,
        vol.Required("camera"): cv.entity_id,
        vol.Required("direction"): vol.In(DIRECTIONS),
        vol.Required("continuous"): bool,
        vol.Required("large"): bool,
    })
    register(hass, "status", model)
    register(hass, "qr", {vol.Required("region"): vol.In(("eu","we"))})
    register(hass, "poll", {})
    register(hass, "cancel", {})
    register(hass, "open", {**model, vol.Optional("camera"): cv.entity_id,
                            vol.Required("sdp"): vol.All(str, vol.Length(max=60000))})
    register(hass, "speaker", session)
    register(hass, "close", session)
    return True


async def async_setup_entry(hass, entry):
    from homeassistant.exceptions import ConfigEntryError
    from .frontend import attach
    from .profile_guard import watch

    if not entry.data.get("cameras") or not all(map(valid_slot, entry.data["cameras"])):
        raise ConfigEntryError("Ramili Baby Monitor requires configuration. Reconfigure the camera pairs.")
    # Do not overwrite names chosen by the user or modify any device IDs.
    if entry.title == "Ramili Talk":
        hass.config_entries.async_update_entry(entry, title=integration_title(hass))
    manager = RamiliCoordinator(hass, entry.data, entry.options.get("talk_volumes"))
    manager.profiles = await manager.store.async_load() or {}
    # Do not keep a grant for a camera that was removed from the selection.
    current = {key: grant for key, grant in manager.profiles.items() if key in manager.cameras}
    if current != manager.profiles:
        await manager.store.async_save(current)
        manager.profiles = current
    hass.data[DOMAIN] = manager
    manager.has_recipients = bool(entry.options.get("phones"))
    try:
        if manager.has_recipients:
            await hass.config_entries.async_forward_entry_setups(entry, ["select"])
    except BaseException:
        hass.data.pop(DOMAIN, None)
        raise
    from .mobile_actions import MobileActions, record
    from .video_watch import setup_video_watch

    def record_event(slot, kind):
        if manager.available:
            record(hass, entry, slot, kind)

    manager.record_event = record_event
    manager.mobile_actions = MobileActions(hass, entry, manager)
    entry.async_on_unload(manager.mobile_actions.close)
    entry.async_on_unload(setup_video_watch(hass, entry, manager, record_event))
    if not manager.has_recipients:
        from .events import setup_events

        async def local_event(slot, kind, *_):
            record_event(slot, kind)

        entry.async_on_unload(setup_events(hass, entry, local_event))
    attach(hass, entry)
    watch(hass, entry)
    from .monitoring import setup_monitoring

    manager.climate_graphs = {
        key: prefs["climate"] for key, prefs in entry.options.get("monitor", {}).items()
        if "climate" in prefs and prefs.get("binding") == manager.cameras.get(key)
    }
    entry.async_on_unload(await setup_monitoring(hass, entry, manager))
    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, manager.shutdown))
    return True


async def async_unload_entry(hass, entry):
    if hass.data[DOMAIN].has_recipients:
        if not await hass.config_entries.async_unload_platforms(entry, ["select"]):
            return False
    await hass.data[DOMAIN].shutdown()
    hass.data.pop(DOMAIN, None)
    return True


async def async_remove_entry(hass, entry):
    hass.data.pop(f"{DOMAIN}.events.{entry.entry_id}", None)
    await Store(hass, 1, DOMAIN, private=True).async_remove()
    await Store(hass, 1, f"{DOMAIN}.timers.{entry.entry_id}", private=True, atomic_writes=True).async_remove()
