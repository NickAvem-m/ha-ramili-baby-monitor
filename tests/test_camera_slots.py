"""Offline check of the four camera slots from setup to panel and alerts."""

import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "ramili_talk"
SLOTS = ("RV100", "VRC400", "RV100_2", "VRC400_2")


class TestSlots(unittest.IsolatedAsyncioTestCase):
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

    def test_roundtrip_removal_and_rename(self):
        manager = self.configured()
        self.assertEqual(list(manager.cameras), list(SLOTS))
        self.assertEqual(self.settings.form_values(self.hass, {"cameras": manager.cameras}), self.values)
        self.assertEqual(self.settings.suggestions(self.hass), {})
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
        for slot in SLOTS:
            action = recipients._android_data("ring", slot, "tag", {}, False)["clickAction"]
            self.assertEqual(action, recipients._ios_data("ring", slot, "tag", {})["url"])
            self.assertTrue(action.endswith("?ramili-view=" + slot))

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional for the card test")
    def test_rendered_cards(self):
        subprocess.run(["node", str(ROOT / "tests" / "camera_slots.cjs")],
                       check=True, cwd=ROOT, timeout=15)
