"""Exercise settings and test destinations without a server or any phones."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import AsyncMock, patch


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk"


class Flow:
    """Keep the data returned by HA form helpers available for assertions."""

    def __init_subclass__(cls, **kwargs):
        pass

    def result(self, **fields):
        return fields

    async_abort = async_show_menu = async_show_form = async_create_entry = result

    def add_suggested_values_to_schema(self, schema, values):
        return schema


def load_options():
    name = "_ramili_options_test"
    package = Stub()
    deps = {
        name: package,
        name + ".settings": Stub(DOMAIN="ramili_talk", MODELS=("RV100", "VRC400"),
                                  form_values=None, make_config=None, suggestions=None),
        name + ".profile_guard": Stub(prepare=None, _ready=None),
        "homeassistant": Stub(config_entries=Stub(
            ConfigFlow=Flow, OptionsFlowWithReload=Flow, ConfigFlowResult=dict, ConfigEntry=dict
        )),
        "homeassistant.core": Stub(callback=lambda fn: fn),
        "homeassistant.helpers": Stub(entity_registry=Stub(async_get=lambda h: h.registry)),
        "homeassistant.helpers.selector": Stub(
            EntitySelector=dict, EntitySelectorConfig=dict, NumberSelector=dict,
            NumberSelectorConfig=dict, SelectSelector=dict, SelectSelectorConfig=dict,
            SelectSelectorMode=Stub(LIST="list", DROPDOWN="dropdown"), TextSelector=str,
        ),
        "voluptuous": Stub(Schema=dict, Optional=str, Required=lambda key, **kw: key),
    }
    with patch.dict(sys.modules, deps):
        for module in ("recipients", "config_flow"):
            spec = spec_from_file_location(f"{name}.{module}", ROOT / f"{module}.py")
            loaded = module_from_spec(spec)
            sys.modules[spec.name] = loaded
            setattr(package, module, loaded)
            spec.loader.exec_module(loaded)
    return package


class Options(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.module = load_options()
        self.flow = self.module.config_flow.RecipientOptions()
        self.phones = [
            dict(phone=p, entry=p, label=p, owner=None) for p in ("first", "second")
        ]
        self.rows = {
            p["phone"]: Stub(id=p["phone"], config_entry_id=p["entry"], platform="mobile_app",
                             entity_id="notify." + p["phone"], disabled_by=None)
            for p in self.phones
        }
        self.flow.hass = Stub(
            data={}, registry=Stub(async_get=self.rows.get), config=Stub(language="en"),
            states=Stub(get=lambda eid: Stub(state="unknown")),
        )
        self.prefs = dict(phones=self.phones, kinds=["ring"], revision="original",
                          talk_volumes={"RV100": 2}, voice_stream="alarm_stream")
        self.flow.config_entry = Stub(data={"cameras": {"RV100": {}}}, options=self.prefs)
        self.module.recipients.send_test = AsyncMock(return_value=True)
        self.module.recipients.can_speak = lambda h, r, phone: phone == self.phones[1]

    async def test_menu_and_volume_without_phones(self):
        self.flow.config_entry.options = {}
        menu = (await self.flow.async_step_init())["menu_options"]
        for file in ("strings.json", "translations/ru.json", "translations/en.json"):
            steps = json.loads((ROOT / file).read_text(encoding="utf-8"))["options"]["step"]
            self.assertEqual(list(steps["init"]["menu_options"]), menu)
            self.assertTrue(set(menu) <= steps.keys())
            self.assertEqual(set(steps["appearance"]["data"]), {"rv100", "vrc400", "dashboard_path"})
        volume = self.flow.async_step_volume
        self.assertEqual(list((await volume())["data_schema"]), ["rv100"])
        for invalid in (-1, 3.5, 11, True):
            self.assertIn("rv100", (await volume({"rv100": invalid}))["errors"])
        for value in (0, 7, 10):
            self.assertEqual((await volume({"rv100": value}))["data"]["talk_volumes"],
                             {"RV100": value})

    async def test_appearance_preserves_delivery_and_voice(self):
        appearance = self.flow.async_step_appearance
        self.flow.config_entry.data["cameras"]["VRC400"] = {}
        self.prefs["voice_kinds"] = ["ring"]
        self.assertIn("appearance", (await self.flow.async_step_init())["menu_options"])
        self.assertEqual(list((await appearance())["data_schema"]), ["rv100", "vrc400", "dashboard_path"])
        fields = {"rv100": "  Детская  1 ", "vrc400": "Room-2",
                  "dashboard_path": "/dashboard-cameras/monitor"}
        saved = (await appearance(fields))["data"]
        self.assertEqual(saved, {
            **self.prefs, "camera_names": {"RV100": "Детская 1", "VRC400": "Room-2"},
            "dashboard_path": fields["dashboard_path"],
        })
        self.assertNotIn("camera_names", self.prefs)
        self.module.recipients.send_test.assert_not_awaited()

    async def test_appearance_can_clear_overrides_without_any_phones(self):
        self.flow.config_entry.options = {
            "camera_names": {"RV100": "Nursery"}, "dashboard_path": "/dashboard-cameras/monitor"
        }
        appearance = self.flow.async_step_appearance
        self.assertEqual(list((await appearance())["data_schema"]), ["rv100", "dashboard_path"])
        for fields in ({}, {"rv100": "", "dashboard_path": ""}):
            self.assertEqual((await appearance(fields))["data"], {
                "camera_names": {"RV100": "RV100"}, "dashboard_path": "/lovelace/0",
            })

    async def test_invalid_appearance_fields_prevent_any_save(self):
        appearance = self.flow.async_step_appearance
        for path in ("//example.invalid/path", "https://example.invalid", "/api/websocket",
                     "/auth/token", "/developer-tools/action", "/lovelace/%2e%2e",
                     "/lovelace/../x", "/lovelace/.", "/lovelace/room#view",
                     "/lovelace/room?param=x", "/lovelace/room\n", "/lovelace/room\\x"):
            result = await appearance({"rv100": "Nursery", "dashboard_path": path})
            self.assertEqual(result["errors"], {"dashboard_path": "invalid_path"})
            self.assertNotIn("data", result)
        for name in ("<b>Camera</b>", "Room\n", "Room\u200b", "A" * 41, "---"):
            result = await appearance({"rv100": name, "dashboard_path": "/lovelace/0"})
            self.assertEqual(result["errors"], {"rv100": "invalid_name"})
            self.assertNotIn("data", result)
        self.assertEqual((await appearance({"rv100": "A" * 40}))["data"]["camera_names"],
                         {"RV100": "A" * 40})

    async def test_voice_is_optional_and_limited_to_enabled_events(self):
        voice = self.flow.async_step_voice
        self.assertEqual(list((await voice())["data_schema"]), ["voice_kinds", "voice_stream"])
        for kind, stream in (("cry", "alarm_stream"), ("ring", "other")):
            result = await voice(dict(voice_kinds=[kind], voice_stream=stream))
            self.assertEqual(result["reason"], "changed")
        for kinds in ([], ["ring"]):
            saved = await voice(dict(voice_kinds=kinds, voice_stream="music_stream"))
            self.assertEqual(saved["data"], {**self.prefs, "voice_kinds": kinds,
                                             "voice_stream": "music_stream"})

    async def test_only_one_explicitly_confirmed_phone(self):
        test = self.flow.async_step_test_voice
        form = await test()
        choices = form["data_schema"]["phone"]["options"]
        self.assertEqual([item["value"] for item in choices], ["second"])
        sender = self.module.recipients.send_test
        for check in (False, "false", 1):
            self.assertIn("confirm", (await test(dict(phone="second", confirm=check)))["errors"])
        sender.assert_not_awaited()
        confirmed = dict(phone="second", confirm=True)
        self.assertEqual((await test(confirmed))["reason"], "test_accepted")
        self.assertEqual((await test(confirmed))["reason"], "changed")
        sender.assert_awaited_once_with(self.flow.hass, self.flow.hass.registry,
                                        self.phones[1], "voice", "alarm_stream")

    async def test_replacement_and_stale_settings_cancel_delivery(self):
        test = self.flow.async_step_test_notification
        await test()
        self.rows["first"].config_entry_id = "replacement"
        request = dict(phone="first", confirm=True)
        self.assertEqual((await test(request))["reason"], "changed")
        self.rows["first"].config_entry_id = "first"
        self.flow.config_entry.options = {**self.prefs, "revision": "new"}
        self.assertEqual((await test(request))["reason"], "changed")
        self.module.recipients.send_test.assert_not_awaited()

    async def test_phone_change_disables_speech_but_keeps_camera_levels(self):
        self.flow.config_entry.options = {**self.prefs, "voice_kinds": ["ring"]}
        self.flow._rows = self.phones[:1]
        self.flow._kinds = ["ring"]
        changed = self.flow._save()["data"]
        self.assertEqual(changed["voice_kinds"], [])
        self.assertEqual(changed["talk_volumes"], {"RV100": 2})
        self.assertNotEqual(changed["revision"], "original")


if __name__ == "__main__":
    unittest.main()
