"""No network, snapshots, frames, integrations or real clocks are needed."""

import asyncio
from datetime import datetime, timezone
from importlib import import_module
import sys
from types import SimpleNamespace as Stub
from unittest.mock import AsyncMock, Mock, patch

if __package__:
    from . import test_camera_slots as slots
else:
    import test_camera_slots as slots


def status(value, **attrs):
    return Stub(state=value, last_changed=datetime.fromtimestamp(1800, timezone.utc), attributes=attrs)


class VideoHealth(slots.CameraRegistry):
    def setUp(self):
        super().setUp()
        self.manager = self.configured()
        self.entry = Stub(data={"cameras": self.manager.cameras})
        self.manager._current_entry = lambda: self.entry
        self.health = import_module(self.module.__name__ + ".video_health")
        self.now = 1000
        self.hass.loop = Stub(time=lambda: self.now)
        self.hass.is_stopping = False
        self.cameras = {}
        self.states = {}
        self.hass.states.get = self.states.get
        self.preload = set()
        self.unsubscribe = Mock()

        def track(hass, fn, interval):
            self.assertEqual(interval.total_seconds(), 2)
            self.tick = fn
            return self.unsubscribe

        async def preferences(key):
            return Stub(preload_stream=key in self.preload)

        self.hass.data = {"ramili_talk": self.manager,
                          "camera": Stub(get_entity=self.cameras.get),
                          "camera_prefs": Stub(get_dynamic_stream_settings=preferences)}
        self.enterContext(patch.dict(sys.modules, {
            "homeassistant.helpers.event": Stub(async_track_time_interval=track),
            "homeassistant.components.camera.const": Stub(DATA_CAMERA_PREFS="camera_prefs", DATA_COMPONENT="camera"),
        }))
        self.enterContext(patch.object(self.health, "time", lambda: self.now + 800))
        self.enterContext(patch.object(self.module.monitoring, "time", Stub(time=lambda: self.now + 800)))
        for n in (1, 2, 3, 4):
            self.cameras[f"camera.cam{n}"] = Stub(stream=None, async_create_stream=AsyncMock(),
                                                   async_camera_image=AsyncMock())
            self.states[f"camera.cam{n}"] = status("idle")
            self.states[f"number.speaker{n}"] = status("4")
            self.states[f"switch.privacy{n}"] = status("off")
        for role, eid, initial in (("battery", "sensor.battery", "79"),
                                   ("powered", "binary_sensor.plug", "off"),
                                   ("onvif", "binary_sensor.onvif", "on")):
            entry = self.entries["local2"]
            self.register(entry, eid, entry.unique_id + self.module.roles.ROLES[role][1])
            self.states[eid] = status(initial)
        self.cam = self.cameras["camera.cam2"]
        self.segment = Stub(stream_id=1, sequence=8, parts=[None])
        self.output = Stub(last_segment=self.segment, get_segment=lambda seq: None)
        self.hls = {"hls": self.output}
        self.stream = self.cam.stream = Stub(
            available=True, dynamic_stream_settings=Stub(preload_stream=True),
            outputs=lambda: self.hls, add_provider=Mock(), start=AsyncMock()
        )

    async def start(self):
        self.stop = await self.health.setup_video_health(self.hass, self.entry, self.manager)
        self.addCleanup(self.finish)

    def finish(self):
        if not self.unsubscribe.called:
            self.stop()
        self.unsubscribe.assert_called_once()
        for camera in self.cameras.values():
            camera.async_create_stream.assert_not_called()
            camera.async_camera_image.assert_not_called()
        self.stream.add_provider.assert_not_called()
        self.stream.start.assert_not_called()

    async def step(self, seconds=2):
        self.now += seconds
        await self.tick(None)

    async def read_all(self):
        return await self.manager.handle(self.conn, {"type": "ramili_talk/video_health"})

    async def row(self):
        return (await self.read_all())["VRC400"]

    async def test_optimistic_worker_retry_never_revives_old_buffer(self):
        await self.start()
        self.assertEqual(await self.row(), {"camera": "camera.cam2", "state": "stale",
                                            "since": None, "empty": False})
        for on in (False, True, False, True):
            self.stream.available = on
            await self.step()
            self.assertEqual((await self.row())["state"], "stale")
        self.segment.parts.append(None)
        await self.step()
        self.assertEqual((await self.row())["state"], "live")
        await self.step(4)
        self.assertEqual((await self.row())["state"], "live")
        await self.step()
        self.assertEqual((await self.row())["state"], "stale")
        stamp = (await self.row())["since"]
        self.assertEqual(stamp, 1816)
        # Cold restart flushes an incomplete segment, but no new data arrived.
        self.segment.duration = 1.5
        self.stream.available = False
        await self.step()
        self.stream.available = True
        await self.step()
        self.assertEqual((await self.row())["since"], stamp)
        self.output.last_segment = Stub(stream_id=2, sequence=9, parts=[None])
        await self.step()
        self.assertEqual((await self.row())["state"], "stale")
        self.output.last_segment.sequence += 1
        await self.step()
        self.assertEqual(await self.row(), {"camera": "camera.cam2", "state": "live",
                                            "since": None, "empty": False})

    async def test_empty_tail_worker_discontinuity_and_missing_progress(self):
        await self.start()
        self.output.last_segment = Stub(stream_id=1, sequence=9, parts=[])
        self.output.get_segment = lambda seq: self.segment if seq == 8 else None
        await self.step()
        self.output.last_segment = self.segment
        await self.step()
        self.assertEqual((await self.row())["state"], "stale")
        self.segment.sequence += 1
        await self.step()
        self.assertEqual((await self.row())["state"], "live")
        self.now += 7  # The event loop was blocked before the next scheduled tick.
        self.assertEqual((await self.row())["state"], "stale")
        self.segment.parts.append(None)
        await self.tick(None)
        self.assertEqual((await self.row())["state"], "stale")

    async def test_nonpreloaded_and_cold_unplugged_start(self):
        self.preload.add("camera.cam1")
        self.stream.dynamic_stream_settings.preload_stream = False
        self.output.last_segment = None
        for name in ("number.speaker1", "number.speaker2", "sensor.battery", "binary_sensor.plug"):
            self.states[name] = status("unavailable")
        await self.start()
        rows = await self.read_all()
        self.assertEqual(rows["RV100"]["state"], "stale")  # No stream yet, preload expected
        self.assertEqual(rows["VRC400"]["state"], "stale")  # HLS running on demand
        self.assertFalse(rows["VRC400"]["empty"])
        self.assertEqual(rows["RV100_2"]["state"], "unknown")
        self.assertEqual(rows["VRC400_2"]["state"], "unknown")
        self.output.last_segment = self.segment
        await self.step()
        self.segment.parts.append(None)
        await self.step()
        self.assertEqual((await self.row())["state"], "live")
        self.hls.clear()
        await self.step()
        self.assertEqual((await self.row())["state"], "unknown")
        self.stream.dynamic_stream_settings.preload_stream = True
        await self.step()
        self.assertEqual((await self.row())["state"], "stale")

    async def test_unplugged_zero_then_loss_only_and_recharge(self):
        self.states["sensor.battery"] = status("0")
        await self.start()
        self.assertFalse((await self.row())["empty"])
        self.segment.parts.append(None)
        await self.step()
        for key in ("number.speaker2", "sensor.battery", "binary_sensor.plug"):
            self.states[key] = status("unavailable")
        await self.step()
        self.assertEqual((await self.row())["state"], "live")
        self.assertFalse((await self.row())["empty"])
        await self.step(4)
        self.assertTrue((await self.row())["empty"])
        self.assertEqual((await self.row())["state"], "offline")
        self.assertFalse((await self.read_all())["VRC400_2"]["empty"])
        for eid in ("sensor.battery", "binary_sensor.plug", "number.speaker2"):
            self.denied.add((eid, "read"))
            self.assertFalse((await self.row())["empty"])
            self.assertEqual((await self.row())["state"], "stale")
            self.denied.clear()
        self.states["binary_sensor.plug"] = status("on")
        self.assertFalse((await self.row())["empty"])
        await self.step()
        self.states["binary_sensor.plug"] = status("unavailable")
        await self.step()
        self.assertFalse((await self.row())["empty"])
        self.assertEqual((await self.row())["state"], "stale")

    async def test_privacy_disabled_restored_and_missing_permissions(self):
        await self.start()
        self.segment.parts.append(None)
        await self.step()
        self.states["switch.privacy2"] = status("on")
        self.assertEqual((await self.row())["state"], "privacy")
        self.denied.add(("switch.privacy2", "read"))
        self.assertEqual((await self.row())["state"], "offline")
        self.states["switch.privacy2"] = status("off")
        self.states["binary_sensor.onvif"] = status("off")
        self.assertEqual((await self.row())["state"], "offline")
        self.states["binary_sensor.onvif"] = status("on")
        for camera in (status("unavailable"), status("off"), status("idle", restored=True), status("unknown")):
            self.states["camera.cam2"] = camera
            self.assertEqual((await self.row())["state"], "offline")
        for right in ("read", "control"):
            self.denied.clear()
            self.denied.add(("camera.cam2", right))
            self.assertNotIn("VRC400", await self.read_all())

    async def test_source_change_and_cleanup(self):
        await self.start()
        self.segment.sequence += 1
        await self.step()
        self.assertEqual((await self.row())["state"], "live")
        onvif = self.entries["video2"]
        onvif.runtime_data.info.serial_number = onvif.unique_id = "demo-serial"
        record = self.manager.cameras["VRC400"]
        pin = self.module.video_binding.bind_record(self.hass, record)["video_binding"]
        self.manager.video_bindings[record["camera"]] = pin
        self.register(onvif, "camera.other", "replacement#stream")
        onvif.runtime_data.info.mac = "replacement"
        self.states["camera.other"] = status("idle")
        self.assertEqual(await self.row(), {"camera": "camera.other", "state": "unknown",
                                            "since": None, "empty": False})
        await self.step()
        self.assertEqual((await self.row())["state"], "unknown")
        self.stop()
        await self.step()
        self.assertEqual(self.manager.video_health, {})

    def cold_start(self):
        self.hass.is_running = True
        self.hass.config = Stub(components={"recorder"})
        self.manager.video_status["VRC400"] = {"automatic": True, "last_change": 80}
        self.history = Mock(return_value={
            "sensor.battery": self.history_rows(("1", 1470), ("0", 1500), ("unavailable", 1680)),
            "binary_sensor.plug": self.history_rows(("off", 100), ("unavailable", 1680)),
        })
        self.tasks = []

        def launch(coro, _name):
            task = asyncio.create_task(coro)
            self.tasks.append(task)
            return task

        self.hass.async_create_background_task = launch
        recorder = Stub(async_add_executor_job=AsyncMock(side_effect=lambda fn, *args: fn(*args)))
        self.enterContext(patch.dict(sys.modules, {
            "homeassistant.components.recorder": Stub(
                get_instance=lambda h: recorder, history=Stub(get_significant_states=self.history)),
        }))
        for name in ("number.speaker2", "sensor.battery", "binary_sensor.plug"):
            self.states[name] = status("unavailable")

    @staticmethod
    def history_rows(*rows):
        return [Stub(state=value, last_changed=datetime.fromtimestamp(stamp, timezone.utc))
                for value, stamp in rows]

    async def test_one_cold_start_history_lookup_for_confirmed_loss(self):
        self.cold_start()
        await self.start()
        await asyncio.gather(*self.tasks)
        await self.step()
        await self.step()
        self.history.assert_called_once()
        args, kwargs = self.history.call_args
        self.assertEqual((args[2] - args[1]).total_seconds(), 6 * 3600)
        self.assertEqual(args[3], ["sensor.battery", "binary_sensor.plug"])
        self.assertEqual(kwargs, {"include_start_time_state": True, "no_attributes": True})
        self.assertEqual(await self.row(), {"camera": "camera.cam2", "state": "offline",
                                            "since": 1680, "empty": True})
        self.denied.add(("binary_sensor.plug", "read"))
        self.assertEqual(await self.row(), {"camera": "camera.cam2", "state": "stale",
                                            "since": None, "empty": False})
        self.denied.clear()
        self.segment.parts.append(None)
        await self.step()
        self.assertFalse((await self.row())["empty"])
        await self.step(8)
        self.assertFalse((await self.row())["empty"])

    async def test_history_rejects_guesswork_and_changes_of_binding(self):
        self.cold_start()
        battery, power = self.history.return_value.values()
        def loss(battery=battery, power=power, changed=None):
            return self.health._loss_time(battery, power, changed)
        self.assertEqual(loss(), 1680)
        self.assertIsNone(loss(changed=1510))
        self.assertIsNone(loss(battery[::2]))
        self.assertIsNone(loss(battery[:2]))
        self.assertIsNone(loss(battery + self.history_rows(("1", 1681))))
        self.assertIsNone(loss(power=power + self.history_rows(("on", 1681))))
        self.assertIsNone(loss(power=self.history_rows(("off", 100), ("unavailable", 1691))))
        self.assertIsNone(loss(power=self.history_rows(("off", 1505), ("unavailable", 1680))))
        self.assertIsNone(loss(battery=self.history_rows(("0", 12), ("unavailable", 1680))))
        await self.start()
        self.manager.video_status["VRC400"] = {"automatic": True, "last_change": 1700}
        await asyncio.gather(*self.tasks)
        self.assertFalse((await self.row())["empty"])

    async def test_recorder_failure_never_masks_live_or_retries(self):
        self.cold_start()
        self.history.side_effect = RuntimeError("recorder unavailable")
        await self.start()
        await asyncio.gather(*self.tasks)
        await self.step()
        self.assertFalse((await self.row())["empty"])
        self.segment.parts.append(None)
        await self.step()
        self.assertEqual((await self.row())["state"], "live")
        self.history.assert_called_once()

    async def test_do_not_query_recorder_for_normal_playback_or_on_demand(self):
        self.cold_start()
        self.stream.dynamic_stream_settings.preload_stream = False
        await self.start()
        await self.step()
        self.assertFalse(self.tasks)
        self.history.assert_not_called()
