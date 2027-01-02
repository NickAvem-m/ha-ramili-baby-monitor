"""Passive video liveness from Home Assistant's existing HLS output.

No stream creation, provider registration, still images or polling of devices.
Only integer counters survive a sample. A buffered segment, an idle camera and
the stream worker's optimistic 'available' on every retry are not proof of life.
"""

from datetime import datetime, timedelta, timezone
from time import time

from .camera_slots import model_for
from .monitoring import _BatteryEvidence, _value
from .roles import dashboard_entities

_INTERVAL = 2
_MAX_GAP = 6
_BATTERY_ROLES = ("battery", "powered", "volume")


async def _output(hass, camera):
    """Return (preloaded, provider, available) without asking HA to start video."""
    try:
        from homeassistant.components.camera.const import DATA_CAMERA_PREFS, DATA_COMPONENT

        component = hass.data.get(DATA_COMPONENT)
        entity = component.get_entity(camera) if component else None
        stream = getattr(entity, "stream", None)
        if stream is None:
            # During a cold start there may be no Stream object yet. Use only
            # HA's in-memory preferences, never camera.async_create_stream().
            prefs = hass.data.get(DATA_CAMERA_PREFS)
            settings = await prefs.get_dynamic_stream_settings(camera) if prefs else None
            return bool(settings and settings.preload_stream), None, False
        output = stream.outputs().get("hls")
        return stream.dynamic_stream_settings.preload_stream, output, stream.available
    except (ImportError, AttributeError, KeyError, TypeError, ValueError, RuntimeError):
        # No compatible stream API. Caller must verify browser-side progress.
        return False, None, False


def _marker(output):
    """Read neither frame nor segment bytes. Empty tails can be rolled back."""
    segment = output.last_segment
    if segment is not None and not segment.parts:
        segment = output.get_segment(segment.sequence - 1)
    if segment is None or not segment.parts:
        return None
    return id(output), segment.stream_id, segment.sequence, len(segment.parts)


def _loss_time(battery, power, binding_changed):
    """Recognize an uninterrupted discharge ending in simultaneous sensor loss."""
    def last_transition(rows):
        i = len(rows) - 1
        while i >= 0 and rows[i].state in (None, "unknown", "unavailable"):
            i -= 1
        if i < 0 or i + 1 == len(rows) or rows[i + 1].state != "unavailable":
            return None
        return rows[i].state, rows[i].last_changed.timestamp(), rows[i + 1].last_changed.timestamp()

    charge, supply = last_transition(battery), last_transition(power)
    if (charge and supply and charge[0] in ("0", "0.0") and supply[0] == "off"
            and (binding_changed or 0) < charge[1] and supply[1] <= charge[1]
            and 0 < charge[2] - charge[1] <= 600 and abs(charge[2] - supply[2]) <= 2):
        return int(max(charge[2], supply[2]))
    return None


def _read_loss(hass, ids, changed):
    """Run one bounded, read-only recorder query off the event loop."""
    from homeassistant.components.recorder import history

    end = datetime.now(timezone.utc)
    rows = history.get_significant_states(
        hass, end - timedelta(hours=6), end, list(ids[:2]),
        include_start_time_state=True, no_attributes=True,
    )
    return _loss_time(rows.get(ids[0], ()), rows.get(ids[1], ()), changed)


class _Evidence:
    def __init__(self, camera):
        self.camera = camera
        self.marker = self.sampled = self.last_progress = self.since = None
        self.state = "unknown"
        self.battery = _BatteryEvidence()
        self.battery_ids = None
        self.prior_loss = None

    def observe(self, source, now):
        preload, output, available = source
        previous = self.marker if self.sampled is not None and now - self.sampled < _MAX_GAP else None
        self.sampled = now
        self.marker = _marker(output) if output is not None else None
        # Count only appended parts or a newer segment in the same generation.
        # A new provider, worker restart or retained tail gets a new baseline.
        if (not available or not self.marker or not previous
                or previous[:2] != self.marker[:2] or self.marker < previous):
            self.last_progress = None
        elif self.marker > previous:
            self.last_progress = now
        if not preload and output is None:
            state = "unknown"
        elif self.last_progress is not None and now - self.last_progress < _MAX_GAP:
            state = "live"
        else:
            state = "stale"
        if state != "stale":
            self.since = None
        elif self.state == "live":
            self.since = int(time())
        self.state = state

    def observe_battery(self, hass, roles, talking, now):
        ids = tuple(roles.get(key) for key in _BATTERY_ROLES)
        if ids != self.battery_ids:
            self.battery_ids = ids
            self.battery = _BatteryEvidence()
            self.prior_loss = None
        if all(ids):
            battery, powered, speaker = map(hass.states.get, ids)
            self.battery.observe(battery, _value(powered),
                                 not talking and _value(speaker) in (None, "off"), now)
            if self.state != "stale" or any(_value(s) is not None for s in (battery, powered, speaker)):
                self.prior_loss = None


