"""Bounded RV100 movements using the selected camera's Tuya Local buttons."""

import asyncio
import logging

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er

from .camera_slots import valid_slot
from .roles import PTZ_ROLES, ptz_entities
from .transport import LanError

_LOGGER = logging.getLogger(__name__)

DIRECTIONS = ("LEFT", "RIGHT", "UP", "DOWN", "STOP")

# Keep the timing of the optional ptz_pad blueprint, in seconds.
_STEP = 0.060
_LARGE = 0.480
_HOLD = 0.900
_REPEAT_STOP = 0.105
_SERVICE_TIMEOUT = 0.900


def _resolve(manager, conn, msg):
    """Check the displayed stream, permissions and live states before a press."""
    model = msg["model"]
    if (not valid_slot(model) or not model.startswith("RV100") or msg["direction"] not in DIRECTIONS
            or type(msg["continuous"]) is not bool or type(msg["large"]) is not bool
            or (msg["continuous"] and msg["large"])):
        raise LanError("ptz_unavailable")
    targets, entry, cfg = manager._resolve(model)
    if targets["camera"] != msg["camera"]:
        raise LanError("camera_changed")
    if manager.is_talking(model):
        raise LanError("busy")
    hass = manager.hass
    buttons = ptz_entities(hass, manager.cameras[model], conn.user.permissions.check_entity)
    if not buttons:
        raise LanError("forbidden")
    if (not manager.available or entry.state != ConfigEntryState.LOADED
            or not hass.services.has_service("button", "press")):
        raise LanError("ptz_unavailable")

    def require(eid, icon=None):
        state = hass.states.get(eid)
        # Button state is "unknown" until its first press, even when available.
        if (not state or state.state == "unavailable" or state.attributes.get("restored")
                or (icon and state.attributes.get("icon") != icon)):
            raise LanError("ptz_unavailable")
        return state.state

    require(buttons["STOP"], "mdi:stop-circle-outline")
    # STOP remains usable if privacy changes or the video drops.
    if msg["direction"] != "STOP":
        if (require(targets["camera"]) == "unknown"
                or require(buttons["privacy"], "mdi:incognito") != "off"):
            raise LanError("ptz_unavailable")
        for direction in DIRECTIONS:
            if direction != "STOP":
                require(buttons[direction], "mdi:arrow-" + direction.lower())

    stop = er.async_get(hass).async_get(buttons["STOP"])
    binding = (stop.id, stop.unique_id, stop.device_id, stop.config_entry_id, cfg["host"])
    return buttons, binding


