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

    def test_repair_requires_exact_disabled_profile_and_verified_pair(self):
        def candidate():
            return self.binding.disabled_video_row(self.hass, "VRC400", self.record)

        self.assertIsNone(candidate())
        self.enroll()
        self.rows["camera.cam2"].disabled_by = "user"
        self.assertIs(candidate(), self.rows["camera.cam2"])
        self.rows["camera.cam2"].disabled_by = None
        self.appear()
        spare = self.rows["camera.spare"]
        self.assertIsNone(candidate())
        spare.disabled_by = "device"
        self.assertIs(candidate(), spare)
        self.assertIsNone(self.current())  # Even while the old source still reports idle.
        for item, attr, value in (
            (spare, "disabled_by", "integration"),
            (spare, "config_entry_id", "video4"),
            (spare, "unique_id", "replacement#other"),
            (self.info, "serial_number", "unexpected"),
            (self.onvif, "disabled_by", "user"),
            (self.rows["number.speaker2"], "disabled_by", "user"),
            (self.rows["number.speaker2"], "config_entry_id", "local4"),
            (self.onvif.runtime_data, "profiles", [Stub(token="stream"), Stub(token="stream")]),
        ):
            with self.subTest(attr=attr, value=value), patch.object(item, attr, value):
                self.assertIsNone(candidate())
        for key, value in (("host", "other.invalid"), ("type", "ramili_rv100"),
                           ("protocol_version", "auto")):
            with patch.dict(self.entries["local2"].options, {key: value}):
                self.assertIsNone(candidate())
        self.onvif.state = "setup_retry"
        self.assertIsNone(candidate())

    def test_disabled_original_is_explained_but_not_reenabled_as_the_current_source(self):
        self.enroll()
        self.appear()
        self.rows["camera.cam2"].disabled_by = "device"
        self.assertIsNone(self.current())
        self.assertIsNone(self.binding.disabled_video_row(self.hass, "VRC400", self.record))
        self.assertIs(self.binding.disabled_video_row(self.hass, "VRC400", self.record, for_notice=True),
                      self.rows["camera.cam2"])
        self.info.serial_number = "wrong-unit"
        self.assertIsNone(self.binding.disabled_video_row(self.hass, "VRC400", self.record, for_notice=True))

    async def test_disabled_slot_exposes_only_name_and_notice_to_authorized_users(self):
        self.enroll()
        self.appear()
        self.rows["camera.spare"].disabled_by = "device"
        self.hass.is_stopping = False
        self.module.ConfigEntryState = Stub(LOADED="loaded")
        self.entries["monitor"] = self.manager.entry = Stub(
            entry_id="monitor", state="loaded", disabled_by=None,
            data={"cameras": self.manager.cameras}, options={"camera_names": {"VRC400": "Nursery"}},
        )
        for command in ("panel", "targets"):
            msg = {"type": "ramili_talk/" + command}
            reply = await self.manager.handle(self.conn, msg)
            self.assertEqual(reply["VRC400"], {"name": "Nursery", "video_disabled": True})
            self.assertEqual(reply["VRC400_2"]["camera"], "camera.cam4")
            self.assertNotIn("VRC400", self.manager.visible_targets(self.conn))
            for right in ("read", "control"):
                self.denied.add(("camera.spare", right))
                self.assertNotIn("VRC400", await self.manager.handle(self.conn, msg))
                self.denied.clear()
            with patch.object(self.info, "serial_number", "different"):
                self.assertNotIn("VRC400", await self.manager.handle(self.conn, msg))
        self.rows["camera.spare"].disabled_by = None
        active = (await self.manager.handle(self.conn, msg))["VRC400"]
        self.assertNotIn("video_disabled", active)
        self.assertEqual(active["camera"], "camera.spare")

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
        self.repairs = Mock()
        self.enterContext(patch.dict(sys.modules, {
            self.module.__name__ + ".repairs": Stub(sync_video_repairs=self.repairs),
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

    async def test_repair_on_restart_and_live_enable_keeps_the_saved_pair(self):
        self.watcher_fixture()
        await self.sources.setup_sources(self.hass, self.entry, self.manager)
        saved = deepcopy(self.stored)
        self.stop_watchers()
        self.appear()
        self.states.pop("camera.spare")
        self.states["camera.cam2"].state = "unavailable"
        spare = self.rows["camera.spare"]
        spare.disabled_by = "device"
        self.manager = self.configured()
        self.hass.data["ramili_talk"] = self.manager
        await self.sources.setup_sources(self.hass, self.entry, self.manager)
        self.repairs.assert_called_with(self.hass, self.entry, {"VRC400": spare})
        self.assertEqual(self.stored, saved)
        self.assertIsNone(self.current())
        spare.disabled_by = None
        self.hooks["registry"](Stub(data={"entity_id": "camera.spare"}))
        await asyncio.sleep(0)
        self.repairs.assert_called_with(self.hass, self.entry, {})
        self.states["camera.spare"] = Stub(state="idle", attributes={})
        self.hooks["state"](None)
        await asyncio.sleep(0)
        self.assertIs(self.current(), spare)
        self.assertEqual(self.events, [self.sources.SOURCE_CHANGED] * 2)
        self.assertEqual(self.stored["VRC400"]["pair"], saved["VRC400"]["pair"])
        spare.disabled_by = "user"
        self.hooks["registry"](Stub(data={"entity_id": "camera.spare"}))
        await asyncio.sleep(0)
        self.repairs.assert_called_with(self.hass, self.entry, {"VRC400": spare})
        self.stop_watchers()
        self.repairs.assert_called_with(self.hass, self.entry, {})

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