async def setup_video_health(hass, entry, manager):
    """One lightweight sampler regardless of the number of open dashboards."""
    from homeassistant.helpers.event import async_track_time_interval

    closed = False
    cold = {slot for slot in manager.cameras if model_for(slot) == "VRC400"}
    lookups = set()

    def current():
        return (not closed and not hass.is_stopping and manager.available
                and entry.data.get("cameras") == manager.cameras)

    def missing(ids):
        return all(eid and (s := hass.states.get(eid)) and s.state == "unavailable" for eid in ids)

    async def recover(slot, probe, ids, binding):
        try:
            from homeassistant.components.recorder import get_instance

            stamp = await get_instance(hass).async_add_executor_job(
                _read_loss, hass, ids, binding.get("last_change"))
        except Exception:
            # Recorder may be absent or excluded. Never infer a discharge.
            return
        if (stamp and current() and manager.video_health.get(slot) is probe
                and manager.video_status.get(slot) == binding and probe.state == "stale"
                and probe.battery_ids == ids and missing(ids)):
            probe.prior_loss = stamp

    async def sample(_event):
        for slot, record in manager.cameras.items():
            if not current():
                return
            try:
                roles = dashboard_entities(hass, record, lambda *_: True)
                if not (camera := roles.get("camera")):
                    manager.video_health.pop(slot, None)
                    continue
                source = await _output(hass, camera)
                if not current():
                    return
                probe = manager.video_health.get(slot)
                if not probe or probe.camera != camera:
                    probe = manager.video_health[slot] = _Evidence(camera)
                now = hass.loop.time()
                probe.observe(source, now)
                if model_for(slot) == "VRC400":
                    probe.observe_battery(hass, roles, manager.is_talking(slot), now)
                    if slot in cold and getattr(hass, "is_running", False):
                        binding = manager.video_status.get(slot, {})
                        if (source[0] and probe.state == "stale" and binding.get("automatic")
                                and missing(probe.battery_ids) and "recorder" in hass.config.components):
                            task = hass.async_create_background_task(
                                recover(slot, probe, probe.battery_ids, binding), "Ramili battery history")
                            lookups.add(task)
                            task.add_done_callback(lookups.discard)
                        cold.discard(slot)
            except (AttributeError, KeyError, IndexError, TypeError, ValueError, RuntimeError):
                # A disappearing provider must not leave a positive verdict.
                manager.video_health.pop(slot, None)

    await sample(None)
    unsubscribe = async_track_time_interval(hass, sample, timedelta(seconds=_INTERVAL))

    def stop():
        nonlocal closed
        closed = True
        unsubscribe()
        for task in lookups:
            task.cancel()
        manager.video_health.clear()

    return stop


def health_rows(manager, conn):
    """Resolve the current pairing and this user's permissions on every read."""
    hass = manager.hass
    result = {}
    for slot, target in manager.visible_targets(conn).items():
        roles = dashboard_entities(hass, manager.cameras[slot], conn.user.permissions.check_entity)
        camera = roles.get("camera")
        if not camera or camera != target.get("camera"):
            continue
        probe = manager.video_health.get(slot)
        if not probe or probe.camera != camera:
            probe = _Evidence(camera)
        state = probe.state
        since = probe.since
        empty = False
        if state == "live" and hass.loop.time() - probe.last_progress >= _MAX_GAP:
            state = "stale"

        def value(key, mapping):
            return _value(hass.states.get(mapping[key])) if key in mapping else None

        # A user may be allowed to watch the camera but not read/change the
        # privacy switch. Still honour it, without exposing the hidden reason.
        gates = roles
        if "privacy" not in roles or "onvif" not in roles:
            gates = dashboard_entities(hass, manager.cameras[slot], lambda *_: True)
        if value("privacy", gates) == "on":
            state, since = ("privacy" if "privacy" in roles else "offline"), None
        elif value("onvif", gates) == "off":
            state, since = "offline", None
        else:
            if value("camera", roles) in (None, "off"):
                state = "offline"
            if (state != "live" and (probe.battery.empty or probe.prior_loss) and not manager.is_talking(slot)
                    and probe.battery_ids == tuple(roles.get(key) for key in _BATTERY_ROLES)
                    and value("powered", roles) != "on" and value("battery", roles) in (None, "0", "0.0")
                    and value("volume", roles) in (None, "off")):
                state, empty = "offline", True
                since = since or probe.prior_loss
        result[slot] = {"camera": camera, "state": state, "since": since, "empty": empty}
    return result