class _Motor:
    """One writer per camera. A renewal replaces the timer, never queues a turn."""

    def __init__(self, manager, conn, msg, binding):
        self.manager = manager
        self.hass = manager.hass
        self.conn = conn
        self.context = conn.context(msg)
        self.model = msg["model"]
        self.camera = msg["camera"]
        self.binding = binding
        self.wake = asyncio.Event()
        self.pending = None
        self.stopping = False
        self.holding = False
        self.task = None

    def stop(self):
        """Wake the worker on STOP, websocket disconnect or integration unload."""
        self.stopping = True
        self.wake.set()

    async def send(self, msg):
        if msg["direction"] == "STOP":
            self.stop()
            ack = None
        else:
            if self.stopping or self.pending:
                raise LanError("busy")
            ack = self.hass.loop.create_future()
            self.holding = msg["continuous"]
            self.pending = (msg, ack)
            self.wake.set()
        if self.task is None:
            self.manager.ptz[self.model] = self
            self.conn.subscriptions[self] = self.stop
            # HA cancels background tasks *before* EVENT_HOMEASSISTANT_STOP.
            # Keep this bounded task alive until shutdown has awaited both stops.
            self.task = self.hass.async_create_task(
                self._run(), f"Ramili Baby Monitor: PTZ {self.model}"
            )
        try:
            # A movement acknowledges the press, without waiting for its timer.
            # STOP awaits both attempts. A cancelled request cannot cancel cleanup.
            ok = await asyncio.shield(ack if ack is not None else self.task)
        except asyncio.CancelledError:
            self.stop()
            raise
        if not ok:
            raise LanError("ptz_failed")
        return {"ok": True}

    async def _press(self, eid):
        try:
            async with asyncio.timeout(_SERVICE_TIMEOUT):
                await self.hass.services.async_call(
                    "button", "press", target={"entity_id": eid},
                    blocking=True, context=self.context,
                )
            return True
        except Exception:
            # A lost acknowledgement does not mean the motor stayed still.
            return False

    def _stop_button(self):
        # Resolve by registry ID on each attempt. A renamed button is safe,
        # an entity ID subsequently assigned to a different device is not.
        rid, uid, device, entry_id, host = self.binding
        try:
            button = er.async_get(self.hass).async_get(rid)
            entry = self.hass.config_entries.async_get_entry(entry_id)
            if (not button or button.disabled_by or button.platform != "tuya_local"
                    or button.unique_id != uid or button.device_id != device
                    or button.config_entry_id != entry_id or not entry or not entry.unique_id
                    or entry.unique_id + PTZ_ROLES["STOP"][1] != uid):
                return None
            cfg = {**entry.data, **entry.options}
            if (cfg.get("host") != host or cfg.get("device_id") != entry.unique_id
                    or cfg.get("type") != "ramili_rv100"):
                return None
            return button.entity_id
        except Exception:
            return None

    async def _press_stop(self):
        eid = self._stop_button()
        return bool(eid) and await self._press(eid)

    def _warn_stop(self):
        """One local HA warning per slot. Never direct users to a reassigned button."""
        from homeassistant.components import persistent_notification

        eid = self._stop_button()
        target = f" (`{eid}`)" if eid else ""
        if (self.hass.config.language or "en").lower().split("-")[0] == "ru":
            title = f"Ramili {self.model} · Остановка поворота не подтверждена"
            message = (
                "Обе попытки остановить камеру завершились ошибкой. "
                "Проверьте камеру сейчас. Если она продолжает двигаться, "
                f"нажмите **PTZ стоп**{target} на странице этой камеры в Tuya Local."
            )
        else:
            title = f"Ramili {self.model} · Camera stop unconfirmed"
            message = (
                "Both attempts to stop the camera failed. Check the camera now. "
                f"If it is still moving, press **PTZ STOP**{target} "
                "on this camera’s Tuya Local device page."
            )
        persistent_notification.async_create(
            self.hass, message, title, f"ramili_talk_ptz_stop_{self.model.lower()}"
        )

    async def _double_stop(self):
        first = await self._press_stop()
        await asyncio.sleep(_REPEAT_STOP)
        second = await self._press_stop()
        if not (first or second):
            _LOGGER.warning("PTZ stop unconfirmed for %s", self.model)
            try:
                self._warn_stop()
            except Exception:
                # A notification failure during shutdown must not restart the stops.
                _LOGGER.warning("Could not display the PTZ warning for %s", self.model)
        return first or second

    async def _run(self):
        stopped = None
        try:
            while self.pending and not self.stopping:
                stopped = None
                msg, ack = self.pending
                self.pending = None
                self.wake.clear()
                moved = False
                try:
                    buttons, binding = _resolve(self.manager, self.conn, msg)
                    if binding == self.binding:
                        moved = await self._press(buttons[msg["direction"]])
                except LanError:
                    pass
                finally:
                    ack.set_result(moved)
                if not moved:
                    break
                delay = _HOLD if msg["continuous"] else _LARGE if msg["large"] else _STEP
                try:
                    async with asyncio.timeout(delay):
                        await self.wake.wait()
                except TimeoutError:
                    # A second tap can arrive between stops. Finish the pair
                    # before starting it, so a late STOP cannot cut it short.
                    stopped = await self._double_stop()
                    if not stopped:
                        break
        finally:
            self.stop()
            if self.pending:
                self.pending[1].set_result(False)
            try:
                if stopped is None:
                    stopped = await self._double_stop()
            finally:
                self.conn.subscriptions.pop(self, None)
                self.manager.ptz.pop(self.model, None)
        return stopped


async def async_ptz(manager, conn, msg):
    """Accept only a slot, displayed camera and bounded command from the client."""
    motor = manager.ptz.get(msg["model"])
    # A pointer release can arrive before a competing client receives "busy".
    # Only the explicit stop button may interrupt another client's movement.
    release = msg["direction"] == "STOP" and msg["continuous"] is True
    owns_hold = motor and motor.conn is conn and motor.holding
    try:
        _, binding = _resolve(manager, conn, msg)
    except LanError:
        if (motor and motor.conn is conn and motor.camera == msg["camera"]
                and (not release or owns_hold)):
            motor.stop()
        raise
    if release and not owns_hold:
        return {"ok": True}
    if not motor:
        motor = _Motor(manager, conn, msg, binding)
    elif motor.binding != binding or motor.camera != msg["camera"]:
        raise LanError("camera_changed")
    elif motor.conn is not conn and msg["direction"] != "STOP":
        raise LanError("busy")
    return await motor.send(msg)
