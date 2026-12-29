"""Simulate opt-in still-image checks with no cameras, files or external calls."""

import asyncio
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk"
SLOT = "RV100_13"
PAIR = {"camera": "video", "volume": "speaker", "entry": "local"}
ROLES = {"camera": "camera.room", "volume": "number.room", "privacy": "switch.private",
         "onvif": "binary_sensor.onvif"}


def load(name):
    spec = spec_from_file_location("_video_test." + name, ROOT / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


video = load("video_watch")


def state(value, **attrs):
    return Stub(state=value, attributes=attrs, last_changed=object())


class VideoWatch(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.push = AsyncMock()
        self.still = AsyncMock()
        self.record = Mock()
        self.manager = Stub(
            available=True, is_talking=Mock(return_value=False), times={},
            notification_mode=Stub(async_deliver_monitor=self.push),
            targets=Mock(return_value=ROLES),
        )
        self.states = {
            ROLES["camera"]: state("idle"), ROLES["privacy"]: state("off"),
            ROLES["volume"]: state("2"), ROLES["onvif"]: state("on"),
        }
        self.hass = Stub(
            is_stopping=False, states=Stub(get=self.states.get), config=Stub(language="ru"),
            async_create_task=asyncio.create_task,
            async_add_executor_job=AsyncMock(side_effect=lambda fn, data: fn(data)),
        )
        self.unsubscribe = Mock()
        self.entry = Stub(data={"cameras": {SLOT: dict(PAIR)}}, options={
            "monitor": {SLOT: {"binding": dict(PAIR), "status": {"frozen": True}}}})

    def start(self):
        def track(hass, fn, interval):
            self.tick = fn
            self.assertEqual(interval.total_seconds(), 60)
            return self.unsubscribe

        def started(hass, fn):
            fn(hass)
            return Mock()

        deps = {
            "homeassistant.core": Stub(callback=lambda fn: fn, async_noop=lambda: None),
            "homeassistant.helpers.start": Stub(async_at_started=started),
            "homeassistant.helpers.event": Stub(async_track_time_interval=track),
            "homeassistant.components.camera": Stub(async_get_image=self.still),
            "_video_test.camera_slots": load("camera_slots"),
            "_video_test.monitoring": load("monitoring"),
            "_video_test.roles": Stub(dashboard_entities=lambda *args: ROLES),
            "_video_test.transport": Stub(LanError=ValueError),
        }
        with patch.dict(sys.modules, deps):
            self.stop = video.setup_video_watch(self.hass, self.entry, self.manager, self.record)
        self.addCleanup(self.stop)

    async def sample(self, *frames):
        for frame in frames:
            self.still.return_value = Stub(content=frame)
            self.tick(None)
            await asyncio.sleep(0)

    def kinds(self):
        return [call.args[1] for call in self.record.call_args_list]

    async def test_disabled_or_mismatched_entry_does_not_schedule(self):
        prefs = self.entry.options["monitor"][SLOT]
        prefs["status"].clear()
        self.start()
        self.assertFalse(hasattr(self, "tick"))
        prefs["status"]["frozen"] = True
        prefs["binding"]["entry"] = "different"
        self.start()
        self.assertFalse(hasattr(self, "tick"))

    async def test_three_identical_frames_no_duplicates_and_recovery(self):
        self.start()
        await self.sample(b"1", b"2", b"3", b"4", b"4")
        self.record.assert_not_called()
        await self.sample(b"4", b"4", b"4")
        self.assertEqual(self.kinds(), ["frozen"])
        self.assertIn("Возможно", self.push.await_args.args[3])
        await self.sample(b"5", b"6")
        self.assertEqual(self.kinds(), ["frozen", "video_ok"])
        self.assertEqual(self.push.await_count, 2)
        for call in self.push.await_args_list:
            self.assertEqual(call.args[:2], (SLOT, "connectivity"))
            self.assertEqual(call.args[4], "ramili_rv100_13_video")
        self.still.assert_awaited_with(self.hass, ROLES["camera"], timeout=8)

    async def test_failed_requests_are_not_frozen_and_require_a_new_baseline(self):
        self.start()
        self.hass.config.language = "en"
        self.still.side_effect = TimeoutError
        await self.sample(None, None, None, None)
        self.assertEqual(self.kinds(), ["image_failed"])
        self.assertIn("Could not check", self.push.await_args.args[3])
        self.still.side_effect = None
        await self.sample(b"1", b"1")
        self.assertEqual(self.kinds(), ["image_failed"])
        await self.sample(b"2")
        self.assertEqual(self.kinds(), ["image_failed", "video_ok"])
        await self.sample(b"2", b"", b"2", b"2")
        self.assertEqual(len(self.kinds()), 2)
        await self.sample(b"2")
        self.assertEqual(self.kinds()[-1], "frozen")

    async def test_no_snapshot_while_unsafe_disconnected_or_unpaired(self):
        self.start()
        for role, value in (("privacy", "on"), ("privacy", "unknown"), ("volume", "unavailable"),
                            ("camera", "off"), ("camera", "unavailable"), ("onvif", "off")):
            key = ROLES[role]
            before, self.states[key] = self.states[key], state(value)
            await self.sample(b"1")
            self.states[key] = before
        self.manager.is_talking.return_value = True
        await self.sample(b"1")
        self.manager.is_talking.return_value = False
        self.manager.targets.side_effect = ValueError
        await self.sample(b"1")
        self.manager.targets.side_effect = None
        self.entry.data["cameras"][SLOT]["camera"] = "other"
        await self.sample(b"1")
        self.still.assert_not_awaited()
        self.record.assert_not_called()

    async def test_no_sample_survives_talk_privacy_or_reload_during_request(self):
        self.start()
        await self.sample(b"a", b"a")
        for what in ("privacy", "talk", "reload"):
            async def interrupted(*args, **kwargs):
                if what == "privacy":
                    self.states[ROLES["privacy"]] = state("off")
                elif what == "talk":
                    self.manager.times[SLOT] = {"mode": "pause"}
                else:
                    self.entry.options["monitor"][SLOT]["status"]["frozen"] = False
                return Stub(content=b"a")
            self.still.side_effect = interrupted
            await self.sample(b"a")
            self.still.side_effect = None
            self.entry.options["monitor"][SLOT]["status"]["frozen"] = True
            await self.sample(b"a", b"a")
        self.record.assert_not_called()
        await self.sample(b"a")
        self.assertEqual(self.kinds(), ["frozen"])

    async def test_overlapping_requests_and_unload(self):
        self.start()
        gate = asyncio.Event()
        async def hold(*args, **kwargs):
            await gate.wait()
            return Stub(content=b"1")
        self.still.side_effect = hold
        await self.sample(None, None, None)
        self.still.assert_awaited_once()
        self.stop()
        self.stop()
        gate.set()
        await self.sample(None)
        self.unsubscribe.assert_called_once()
        self.hass.async_add_executor_job.assert_not_awaited()
        self.record.assert_not_called()

    async def test_journal_even_without_recipient_mode(self):
        self.start()
        self.manager.notification_mode = None
        await self.sample(b"x", b"x", b"x", b"x", b"y")
        self.assertEqual(self.kinds(), ["frozen", "video_ok"])
        self.push.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
