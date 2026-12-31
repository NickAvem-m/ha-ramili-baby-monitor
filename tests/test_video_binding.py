"""The same ONVIF profile can reappear under another registry UUID after reboot."""

import asyncio
from copy import deepcopy
from importlib import import_module
import sys
from types import SimpleNamespace as Stub
from unittest.mock import AsyncMock, Mock, patch

if __package__:
    from . import test_camera_slots as slots
else:
    import test_camera_slots as slots


class Binding(slots.CameraRegistry):
    def setUp(self):
        super().setUp()
        self.manager = self.configured()
        self.manager.video_bindings = {}
        self.hass.data = {"ramili_talk": self.manager}
        self.binding = self.module.video_binding
        self.record = self.manager.cameras["VRC400"]
        self.onvif = self.entries["video2"]
        self.info = self.onvif.runtime_data.info
        self.info.serial_number = self.onvif.unique_id = "demo-serial"
        self.states = {"camera.cam2": Stub(state="idle", attributes={})}
        self.hass.states.get = self.states.get

    def enroll(self, record=None):
        record = record or self.record
        enriched = self.binding.bind_record(self.hass, record)
        self.assertTrue(self.binding.is_automatic(enriched))
        self.manager.video_bindings[record["camera"]] = enriched["video_binding"]
        return enriched

    def appear(self, name="camera.spare", *, entry=None, identity="replacement", token="stream"):
        self.register(entry or self.onvif, name, f"{identity}#{token}")
        self.states[name] = Stub(state="idle", attributes={})
        self.info.mac = identity

    def current(self):
        return self.binding.video_row(self.hass, self.record)

    def test_existing_stale_binding_first_setup_and_third_identity(self):
        saved = deepcopy(self.manager.cameras)
        self.states["camera.cam2"].state = "unavailable"
        self.appear()
        enriched = self.enroll()
        self.assertNotIn(self.info.serial_number, repr(enriched))
        self.assertNotIn(self.onvif.data["host"], repr(enriched))
        self.assertEqual(self.current().entity_id, "camera.spare")
        self.assertEqual(self.manager.targets("VRC400")["camera"], "camera.spare")
        self.assertEqual(self.manager.targets("VRC400")["volume"], "number.speaker2")
        self.assertEqual(self.manager.targets("VRC400_2")["camera"], "camera.cam4")
        self.appear("camera.new", identity="third")
        self.assertEqual(self.current().entity_id, "camera.new")
        self.states["camera.cam2"].state = "idle"
        self.info.mac = "2"
        self.assertEqual(self.current().entity_id, "camera.cam2")
        self.assertEqual(self.manager.cameras, saved)

    def test_configuration_diagnostics_and_panel_are_consistent(self):
        self.enroll()
        self.appear()
        data = {"cameras": self.manager.cameras}
        form = self.settings.form_values(self.hass, data)
        self.assertEqual(self.settings.make_config(self.hass, form), data)
        live = self.settings.form_values(self.hass, data, effective=True)
        self.assertEqual(live["vrc400_camera"], "camera.spare")

    async def test_rv100_presets_permissions_and_websocket_targets(self):
        onvif = self.entries["video1"]
        onvif.runtime_data.info.serial_number = onvif.unique_id = "rv-demo"
        self.enroll(self.manager.cameras["RV100"])
        self.appear(entry=onvif)
        onvif.runtime_data.info.mac = "replacement"
        for request in ("panel", "targets"):
            reply = await self.manager.handle(self.conn, {"type": "ramili_talk/" + request})
            self.assertEqual(reply["RV100"]["camera"], "camera.spare")
            self.assertNotIn("rv-demo", repr(reply))
            self.assertNotIn("serial_fingerprint", repr(reply))
            if request == "panel":
                self.assertEqual(reply["presets"]["RV100"], ["position1"])
        self.denied.add(("camera.spare", "control"))
        panel = await self.manager.handle(self.conn, {"type": "ramili_talk/panel"})
        self.assertNotIn("RV100", panel)

    def test_no_switch_when_another_entry_or_profile_is_live(self):
        self.enroll()
        self.states["camera.cam2"].state = "unavailable"
        self.appear(token="substream")
        self.assertEqual(self.current().entity_id, "camera.cam2")
        self.appear(entry=self.entries["video4"])
        self.assertIsNone(self.current())
        with self.assertRaisesRegex(RuntimeError, "camera_unavailable"):
            self.manager.targets("VRC400")

    def test_never_enroll_from_an_unrelated_or_fabricated_serial(self):
        for value in (None, "00000000", "n/a", " unknown ", "different-unit"):
            self.info.serial_number = value
            self.assertIs(self.binding.bind_record(self.hass, self.record), self.record)
            self.assertEqual(self.current().entity_id, "camera.cam2")
        self.info.serial_number = "demo-serial"
        self.onvif.unique_id = "02:00:00:00:00:01"
        self.appear()
        self.assertIs(self.binding.bind_record(self.hass, self.record), self.record)
        self.info.mac = "2"
        self.enroll()

    def test_conflict_blocks_media_but_keeps_verified_tuya_event_source(self):
        self.enroll()
        self.info.serial_number = "other"
        self.assertIsNone(self.current())
        with self.assertRaisesRegex(RuntimeError, "camera_unavailable"):
            self.manager.targets("VRC400")
        speaker, entry = self.settings.event_source(self.hass, "VRC400", self.record)
        self.assertIs(speaker, self.rows["number.speaker2"])
        self.assertIs(entry, self.entries["local2"])
        entry.options["host"] = "wrong.invalid"
        with self.assertRaises(ValueError):
            self.settings.event_source(self.hass, "VRC400", self.record)

    def test_serial_conflict_does_not_relearn_or_switch(self):
        self.enroll()
        self.appear()
        self.info.serial_number = self.onvif.unique_id = "another-device"
        self.assertIsNone(self.current())
        self.assertIs(self.binding.bind_record(self.hass, self.record), self.record)
        self.info.serial_number = self.onvif.unique_id = "demo-serial"
        self.onvif.runtime_data.profiles.append(Stub(token="stream"))
        self.assertIsNone(self.current())
        self.onvif.runtime_data.profiles.clear()
        self.assertIsNone(self.current())

    def test_stale_state_is_not_a_candidate_even_if_idle(self):
        self.enroll()
        self.states["camera.cam2"].state = "unavailable"
        self.appear()
        for state, attrs in (("unknown", {}), ("off", {}), ("unavailable", {}),
                             ("idle", {"restored": True})):
            self.states["camera.spare"] = Stub(state=state, attributes=attrs)
            self.assertEqual(self.current().entity_id, "camera.cam2")
        self.states.pop("camera.spare")
        self.assertEqual(self.current().entity_id, "camera.cam2")
        self.states["camera.cam2"].state = "idle"
        self.assertIsNone(self.current())

    def test_disabled_source_and_invalid_signature_do_not_fall_back(self):
        pin = self.enroll()["video_binding"]
        self.appear()
        for obj in (self.onvif, self.rows["camera.cam2"], self.rows["camera.spare"]):
            obj.disabled_by = "user"
            self.assertIsNone(self.current())
            obj.disabled_by = None
        self.assertEqual(self.current().entity_id, "camera.spare")
        pin.pop("serial_fingerprint")
        self.assertIsNone(self.current())

    def test_tuya_loss_is_independent_and_still_prevents_controls(self):
        self.enroll()
        self.appear()
        for obj in (self.entries["local2"], self.rows["number.speaker2"]):
            obj.disabled_by = "user"
            self.assertEqual(self.current().entity_id, "camera.spare")
            with self.assertRaisesRegex(RuntimeError, "camera_unavailable"):
                self.manager.targets("VRC400")
            obj.disabled_by = None
        self.entries["local2"].options["host"] = "other.invalid"
        with self.assertRaisesRegex(RuntimeError, "camera_unavailable"):
            self.manager.targets("VRC400")
        self.entries.pop("local2")
        self.assertEqual(self.current().entity_id, "camera.spare")

    def test_missing_original_after_enrollment_can_be_recovered(self):
        self.enroll()
        self.appear()
        del self.rows["camera.cam2"]
        self.assertEqual(self.current().entity_id, "camera.spare")
        del self.onvif.runtime_data
        self.assertIsNone(self.current())

    def test_onvif_retry_cannot_supply_a_stale_cached_source(self):
        self.onvif.state = Stub(value="setup_retry")
        self.assertIs(self.binding.bind_record(self.hass, self.record), self.record)
        self.onvif.state.value = "loaded"
        self.enroll()
        self.appear()
        self.onvif.state.value = "unload_in_progress"
        self.assertIsNone(self.current())

    def test_startup_with_no_runtime_keeps_offline_record_only(self):
        self.enroll()
        del self.onvif.runtime_data
        self.assertIsNone(self.current())
        self.states["camera.cam2"].state = "unavailable"
        self.assertEqual(self.current().entity_id, "camera.cam2")

    def watcher_fixture(self):
        """Emulate HA subscriptions, startup, storage and reload without I/O."""
        self.stored, self.hooks, self.unload = {}, {}, []
        self.writes = 0
        self.events = []
        self.hass.loop = asyncio.get_running_loop()
        self.hass.is_stopping = False

        def subscribe(key, fn):
            self.assertNotIn(key, self.hooks)
            self.hooks[key] = fn
            return lambda: self.hooks.pop(key)

        def track(hass, ids, fn):
            self.tracked = set(ids)
            return subscribe("state", fn)

        def save(get_data, _delay):
            self.writes += 1
            self.stored = deepcopy(get_data())

        for key, entry in self.entries.items():
            if entry.domain == "onvif":
                entry.async_on_state_change = lambda fn, k=key: subscribe(k, fn)
        self.hass.bus = Stub(async_listen=subscribe, async_fire=self.events.append)
        self.entry = Stub(entry_id="ramili", data={"cameras": self.manager.cameras},
                          async_on_unload=self.unload.append)
        er = self.binding.er
        er.EVENT_ENTITY_REGISTRY_UPDATED = "registry"
        er.async_entries_for_config_entry = lambda reg, k: [
            row for row in reg.entities.values() if row.config_entry_id == k]
        store = Stub(async_load=AsyncMock(side_effect=lambda: deepcopy(self.stored)),
                     async_delay_save=save)
        self.enterContext(patch.dict(sys.modules, {
            "homeassistant.core": Stub(callback=lambda fn: fn, async_noop=lambda: None),
            "homeassistant.helpers.start": Stub(async_at_started=lambda h, fn: subscribe("start", fn)),
            "homeassistant.helpers.event": Stub(async_track_state_change_event=track),
            "homeassistant.helpers.storage": Stub(Store=lambda *a, **kw: store),
        }))
        self.sources = import_module(self.module.__name__ + ".video_sources")
        self.sources.time = lambda: 1234567890

    def stop_watchers(self):
        while self.unload:
            self.unload.pop()()
        self.assertEqual(self.hooks, {})

    async def test_watcher_tracks_new_registry_before_state_and_unsubscribes(self):
        self.watcher_fixture()
        self.states["camera.cam2"].state = "unavailable"
        self.onvif.state = "setup_retry"
        refresh = Mock()
        self.manager.video_listeners.add(refresh)
        await self.sources.setup_sources(self.hass, self.entry, self.manager)
        self.assertFalse(self.manager.video_status["VRC400"]["automatic"])
        self.assertEqual(self.writes, 0)
        self.hooks["start"](self.hass)
        self.appear()
        self.states.pop("camera.spare")
        self.hooks["registry"](Stub(data={"entity_id": "camera.spare"}))
        await asyncio.sleep(0)
        self.assertIn("camera.spare", self.tracked)
        self.assertFalse(self.events)
        self.onvif.state = "loaded"
        self.hooks["video2"](self.onvif)
        await asyncio.sleep(0)
        self.assertTrue(self.manager.video_status["VRC400"]["automatic"])
        self.assertIsNone(self.manager.video_status["VRC400"]["last_change"])
        self.assertEqual(self.current().entity_id, "camera.cam2")
        self.states["camera.spare"] = Stub(state="idle", attributes={})
        for _ in range(3):
            self.hooks["state"](Stub(data={"entity_id": "camera.spare"}))
        await asyncio.sleep(0)
        self.assertEqual(self.current().entity_id, "camera.spare")
        self.assertEqual(self.manager.video_status["VRC400"]["last_change"], 1234567890)
        self.assertEqual(self.events, [self.sources.SOURCE_CHANGED] * 2)
        self.assertEqual(refresh.call_count, 2)
        self.assertEqual(self.writes, 2)
        self.hooks["state"](None)
        await asyncio.sleep(0)
        self.assertEqual(self.writes, 2)
        self.assertEqual(refresh.call_count, 2)
        self.states["camera.spare"].state = "unavailable"
        self.hooks["state"](None)
        self.stop_watchers()
        await asyncio.sleep(0)
        self.assertEqual(refresh.call_count, 2)

    async def test_reboot_keeps_identity_and_change_time_without_relearning(self):
        self.watcher_fixture()
        self.appear()
        await self.sources.setup_sources(self.hass, self.entry, self.manager)
        self.assertEqual(self.writes, 1)
        self.assertNotIn("demo-serial", repr(self.stored))
        self.stop_watchers()
        self.manager = self.configured()
        self.hass.data["ramili_talk"] = self.manager
        self.sources.time = lambda: 1234567999
        self.info.serial_number = self.onvif.unique_id = "replacement-unit"
        await self.sources.setup_sources(self.hass, self.entry, self.manager)
        self.assertEqual(self.writes, 1)
        self.assertIsNone(self.current())
        self.info.serial_number = self.onvif.unique_id = "demo-serial"
        self.hooks["video2"](self.onvif)
        await asyncio.sleep(0)
        self.assertEqual(self.current().entity_id, "camera.spare")
        self.assertEqual(self.manager.video_status["VRC400"]["last_change"], 1234567890)
        self.assertEqual(self.writes, 1)
        self.stop_watchers()
