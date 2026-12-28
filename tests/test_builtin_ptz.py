"""Offline RV100 integration tests with two in-memory Tuya Local/ONVIF pairs."""

import asyncio
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk"
SLOTS = ("RV100", "RV100_2")
# Unrelated entity names exercise registry matching after HA renames.
PAD = {
    "button.a": ("-button_ptz_vverkh", "mdi:arrow-up"),
    "button.b": ("-button_ptz_vpravo", "mdi:arrow-right"),
    "button.c": ("-button_ptz_vniz", "mdi:arrow-down"),
    "button.d": ("-button_ptz_vlevo", "mdi:arrow-left"),
    "button.e": ("-button_ptz_stop", "mdi:stop-circle-outline"),
    "switch.p": ("-switch_privatnyi_rezhim", "mdi:incognito"),
}


class Error(RuntimeError):
    """Test substitute for LanError."""


class BuiltinPTZ(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        name = "_ramili_ptz_test"
        spec = spec_from_file_location(name, SOURCE / "__init__.py")
        self.module = module_from_spec(spec)
        # No script entities, audio transport, cloud login or network services.
        self.enterContext(patch.dict(sys.modules, {
            name: self.module,
            name + ".pairing": Stub(Pairing=None, PairingError=Exception),
            name + ".transport": Stub(LanError=Error, LanTalk=None),
            "voluptuous": Stub(),
            "homeassistant.auth.permissions.const": Stub(POLICY_CONTROL="control", POLICY_READ="read"),
            "homeassistant.components": Stub(
                websocket_api=None, script=Stub(scripts_with_blueprint=lambda *_: []),
                persistent_notification=Stub(async_create=self.notify),
            ),
            "homeassistant.config_entries": Stub(ConfigEntryState=Stub(LOADED="loaded")),
            "homeassistant.const": Stub(EVENT_HOMEASSISTANT_STOP="stop"),
            "homeassistant.helpers": Stub(
                config_validation=Stub(config_entry_only_config_schema=lambda _: None),
                entity_registry=Stub(async_get=lambda h: h.registry),
            ),
            "homeassistant.helpers.storage": Stub(Store=lambda *a, **kw: None),
        }))
        spec.loader.exec_module(self.module)
        self.loop = asyncio.get_running_loop()
        self.rows, self.entries, self.states = {}, {}, {}
        self.denied, self.presses, self.times = set(), [], []
        self.failure = None
        self.notices = {}
        self.conn = Stub(
            subscriptions={}, context=lambda msg: "operator",
            user=Stub(permissions=Stub(check_entity=lambda eid, p: (eid, p) not in self.denied)),
        )
        self.hass = Stub(
            config=Stub(language="ru"),
            registry=Stub(async_get=self.lookup, async_get_entity_id=self.by_uid),
            config_entries=Stub(async_get_entry=self.entries.get),
            services=Stub(has_service=lambda d, s: (d, s) == ("button", "press"),
                          async_call=self.press),
            states=Stub(get=self.states.get, is_state=lambda eid, v: self.states[eid].state == v),
            loop=self.loop, async_create_task=lambda task, name: asyncio.create_task(task),
        )
        values = {}
        for n, model in enumerate(SLOTS, start=1):
            host, uid = f"cam{n}.invalid", str(n) * 22
            video, local = f"video{n}", f"local{n}"
            self.entries[video] = Stub(
                domain="onvif", entry_id=video, disabled_by=None, data={"host": host}, options={},
            )
            self.entries[local] = Stub(
                domain="tuya_local", entry_id=local, disabled_by=None, unique_id=uid, state="loaded",
                data={"device_id": uid, "host": host, "protocol_version": "3.5",
                      "type": "ramili_rv100"}, options={},
            )
            camera, speaker = f"camera.cam{n}", f"number.speaker{n}"
            self.register(video, camera, "video", "idle")
            self.register(local, speaker, uid + "-number_volume", "3")
            for key, (suffix, icon) in PAD.items():
                state = "off" if key.startswith("switch.") else "unknown"
                self.register(local, key + str(n), uid + suffix, state, icon)
            values[model.lower() + "_camera"] = camera
            values[model.lower() + "_volume"] = speaker
        config = self.module.settings.make_config(self.hass, values)
        self.manager = self.module.RamiliCoordinator(self.hass, config)
        self.addAsyncCleanup(self.manager.shutdown)

    def register(self, entry, eid, uid, state, icon=None):
        self.rows[eid] = Stub(
            id="registry_" + eid, platform=self.entries[entry].domain, entity_id=eid,
            unique_id=uid, disabled_by=None, config_entry_id=entry, device_id=entry,
        )
        self.states[eid] = Stub(state=state, attributes={"icon": icon})

    def lookup(self, key):
        return next((r for r in self.rows.values() if key in (r.id, r.entity_id)), None)

    def by_uid(self, domain, platform, uid):
        return next((r.entity_id for r in self.rows.values() if r.platform == platform
                     and r.entity_id.startswith(domain + ".") and r.unique_id == uid), None)

    async def press(self, domain, service, *, target, blocking, context):
        self.assertEqual((domain, service, blocking, context), ("button", "press", True, "operator"))
        self.presses.append(target["entity_id"])
        self.times.append(self.loop.time())
        if self.failure:
            await self.failure()

    def notify(self, hass, message, title, notification_id):
        self.notices[notification_id] = (title, message)

    async def panel(self):
        return await self.manager.handle(self.conn, {"type": "ramili_talk/panel"})

    async def send(self, direction="UP", n=1, conn=None, **changes):
        msg = dict(type="ramili_talk/ptz", model=SLOTS[n-1], camera=f"camera.cam{n}",
                   direction=direction, continuous=False, large=False)
        return await self.manager.handle(conn or self.conn, msg | changes)

    async def test_only_complete_authorized_pads_are_offered(self):
        panel = await self.panel()
        self.assertEqual(panel["ptz"], list(SLOTS))
        self.assertNotIn("button.a1", repr(panel))
        for base in (*PAD, "camera.cam"):
            for permission in ("read", "control"):
                with self.subTest(base=base, permission=permission):
                    self.denied = {(base + "1", permission)}
                    self.assertEqual((await self.panel())["ptz"], ["RV100_2"])
                    with self.assertRaisesRegex(Error, "forbidden"):
                        await self.send()
        self.denied = {("number.speaker1", "control")}
        self.assertEqual((await self.panel())["ptz"], list(SLOTS))
        self.assertFalse(self.presses)

    async def test_registry_changes_and_wrong_camera(self):
        for base in PAD:
            for field, value in (("config_entry_id", "local2"), ("device_id", "local2"),
                                 ("disabled_by", "user"), ("unique_id", "foreign")):
                with self.subTest(base=base, field=field), patch.object(self.rows[base+"1"], field, value):
                    self.assertEqual((await self.panel())["ptz"], ["RV100_2"])
                    with self.assertRaises(Error):
                        await self.send()
        for change in (dict(model="VRC400"), dict(camera="camera.cam2"), dict(continuous=1),
                       dict(large="true"), dict(continuous=True, large=True), dict(direction="ZOOM")):
            with self.assertRaises(Error):
                await self.send(**change)
        self.entries["local2"].options["host"] = "cam1.invalid"
        with self.assertRaisesRegex(Error, "camera_changed"):
            await self.send()
        self.assertFalse(self.presses)

    async def test_live_privacy_icons_and_availability(self):
        for eid in (*[k + "1" for k in PAD], "camera.cam1"):
            state = self.states[eid]
            for field, value in (("attributes", {"restored": True, **state.attributes}),
                                 ("state", "unavailable")):
                with patch.object(state, field, value), self.assertRaises(Error):
                    await self.send()
            if eid != "camera.cam1":
                with patch.object(state, "attributes", {"icon": "mdi:wrong"}), self.assertRaises(Error):
                    await self.send()
        for privacy in ("unknown", "on"):
            self.states["switch.p1"].state = privacy
            with self.assertRaises(Error):
                await self.send()
        self.assertFalse(self.presses)
        self.assertEqual(await self.send("STOP"), {"ok": True})
        self.assertEqual(self.presses, ["button.e1"] * 2)

    async def test_step_and_failsafe_timers(self):
        for direction, button, duration, flags in (
            ("UP", "a", .06, {}), ("RIGHT", "b", .48, dict(large=True)),
            ("DOWN", "c", .90, dict(continuous=True)),
        ):
            self.presses.clear()
            self.times.clear()
            self.assertEqual(await self.send(direction, 2, **flags), {"ok": True})
            await asyncio.wait_for(self.manager.ptz["RV100_2"].task, 2)
            self.assertEqual(self.presses, [f"button.{button}2", "button.e2", "button.e2"])
            start, first, second = self.times
            self.assertAlmostEqual(first - start, duration, delta=.2)
            self.assertAlmostEqual(second - first, .105, delta=.1)
            self.assertFalse(self.conn.subscriptions)

    async def test_renew_stop_and_talk_exclusion_are_per_camera(self):
        await self.send("LEFT", continuous=True)
        await self.send("RIGHT", continuous=True)
        with self.assertRaisesRegex(Error, "busy"):
            await self.manager.open(self.conn, {"model": "RV100"})
        self.manager.call = (None, None, "RV100_2")
        try:
            with self.assertRaisesRegex(Error, "busy"):
                await self.send("DOWN", 2)
            await self.send("DOWN", continuous=True)
        finally:
            self.manager.call = None
        await self.send("STOP")
        self.assertEqual(self.presses, ["button.d1", "button.b1", "button.c1", "button.e1", "button.e1"])
        self.assertFalse(self.manager.ptz)

    async def test_disconnect_and_shutdown(self):
        await self.send(continuous=True)
        await self.send(continuous=True, n=2)
        motor = self.manager.ptz["RV100"]
        self.conn.subscriptions[motor]()
        await asyncio.wait_for(motor.task, .6)
        self.assertIn("RV100_2", self.manager.ptz)
        await self.manager.shutdown()
        self.assertEqual(self.presses, ["button.a1", "button.a2", "button.e1", "button.e1",
                                        "button.e2", "button.e2"])
        self.assertFalse(self.manager.ptz)
        self.assertFalse(self.conn.subscriptions)

    async def test_lost_ack_and_failed_first_stop(self):
        async def fail_twice():
            if len(self.presses) < 3:
                raise RuntimeError("lost reply")
        self.failure = fail_twice
        with self.assertRaisesRegex(Error, "ptz_failed"):
            await self.send()
        await self.manager.shutdown()
        self.assertEqual(self.presses, ["button.a1", "button.e1", "button.e1"])
        self.assertFalse(self.notices)

    async def test_disconnect_during_press_and_button_rename(self):
        entered, release = asyncio.Event(), asyncio.Event()

        async def wait():
            entered.set()
            await release.wait()

        self.failure = wait
        request = asyncio.create_task(self.send(continuous=True))
        await asyncio.wait_for(entered.wait(), 1)
        self.rows["button.e1"].entity_id = "button.renamed"
        self.rows["button.e2"].entity_id = "button.e1"
        request.cancel()
        release.set()
        with self.assertRaises(asyncio.CancelledError):
            await request
        await self.manager.shutdown()
        self.assertEqual(self.presses, ["button.a1", "button.renamed", "button.renamed"])

    async def test_next_tap_between_stops(self):
        first_stop = asyncio.Event()

        async def watch():
            if len(self.presses) == 2:
                first_stop.set()

        self.failure = watch
        await self.send("DOWN")
        await asyncio.wait_for(first_stop.wait(), .6)
        await self.send("RIGHT")
        await self.manager.ptz["RV100"].task
        self.assertEqual(self.presses, ["button.c1", "button.e1", "button.e1",
                                        "button.b1", "button.e1", "button.e1"])

    async def test_other_client_cannot_steer_but_can_stop(self):
        other = Stub(**vars(self.conn))
        await self.send("RIGHT", continuous=True)
        with self.assertRaisesRegex(Error, "busy"):
            await self.send("DOWN", conn=other)
        await self.send("STOP", conn=other)
        self.assertEqual(self.presses, ["button.b1", "button.e1", "button.e1"])

    async def test_renewal_rechecks_privacy_and_stops_immediately(self):
        await self.send("UP", continuous=True)
        self.states["switch.p1"].state = "on"
        with self.assertRaisesRegex(Error, "ptz_unavailable"):
            await self.send("DOWN", continuous=True)
        await asyncio.wait_for(self.manager.ptz["RV100"].task, .6)
        self.assertEqual(self.presses, ["button.a1", "button.e1", "button.e1"])

    async def test_failed_or_stalled_stop_is_bounded_and_reported(self):
        async def hang():
            await asyncio.Event().wait()

        self.failure = hang
        with self.assertLogs("_ramili_ptz_test.ptz", level="WARNING"):
            with self.assertRaisesRegex(Error, "ptz_failed"):
                await asyncio.wait_for(self.send("STOP"), 3)
        self.assertEqual(self.presses, ["button.e1", "button.e1"])
        self.assertFalse(self.manager.ptz)
        self.assertFalse(self.conn.subscriptions)
        self.assertIn("ramili_talk_ptz_stop_rv100", self.notices)

    async def test_automatic_stop_warnings_are_localized_and_replace_per_slot(self):
        async def reject_stop():
            if self.presses[-1].startswith("button.e"):
                raise RuntimeError("no response")

        self.failure = reject_stop
        for n, hold, language, label in (
            (1, False, "ru", "PTZ стоп"),
            (1, True, "ru", "PTZ стоп"),
            (2, False, "en", "PTZ STOP"),
        ):
            self.hass.config.language = language
            model = SLOTS[n - 1]
            with self.assertLogs("_ramili_ptz_test.ptz", level="WARNING"):
                await self.send(n=n, continuous=hold)
                await asyncio.wait_for(self.manager.ptz[model].task, 2)
            self.assertEqual(self.presses[-2:], [f"button.e{n}"] * 2)
            self.assertEqual(len(self.notices), n)
            title, message = self.notices["ramili_talk_ptz_stop_" + model.lower()]
            self.assertIn(model, title)
            self.assertIn(label, message)
            self.assertIn(f"button.e{n}", message)
            self.assertNotIn(".invalid", message)

    async def test_reassigned_button_is_never_pressed_or_recommended(self):
        await self.send(continuous=True)
        self.rows["button.e1"].device_id = "local2"
        with self.assertLogs("_ramili_ptz_test.ptz", level="WARNING"):
            await self.manager.shutdown()
        self.assertEqual(self.presses, ["button.a1"])
        _, message = self.notices["ramili_talk_ptz_stop_rv100"]
        self.assertIn("PTZ стоп", message)
        self.assertNotIn("button.", message)

    async def test_reconfigure_and_reload_stop_the_original_device(self):
        await self.send(continuous=True)
        old = self.manager
        cameras = old.cameras
        cameras["RV100"], cameras["RV100_2"] = cameras["RV100_2"], cameras["RV100"]
        await old.shutdown(event=object())
        self.assertEqual(self.presses, ["button.a1", "button.e1", "button.e1"])
        self.manager = self.module.RamiliCoordinator(self.hass, {"cameras": cameras})
        self.addAsyncCleanup(self.manager.shutdown)
        await self.send("DOWN", camera="camera.cam2", continuous=True)
        await self.send("STOP", camera="camera.cam2")
        self.assertEqual(self.presses[3:], ["button.c2", "button.e2", "button.e2"])
        self.assertFalse(self.notices)

    async def test_renewal_supersedes_the_first_hold_deadline(self):
        await self.send("LEFT", continuous=True)
        await asyncio.sleep(.55)
        await self.send("RIGHT", continuous=True)
        await asyncio.sleep(.50)
        self.assertEqual(self.presses, ["button.d1", "button.b1"])
        await self.send("STOP")
        self.assertEqual(self.presses[2:], ["button.e1", "button.e1"])

    async def test_release_only_stops_a_hold_owned_by_the_same_connection(self):
        other = Stub(**vars(self.conn))
        await self.send("STOP", continuous=True)
        self.assertFalse(self.presses)
        await self.send("UP", continuous=True)
        with self.assertRaisesRegex(Error, "busy"):
            await self.send("RIGHT", conn=other, continuous=True)
        await self.send("STOP", conn=other, continuous=True)
        self.assertFalse(self.manager.ptz["RV100"].stopping)
        self.assertEqual(self.presses, ["button.a1"])
        await self.send("STOP", continuous=True)
        self.assertEqual(self.presses, ["button.a1", "button.e1", "button.e1"])
        await self.send("STOP", continuous=True)
        self.assertEqual(len(self.presses), 3)
        await self.send("LEFT", large=True)
        await self.send("STOP", continuous=True)
        self.assertFalse(self.manager.ptz["RV100"].stopping)
        await self.send("STOP", conn=other)
        self.assertEqual(self.presses[3:], ["button.d1", "button.e1", "button.e1"])
