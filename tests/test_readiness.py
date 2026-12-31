"""Read-only readiness checks and profile-scoped ONVIF positions."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk"


def module(name, registry):
    pkg = "_readiness_test"
    spec = spec_from_file_location(pkg + "." + name, ROOT / (name + ".py"))
    mod = module_from_spec(spec)
    deps = {
        pkg: Stub(),
        pkg + ".settings": Stub(DOMAIN="ramili_talk", form_values=lambda h, d, *, effective: d["values"]),
        pkg + ".video_binding": Stub(video_row=lambda h, row: registry.async_get(row["camera"])),
        pkg + ".camera_slots": Stub(slot_label=lambda slot: slot.replace("_", " №")),
        pkg + ".recipients": Stub(
            OFF="Выключено", mobile=lambda *args: None,
            camera_name=lambda prefs, slot: prefs.get("camera_names", {}).get(slot, slot),
        ),
        "homeassistant.helpers": Stub(entity_registry=Stub(async_get=lambda h: registry)),
    }
    with patch.dict(sys.modules, deps):
        spec.loader.exec_module(mod)
    return mod


class Readiness(unittest.TestCase):
    def test_summary_is_read_only_without_grant_or_physical_device(self):
        check = module("readiness", None).readiness
        manager = Stub(pairing_status=lambda key: False, notification_mode=None)
        hass = Stub(config=Stub(language="ru"), data={"ramili_talk": manager},
                    states=Stub(get=lambda e: Stub(state="idle" if e == "cam" else "unavailable")))
        entry = Stub(data={"cameras": {"RV100_2": {}}, "values": {
            "rv100_2_camera": "cam", "rv100_2_volume": "num"}}, options={})
        report = check(hass, entry)
        for part in ("RV100 №2", "ONVIF ✓", "Tuya Local —", "QR", "добавьте телефоны"):
            self.assertIn(part, report)
        self.assertEqual(entry.options, {})
        entry.options["camera_names"] = {"RV100_2": "Луна"}
        self.assertIn("Луна · RV100 №2", check(hass, entry))
        hass.config.language = "en"
        hass.data.clear()
        entry.options["phones"] = [{"entry": "missing", "phone": "private-label"}]
        report = check(hass, entry)
        self.assertIn("0 of 1", report)
        self.assertIn("Reconfigure", report)
        self.assertNotIn("private-label", report)

    def test_only_the_selected_onvif_profile_can_supply_presets(self):
        cam = Stub(config_entry_id="onvif", platform="onvif", disabled_by=None, unique_id="demo#main")
        presets = module("presets", Stub(async_get=lambda _: cam)).presets
        ptz = Stub(presets=["1", "2", "<invalid>", "1", None, "two-3"])
        device = Stub(info=Stub(mac="demo"), capabilities=Stub(ptz=True), profiles=[
            Stub(token="other", ptz=Stub(presets=["3"])), Stub(token="main", ptz=ptz)])
        config = Stub(domain="onvif", runtime_data=device, disabled_by=None)
        hass = Stub(config_entries=Stub(async_get_entry=lambda _: config),
                    services=Stub(has_service=lambda *args: True))
        record = {"camera": "video"}
        self.assertEqual(presets(hass, record), ["1", "2", "two-3"])
        ptz.presets = []
        self.assertEqual(presets(hass, record), [])
        ptz.presets = ["1"]
        cam.unique_id = "replaced#main"
        self.assertEqual(presets(hass, record), [])
        del config.runtime_data
        self.assertEqual(presets(hass, record), [])
