"""Offline checks of camera slots from setup to panel, timers and alerts."""

import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "ramili_talk"
SLOTS = ("RV100", "VRC400", "RV100_2", "VRC400_2")
EXTRA = ("RV100_13", "VRC400_10")


class CameraRegistry(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        # Import real integration code under an isolated package, without network access.
        name = "_ramili_camera_slot_test"
        spec = spec_from_file_location(name, COMPONENT / "__init__.py")
        self.module = module_from_spec(spec)
        scripts = {"script.first": ["button.stop1"], "script.second": ["button.stop3"]}
        parts = {
            name: self.module,
            name + ".transport": Stub(LanError=RuntimeError, LanTalk=None),
            "voluptuous": Stub(),
            "homeassistant.auth.permissions.const": Stub(POLICY_CONTROL="control", POLICY_READ="read"),
            "homeassistant.components": Stub(websocket_api=None, script=Stub(
                scripts_with_blueprint=lambda h, path: list(scripts) if path == "ramili/ptz_pad.yaml" else [],
                entities_in_script=lambda h, key: scripts[key],
            )),
            "homeassistant.config_entries": Stub(ConfigEntryState=None),
            "homeassistant.const": Stub(EVENT_HOMEASSISTANT_STOP="stop"),
            "homeassistant.helpers": Stub(
                config_validation=Stub(config_entry_only_config_schema=lambda domain: None),
                entity_registry=Stub(async_get=lambda h: h.registry),
            ),
            "homeassistant.helpers.storage": Stub(Store=lambda *a, **kw: None),
            "aiohttp": Stub(), "segno": Stub(),
        }
        self.enterContext(patch.dict(sys.modules, parts))
        spec.loader.exec_module(self.module)
        self.settings = self.module.settings
        self.entries, self.rows, self.values = {}, {}, {}
        self.denied = set()
        self.privacy = "off"
        self.conn = Stub(user=Stub(permissions=Stub(
            check_entity=lambda eid, right: (eid, right) not in self.denied,
        )))
        self.hass = Stub(
            registry=Stub(entities=self.rows, async_get=self.lookup, async_get_entity_id=self.by_uid),
            states=Stub(is_state=lambda eid, value: self.privacy == value),
            services=Stub(has_service=lambda d, s: (d, s) == ("onvif", "ptz")),
            config_entries=Stub(
                async_get_entry=self.entries.get,
                async_entries=lambda domain: [e for e in self.entries.values() if e.domain == domain],
            ),
        )
        for n, slot in enumerate(SLOTS, start=1):
            self.register_pair(n, slot)

    def test_bind_profile_language_by_registry_not_display_name(self):
        local = self.entries["local1"]
        self.register(local, "switch.custom", local.unique_id + "-switch_lullaby")
        self.register(local, "select.custom", local.unique_id + "-select_melody")
        self.register(local, "select.other", local.unique_id + "-select_melodiia")
        records = self.settings.make_config(self.hass, self.values)["cameras"]
        self.assertEqual(records["RV100"]["profile_language"], "en")
        self.assertNotIn("profile_language", records["RV100_2"])
        entities = self.settings.resolve(self.hass, "RV100", records["RV100"])[0]
        self.assertEqual(entities["melody"], "select.custom")
        self.assertEqual(entities["play"], "switch.custom")
        self.rows["switch.custom"].device_id = "unrelated"
        records = self.settings.make_config(self.hass, self.values)["cameras"]
        self.assertEqual(records["RV100"]["profile_language"], "en")
        self.rows["select.custom"].device_id = "unrelated"
        records = self.settings.make_config(self.hass, self.values)["cameras"]
        self.assertNotIn("profile_language", records["RV100"])
        self.assertEqual(self.settings.resolve(self.hass, "RV100", records["RV100"])[0]["melody"],
                         "select.other")

    def register_pair(self, n, slot):
        host = f"cam{n}.invalid"
        uid = str(n) * 22
        video = Stub(
            domain="onvif", disabled_by=None, entry_id=f"video{n}",
            data={"host": host}, options={}, runtime_data=Stub(
                capabilities=Stub(ptz=True), info=Stub(mac=str(n)),
                profiles=[Stub(token="stream", ptz=Stub(presets=[f"position{n}"]))],
            ),
        )
        speaker = Stub(
            domain="tuya_local", disabled_by=None, entry_id=f"local{n}", unique_id=uid,
            data={"device_id": uid, "host": host, "protocol_version": "3.5",
                  "type": "ramili_" + slot.split("_")[0].lower()}, options={},
        )
        self.entries[video.entry_id] = video
        self.entries[speaker.entry_id] = speaker
        self.register(video, f"camera.cam{n}", f"{n}#stream")
        self.register(speaker, f"number.speaker{n}", uid + "-number_volume")
        self.register(speaker, f"button.stop{n}", uid + "-button_ptz_stop")
        self.register(speaker, f"switch.privacy{n}", uid + "-switch_privatnyi_rezhim")
        self.values[slot.lower() + "_camera"] = f"camera.cam{n}"
        self.values[slot.lower() + "_volume"] = f"number.speaker{n}"

    def register(self, entry, entity, uid):
        self.rows[entity] = Stub(
            id="reg_" + entity, entity_id=entity, unique_id=uid, config_entry_id=entry.entry_id,
            platform=entry.domain, disabled_by=None, device_id=entry.entry_id,
        )

    def lookup(self, key):
        return next((row for row in self.rows.values() if key in (row.id, row.entity_id)), None)

    def by_uid(self, domain, platform, uid):
        return next((row.entity_id for row in self.rows.values() if row.platform == platform
                     and row.entity_id.startswith(domain + ".") and row.unique_id == uid), None)

    def configured(self, values=None):
        config = self.settings.make_config(self.hass, self.values if values is None else values)
        return self.module.RamiliCoordinator(self.hass, config)

    def extended(self):
        for n, slot in enumerate(EXTRA, start=5):
            self.register_pair(n, slot)
            local = self.entries[f"local{n}"]
            self.register(local, f"switch.play{n}", local.unique_id + "-switch_kolybelnaia")
        return self.configured()


class TestSlots(CameraRegistry):
    def test_suggestions_cover_each_pair_and_ignore_assigned_streams(self):
        find = self.settings.suggestions
        self.register(self.entries['video1'], 'camera.secondary', '1#secondary')
        pairs = find(self.hass, {})
        self.assertEqual(len(pairs), 5)
        for n, slot in enumerate(SLOTS, start=1):
            self.assertIn({"camera": f"camera.cam{n}", "volume": f"number.speaker{n}",
                           "model": slot.split("_")[0]}, pairs.values())
        used = self.configured().cameras
        self.assertFalse(find(self.hass, used))
        self.assertEqual({row["camera"] for row in find(self.hass, used, "RV100").values()},
                         {"camera.cam1", "camera.secondary"})
        self.assertEqual(list(find(self.hass, {"RV100": used["RV100"]}, "VRC400").values()),
                         [p for p in pairs.values() if p["model"] == "VRC400"])

    def test_suggestions_filter_invalid_and_do_not_reuse_replaced_speaker(self):
        find = self.settings.suggestions
        self.entries["local1"].options["protocol_version"] = "3.3"
        self.rows["number.speaker2"].disabled_by = "user"
        self.entries["video3"].disabled_by = "user"
        valid = find(self.hass, {})
        self.assertEqual(len(valid), 1)
        self.assertEqual(next(iter(valid.values()))["camera"], "camera.cam4")
        self.rows["number.speaker4"].id = "replacement"
        self.assertTrue(valid.keys().isdisjoint(find(self.hass, {})))
        self.entries["local4"].options["host"] = "unmatched.invalid"
        self.assertFalse(find(self.hass, {}))

    async def test_high_numbered_pairs_remain_distinct_after_setup_and_removal(self):
        from _ramili_camera_slot_test.camera_slots import model_for, next_slot, slot_label

        manager = self.extended()
        self.assertEqual(list(manager.cameras), list(SLOTS + EXTRA))
        self.assertEqual(self.settings.form_values(self.hass, {"cameras": manager.cameras}), self.values)
        self.assertEqual(self.module.Pairing("eu", manager.ids())._ids, manager.ids())
        panel = await manager.handle(self.conn, {"type": "ramili_talk/panel"})
        for n, slot in enumerate(EXTRA, start=5):
            model, suffix = slot.split("_")
            self.assertEqual(model_for(slot), model)
            self.assertEqual(slot_label(slot), f"{model} №{suffix}")
            self.assertEqual(panel[slot]["camera"], f"camera.cam{n}")
            self.assertEqual(panel[slot]["lullaby"], f"switch.play{n}")
        self.assertIn("RV100_13", panel["presets"])
        self.assertNotIn("VRC400_10", panel["presets"])
        remaining = self.configured({key: value for key, value in self.values.items()
                                     if not key.startswith(("rv100_2_", "vrc400_2_"))})
        self.assertEqual(next_slot("RV100", remaining.cameras), "RV100_14")
        self.assertEqual(next_slot("VRC400", remaining.cameras), "VRC400_11")
        self.assertEqual(remaining.targets("RV100_13")["play"], "switch.play5")
        self.assertEqual(remaining.targets("VRC400_10")["play"], "switch.play6")

    def test_malformed_slot_numbers_are_not_camera_aliases(self):
        from _ramili_camera_slot_test.camera_slots import model_for, valid_slot

        for slot in ("RV100_0", "RV100_1", "RV100_02", "VRC400_010", "RV100_-2",
                     "VRC400_+10", "RV100_2_3", "VRC400_", "RV100_13.0", "RV100_3 ",
                     "VRC400_十", "RV100_١٣", "UNKNOWN_10", "RV100_13\n", None, 12):
            with self.subTest(slot=slot):
                self.assertFalse(valid_slot(slot))
                with self.assertRaisesRegex(ValueError, "wrong_profile"):
                    model_for(slot)
                with self.assertRaises(self.module.PairingError):
                    self.module.Pairing("eu", {slot: "a" * 22})
                if isinstance(slot, str):
                    with self.assertRaisesRegex(ValueError, "wrong_profile"):
                        self.configured(self.values | {slot.lower() + "_camera": "camera.cam1"})

    async def test_timer_read_change_cancel_all_require_both_permissions(self):
        manager = self.extended()
        callbacks = {slot: Mock(return_value={"remaining": 300, "default_minutes": 5})
                     for slot in EXTRA}
        manager.lullaby_timers.update(callbacks)
        for n, slot in enumerate(EXTRA, start=5):
            camera, entity = f"camera.cam{n}", f"switch.play{n}"
            request = dict(type="ramili_talk/lullaby_timer", model=slot, camera=camera, entity=entity)
            for params in ({}, {"minutes": 0}, {"minutes": 1}, {"minutes": 180},
                           {"default_minutes": 0}, {"default_minutes": 1}, {"default_minutes": 720}):
                msg = request | params
                for target in (camera, entity):
                    for right in ("read", "control"):
                        with self.subTest(slot=slot, params=params, target=target, right=right):
                            self.denied.add((target, right))
                            with self.assertRaisesRegex(RuntimeError, "forbidden"):
                                await manager.handle(self.conn, msg)
                            self.denied.clear()
                            callbacks[slot].assert_not_called()
                self.assertEqual(await manager.handle(self.conn, msg), callbacks[slot].return_value)
                if "default_minutes" in params:
                    callbacks[slot].assert_called_once_with(**params)
                else:
                    callbacks[slot].assert_called_once_with(params.get("minutes"))
                callbacks[slot].reset_mock()
                for other in callbacks.values():
                    other.assert_not_called()

    async def test_timer_rejects_replaced_camera_switch_or_invalid_duration(self):
        manager = self.extended()
        timer = Mock()
        manager.lullaby_timers = dict.fromkeys(EXTRA, timer)
        msg = dict(type="ramili_talk/lullaby_timer", model="RV100_13",
                   camera="camera.cam5", entity="switch.play5")
        for replacement in (dict(camera="camera.cam6"), dict(entity="switch.play6"),
                            dict(model="VRC400_10"), dict(camera="camera.cam6", entity="switch.play6")):
            for field in ("minutes", "default_minutes"):
                with self.subTest(field=field, replacement=replacement):
                    with self.assertRaisesRegex(RuntimeError, "camera_changed"):
                        await manager.handle(self.conn, msg | replacement | {field: 5})
        for field, maximum in (("minutes", 180), ("default_minutes", 720)):
            for invalid in (-1, maximum + 1, 2.5, True, False, "3", None):
                with self.subTest(field=field, invalid=invalid):
                    with self.assertRaisesRegex(RuntimeError, "timer_unavailable"):
                        await manager.handle(self.conn, msg | {field: invalid})
        with self.assertRaisesRegex(RuntimeError, "timer_unavailable"):
            await manager.handle(self.conn, msg | {"minutes": 0, "default_minutes": 0})
        self.rows["switch.play5"].disabled_by = "user"
        with self.assertRaisesRegex(RuntimeError, "camera_changed"):
            await manager.handle(self.conn, msg)
        timer.assert_not_called()

    def test_roundtrip_removal_and_rename(self):
        manager = self.configured()
        self.assertEqual(list(manager.cameras), list(SLOTS))
        self.assertEqual(self.settings.form_values(self.hass, {"cameras": manager.cameras}), self.values)
        self.assertEqual(self.settings.suggestions(self.hass, manager.cameras), {})
        only_second = {k: v for k, v in self.values.items() if k.startswith("rv100_2_")}
        manager = self.configured(only_second)
        self.assertEqual(list(manager.cameras), ["RV100_2"])
        self.rows["camera.cam3"].entity_id = "camera.renamed"
        self.assertEqual(manager.targets("RV100_2"), {
            "camera": "camera.renamed", "volume": "number.speaker3"
        })
        with self.assertRaisesRegex(RuntimeError, "camera_unavailable"):
            manager.targets("RV100")

    def test_mismatch_and_duplicate_rejected(self):
        for updates, error in [
            (dict(rv100_2_camera="camera.cam1"), "wrong_device"),
            (dict(rv100_2_volume=None), "incomplete_pair"),
            (dict(rv100_2_camera="camera.cam1", rv100_2_volume="number.speaker1"), "duplicate_device"),
            (dict(rv100_2_camera="camera.cam4", rv100_2_volume="number.speaker4"), "wrong_profile"),
        ]:
            with self.subTest(updates=updates), self.assertRaisesRegex(ValueError, error):
                self.configured(self.values | updates)
        manager = self.configured()
        self.entries["local3"].options["host"] = "cam1.invalid"
        with self.assertRaisesRegex(RuntimeError, "camera_changed"):
            manager.targets("RV100")

    def test_grants_and_labels_follow_the_correct_device(self):
        manager = self.configured()
        ids = manager.ids()
        self.assertEqual(self.module.Pairing("eu", ids)._ids, ids)
        with self.assertRaises(self.module.PairingError):
            self.module.Pairing("eu", ids | {"RV100_2": ids["RV100"]})
        manager.profiles["RV100_2"] = {"binding": hashlib.sha256(ids["RV100"].encode()).hexdigest()}
        self.assertFalse(manager.pairing_status("RV100_2"))
        manager.profiles["RV100_2"]["binding"] = hashlib.sha256(ids["RV100_2"].encode()).hexdigest()
        self.assertTrue(manager.pairing_status("RV100_2"))
        self.assertFalse(manager.pairing_status("RV100"))
        manager.call = (None, None, "RV100_2")
        self.assertTrue(manager.is_talking("RV100_2"))
        self.assertFalse(manager.is_talking("RV100"))

    async def test_panel_access_presets_script_and_camera_changed(self):
        manager = self.configured()

        async def panel():
            return await manager.handle(self.conn, {"type": "ramili_talk/panel"})

        rows = await panel()
        self.assertEqual(rows["RV100"]["ptz_scripts"], ["script.first"])
        self.assertEqual(rows["RV100_2"]["ptz_scripts"], ["script.second"])
        self.assertEqual(rows["presets"], {"RV100": ["position1"], "RV100_2": ["position3"]})
        self.denied.add(("switch.privacy3", "read"))
        self.denied.add(("script.second", "control"))
        rows = await panel()
        self.assertEqual(rows["presets"], {"RV100": ["position1"]})
        self.assertEqual(rows["RV100_2"]["ptz_scripts"], [])
        self.denied.add(("camera.cam1", "control"))
        rows = await panel()
        self.assertNotIn("RV100", rows)
        self.assertNotIn("presets", rows)
        self.denied.clear()
        for state in ("unknown", "on", "unavailable"):
            self.privacy = state
            self.assertNotIn("presets", await panel())
        with self.assertRaisesRegex(RuntimeError, "camera_changed"):
            await manager.handle(self.conn, {
                "type": "ramili_talk/open", "camera": "camera.cam1", "model": "RV100_2"
            })

    def test_android_and_ios_routes(self):
        from _ramili_camera_slot_test import recipients
        for slot in SLOTS + EXTRA:
            action = recipients._android_data("ring", slot, "tag", {}, False)["clickAction"]
            self.assertEqual(action, recipients._ios_data("ring", slot, "tag", {})["url"])
            self.assertTrue(action.endswith("?ramili-view=" + slot))

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional for the card test")
    def test_rendered_cards(self):
        subprocess.run(["node", str(ROOT / "tests" / "camera_slots.cjs")],
                       check=True, cwd=ROOT, timeout=15)

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional for the card test")
    def test_control_languages(self):
        subprocess.run(["node", str(ROOT / "tests" / "controls_i18n.cjs")],
                       check=True, cwd=ROOT, timeout=15)

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional for the card test")
    def test_android_notification_pip(self):
        subprocess.run(["node", str(ROOT / "tests" / "pip_notification.cjs")],
                       check=True, cwd=ROOT, timeout=15)
