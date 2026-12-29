"""Opt-in sample of still images from HA. Never keep a frame or a stream."""

import asyncio
from datetime import timedelta
import hashlib

_INTERVAL = 60
_TIMEOUT = 8
_THRESHOLD = 3

_MESSAGES = {
    "frozen": (
        "Возможно, видео зависло. Три снимка подряд полностью совпали. Проверьте трансляцию.",
        "The video may be frozen. Three consecutive snapshots are identical. Check the live view.",
    ),
    "image_failed": (
        "Не удалось проверить видео. Камера доступна, но трижды не удалось получить снимок.",
        "Could not check the video. The camera is available, but three snapshot requests failed.",
    ),
    "video_ok": (
        "Камера снова передаёт разные снимки.",
        "The camera is providing different snapshots again.",
    ),
}


class _Samples:
    """Compare exact bytes, independent of movement, lighting or scene analysis."""

    def __init__(self):
        self.issue = None
        self.interrupt()

    def interrupt(self):
        self.digest = None
        self.count = 0

    def observe(self, digest):
        changed = digest is not None and self.digest is not None and digest != self.digest
        self.count = self.count + 1 if self.digest == digest else 1
        self.digest = digest
        if changed and self.issue:
            self.issue = None
            return "video_ok"
        issue = "image_failed" if digest is None else "frozen"
        if self.count >= _THRESHOLD and self.issue != issue:
            self.issue = issue
            return issue
        return None


def _fingerprint(content):
    return hashlib.sha256(content).digest()


def setup_video_watch(hass, entry, manager, record_event):
    """Check selected pairs about once a minute, independently of player state."""
    from homeassistant.core import async_noop, callback
    from homeassistant.helpers.event import async_track_time_interval
    from homeassistant.helpers.start import async_at_started

    from .camera_slots import valid_slot
    from .monitoring import _value
    from .roles import dashboard_entities
    from .transport import LanError

    def opted_in(slot, record):
        prefs = entry.options.get("monitor", {}).get(slot, {})
        return (prefs.get("binding") == record
                and prefs.get("status", {}).get("frozen") is True)

    pairs = {slot: dict(data) for slot, data in entry.data["cameras"].items()
             if valid_slot(slot) and opted_in(slot, data)}
    if not pairs:
        return async_noop

    from homeassistant.components.camera import async_get_image

    samples = {slot: _Samples() for slot in pairs}
    active = {}
    capacity = asyncio.Semaphore(2)
    closed = False
    stop_tick = async_noop

    def eligible(slot):
        record = pairs[slot]
        if (closed or hass.is_stopping or not manager.available or manager.is_talking(slot)
                or entry.data["cameras"].get(slot) != record or not opted_in(slot, record)):
            return None
        try:
            targets = manager.targets(slot)
        except LanError:
            return None
        roles = dashboard_entities(hass, record, lambda *_: True)
        if (roles.get("camera") != targets["camera"] or roles.get("volume") != targets["volume"]
                or not roles.get("privacy")):
            return None
        privacy = hass.states.get(roles["privacy"])
        speaker = hass.states.get(roles["volume"])
        video = hass.states.get(roles["camera"])
        if (_value(privacy) != "off" or _value(speaker) is None
                or _value(video) in (None, "off")
                or ("onvif" in roles and _value(hass.states.get(roles["onvif"])) != "on")):
            return None
        # Discard even a brief handover or privacy change during a slow request.
        return (roles["camera"], roles["privacy"], privacy.last_changed,
                roles["volume"], speaker.last_changed, id(manager.times.get(slot)))

    async def fingerprint(camera):
        try:
            async with asyncio.timeout(_TIMEOUT):
                image = await async_get_image(hass, camera, timeout=_TIMEOUT)
                if image and image.content:
                    return await hass.async_add_executor_job(_fingerprint, image.content)
        except Exception:
            # Provider failures vary. Do not log exceptions with URLs or tokens.
            pass
        return None

    async def sample(slot):
        window = samples[slot]
        async with capacity:
            before = eligible(slot)
            if before is None:
                window.interrupt()
                return
            digest = await fingerprint(before[0])
            if eligible(slot) != before:
                window.interrupt()
                return
        kind = window.observe(digest)
        if kind is None:
            return
        record_event(slot, kind)
        mode = manager.notification_mode
        if mode is not None:
            en = (hass.config.language or "en").lower().split("-")[0] != "ru"
            await mode.async_deliver_monitor(
                slot, "connectivity", "Video" if en else "Видео",
                _MESSAGES[kind][en], f"ramili_{slot.lower()}_video", phrases=_MESSAGES[kind],
            )

    @callback
    def tick(_now):
        if closed or hass.is_stopping or not manager.available:
            return
        for slot in pairs:
            if slot not in active or active[slot].done():
                active[slot] = hass.async_create_task(sample(slot))

    @callback
    def start(_hass):
        nonlocal stop_tick
        if not closed:
            stop_tick = async_track_time_interval(hass, tick, timedelta(seconds=_INTERVAL))

    stop_start = async_at_started(hass, start)

    @callback
    def stop():
        nonlocal closed
        if closed:
            return
        closed = True
        stop_start()
        stop_tick()
        for task in active.values():
            task.cancel()

    return stop
