"""Exercise settings and test destinations without a server or any phones."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import AsyncMock, patch


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk"


class Schema(dict):
    @property
    def schema(self):
        return self


class Marker(str):
    def __new__(cls, name, default=None, description=None, visible=None):
        obj = super().__new__(cls, name)
        obj.schema = name
        obj.default = default
        obj.description = description
        obj.visible = visible
        return obj


class Required(Marker):
    pass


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
                                  form_values=None, integration_title=lambda h: "Ramili Baby Monitor",
                                  make_config=None, suggestions=None),
        name + ".profile_guard": Stub(prepare=None, _ready=None),
        "homeassistant": Stub(
            config_entries=Stub(
                ConfigFlow=Flow, OptionsFlowWithReload=Flow, ConfigFlowResult=dict, ConfigEntry=dict,
            ),
            data_entry_flow=Stub(
                Required=Required, Optional=Marker,
                section=lambda schema, options: Stub(schema=schema, options=options),
            ),
        ),
        "homeassistant.core": Stub(callback=lambda fn: fn),
        "homeassistant.components.lovelace": Stub(LOVELACE_DATA="lovelace"),
        "homeassistant.components.frontend.storage": Stub(async_user_store=AsyncMock()),
        "homeassistant.components.http": Stub(KEY_HASS_USER="hass_user", current_request=Stub(get=lambda: None)),
        "homeassistant.exceptions": Stub(HomeAssistantError=RuntimeError),
        "homeassistant.helpers": Stub(entity_registry=Stub(async_get=lambda h: h.registry)),
        "homeassistant.helpers.selector": Stub(
            EntitySelector=dict, EntitySelectorConfig=dict, NumberSelector=dict,
            NumberSelectorConfig=dict, SelectSelector=dict, SelectSelectorConfig=dict,
            ObjectSelector=dict, ObjectSelectorConfig=dict,
            SelectSelectorMode=Stub(LIST="list", DROPDOWN="dropdown"), TextSelector=str, TimeSelector=str,
        ),
        "voluptuous": Stub(Schema=Schema, Optional=Marker, Required=Required),
    }
    with patch.dict(sys.modules, deps):
        for module in ("camera_slots", "recipients", "dashboard_views", "alert_options", "monitor_options", "event_options",
                       "readiness", "config_flow"):
            spec = spec_from_file_location(f"{name}.{module}", ROOT / f"{module}.py")
            loaded = module_from_spec(spec)
            sys.modules[spec.name] = loaded
            setattr(package, module, loaded)
            spec.loader.exec_module(loaded)
    return package


class Options(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.module = load_options()
        self.flow = self.module.config_flow.MonitorOptions()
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
        self.module.recipients.test_event = AsyncMock(return_value=True)
        self.module.recipients.local_now = lambda: datetime(2026, 1, 1, 23, 30, tzinfo=timezone.utc)
        self.module.recipients.can_speak = lambda h, r, phone: phone == self.phones[1]

        self.module.readiness.form_values = lambda hass, data, *, effective: {}
        self.enterContext(patch.dict(sys.modules, {"_ramili_options_test.readiness": self.module.readiness}))

    async def test_add_same_model_repeatedly_with_a_manual_pair_in_between(self):
        flow = self.module.config_flow.RamiliFlow()
        flow.hass = self.flow.hass
        cameras = [
            {"model": model, "camera": f"camera.test{i}", "volume": f"number.speaker{i}"}
            for i, model in enumerate(("RV100", "RV100", "VRC400", "RV100", "VRC400", "RV100"))
        ]
        def choices(hass, configured, editing):
            return {f"key{i}": row for i, row in enumerate(cameras) if i >= len(configured)}

        def values(hass, data):
            return {slot.lower() + "_" + field: row[field]
                    for slot, row in data["cameras"].items() for field in ("camera", "volume")}

        def checked(hass, fields):
            slots = dict.fromkeys(k.rsplit("_", 1)[0].upper() for k in fields)
            return {"cameras": {s: {k: fields[s.lower() + "_" + k] for k in ("camera", "volume")}
                                for s in slots}}

        self.module.config_flow.suggestions = choices
        self.module.config_flow.form_values = values
        self.module.config_flow.make_config = checked
        form = flow._begin()
        self.assertEqual(form["step_id"], "camera_pair")
        self.assertEqual(len(form["data_schema"]["pair"]["options"]), 7)
        stale = await flow.async_step_camera_pair({"pair": "changed", **cameras[0]})
        self.assertEqual(stale["errors"]["base"], "wrong_device")
        self.assertEqual(flow._pairs, {})
        for i, row in enumerate(cameras):
            form = await flow.async_step_add_camera()
            self.assertEqual(form["data_schema"]["pair"]["options"][-1]["value"], "manual")
            request = ({"pair": "manual", **row} if i == 2 else
                       {"pair": f"key{i}", "camera": "camera.wrong", "volume": "number.wrong"})
            self.assertEqual((await flow.async_step_camera_pair(request))["step_id"], "camera_list")
        self.assertEqual(list(flow._pairs),
                         ["RV100", "RV100_2", "VRC400", "RV100_3", "VRC400_2", "RV100_4"])
        self.assertEqual([r["camera"] for r in flow._pairs.values()], [r["camera"] for r in cameras])
        self.assertNotIn("pair", (await flow.async_step_add_camera())["data_schema"])

    @staticmethod
    def _event_request(**overrides):
        return {
            "enabled": True, "phones": ["first", "second"], "channel": "Nursery",
            "importance": "auto", "voice": "off", "ios_level": "auto",
            "navigation": "save", **overrides,
        }

    async def test_event_menu_requires_phones_and_lists_only_supported_alerts(self):
        f = self.flow
        f.config_entry.options = {}
        menu = await f.async_step_by_event()
        self.assertNotIn("event_battery", menu["menu_options"])
        self.assertNotIn("event_critical", menu["menu_options"])
        event = await f.async_step_event_ring()
        self.assertEqual(event["menu_options"], ["phones", "by_event", "init"])
        self.assertEqual((await f.async_step_event_critical())["reason"], "changed")
        self.module.recipients.send_test.assert_not_awaited()

    async def test_all_event_forms_are_flat_translated_and_safe_to_cancel(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"]["VRC400_4"] = {"entry": "portable"}
        pages = json.loads((ROOT / "translations/en.json").read_text())["options"]["step"]
        before = json.dumps(self.prefs)
        menu = await f.async_step_by_event()
        self.assertEqual(list(pages["by_event"]["menu_options"]), menu["menu_options"])
        for name in menu["menu_options"][:-2]:
            with self.subTest(page=name):
                self.assertIn("summary_" + name[6:], menu["description_placeholders"])
                step = getattr(f, "async_step_" + name)
                form = await step()
                self.assertEqual(form["step_id"], name)
                self.assertEqual(list(form["data_schema"]), list(pages[name]["data"]))
                self.assertEqual((await step({"navigation": "back"}))["step_id"], "by_event")
                self.assertEqual((await step({"navigation": "home"}))["step_id"], "init")
        self.assertEqual(self.reloads, [])
        self.assertEqual(json.dumps(f.config_entry.options), before)

    async def test_separating_battery_preserves_other_route_consent_and_exclusions(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"]["VRC400"] = {"entry": "portable"}
        self.prefs.update(
            kinds=["ring", "battery"], voice_kinds=["battery"], voice_stream="alarm_stream",
            android_channels={"battery": "Old"}, android_importance={"battery": "max"},
            ios_levels={"battery": "critical"}, ios_sounds={"battery": "old.wav"},
            ios_critical=["battery"], phone_rules={
                "first": {"entry": "first", "silent": ["battery"], "voice_language": "en"},
                "second": {"entry": "second", "muted": ["battery", "motion"]},
            },
        )
        before = json.dumps(self.prefs)
        menu = await f.async_step_by_event()
        self.assertEqual(menu["description_placeholders"]["summary_critical"], "Phones · 1 · Alarm")
        self.assertEqual(menu["description_placeholders"]["summary_battery"], "Phones · 1 · Alarm")
        await f.async_step_event_battery()
        await f.async_step_event_critical()
        self.assertEqual(json.dumps(self.prefs), before)
        result = await f.async_step_event_battery(self._event_request(importance="default"))
        self.assertEqual(result["step_id"], "by_event")
        self.assertEqual(result["description_placeholders"]["summary_battery"], "Phones · 2 · No speech")
        self.assertEqual(result["description_placeholders"]["summary_critical"], "Phones · 1 · Alarm")
        self.assertEqual(json.dumps(self.prefs), before)
        prefs = f.config_entry.options
        self.assertTrue(prefs["split_battery"])
        self.assertEqual(prefs["kinds"], ["ring", "battery", "critical"])
        self.assertEqual(prefs["voice_kinds"], ["critical"])
        self.assertEqual(prefs["android_channels"], {"battery": "Nursery", "critical": "Old"})
        self.assertEqual(prefs["android_importance"], {"battery": "default", "critical": "max"})
        self.assertEqual(prefs["ios_levels"], {"critical": "critical"})
        self.assertEqual(prefs["ios_critical"], ["critical"])
        self.assertEqual(prefs["ios_sounds"], {"critical": "old.wav"})
        self.assertEqual(prefs["phone_rules"]["first"]["silent"], ["battery", "critical"])
        self.assertEqual(prefs["phone_rules"]["second"]["muted"], ["motion", "critical"])
        self.assertEqual(prefs["revision"], "original")
        self.assertEqual(self.reloads, ["demo"])
        # Saving the same page twice must never re-link critical settings.
        await f.async_step_event_battery(self._event_request(importance="default"))
        self.assertEqual(self.reloads, ["demo"])

    async def test_critical_first_does_not_enable_a_disabled_low_battery_rule(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"]["VRC400"] = {"entry": "portable"}
        request = self._event_request(phones=["first"], voice="music_stream", ios_level="critical")
        self.assertEqual((await f.async_step_event_critical(request))["step_id"], "confirm_event_critical")
        confirm = f.async_step_confirm_event_critical
        self.assertIn("confirm", (await confirm({"confirm": False, "navigation": "save"}))["errors"])
        self.assertEqual((await confirm({"navigation": "back"}))["step_id"], "event_critical")
        self.assertIs(f.config_entry.options, self.prefs)
        await f.async_step_event_critical(request)
        self.assertEqual((await confirm({"confirm": True, "navigation": "save"}))["step_id"], "by_event")
        prefs = f.config_entry.options
        self.assertEqual(prefs["kinds"], ["ring", "critical"])
        self.assertEqual(prefs["voice_streams"], {"critical": "music_stream"})
        self.assertEqual(prefs["voice_stream"], "alarm_stream")
        self.assertEqual(prefs["ios_critical"], ["critical"])
        self.assertEqual(prefs["limited_audiences"], ["critical"])
        self.assertEqual(prefs["phone_rules"]["second"], {"entry": "second", "muted": ["critical"]})
        # A newly registered phone cannot join the restricted audience by accident.
        self.rows["third"] = Stub(id="third", config_entry_id="three", entity_id="notify.third",
                                  platform="mobile_app", disabled_by=None)
        f._kinds = prefs["kinds"]
        f._rows = [*self.phones, dict(phone="third", entry="three", owner=None, label="third")]
        added = f._save()["data"]
        self.assertEqual(added["phone_rules"]["third"], {"entry": "three", "muted": ["critical"]})

    async def test_event_validation_and_stale_confirmations_do_not_commit(self):
        self.install_entries()
        f = self.flow
        edit = f.async_step_event_ring
        for changes, key, error in (
            ({"phones": []}, "phones", "missing_recipient"),
            ({"channel": "   "}, "channel", "invalid_channel"),
            ({"ios_sound": "../bad.wav"}, "ios_sound", "invalid_sound"),
            ({"ios_level": "critical", "ios_sound": "none"}, "ios_sound", "critical_sound"),
        ):
            result = await edit(self._event_request(**changes))
            self.assertEqual(result["errors"][key], error)
        for changes in ({"phones": ["third"]}, {"voice": "loud"}, {"actions": ["RV100_9"]},
                        {"event_cameras": ["RV100_9"]}):
            self.assertEqual((await edit(self._event_request(**changes)))["reason"], "changed")
        await edit(self._event_request(ios_level="critical"))
        f.config_entry.options = {**self.prefs, "revision": "new"}
        self.assertEqual((await f.async_step_confirm_event_critical(
            {"confirm": True, "navigation": "save"}))["reason"], "changed")
        self.assertEqual(self.reloads, [])

    async def test_monitor_alerts_keep_independent_voice_and_critical_opt_in(self):
        self.install_entries()
        f = self.flow
        self.prefs.update(monitor={"RV100": {"binding": {}, "climate": {"temperature": True}}})
        await f.async_step_event_connectivity(self._event_request(enabled=False))
        await f.async_step_event_climate(self._event_request(voice="music_stream", ios_level="critical"))
        result = await f.async_step_confirm_event_critical({"confirm": True, "navigation": "save"})
        self.assertEqual(result["description_placeholders"]["summary_climate"], "Phones · 2 · Media")
        await f.async_step_ios({"navigation": "save"})
        await f.async_step_voice({"voice_kinds": ["ring"], "voice_stream": "alarm_stream", "navigation": "save"})
        prefs = f.config_entry.options
        self.assertEqual(prefs["disabled_monitors"], ["connectivity"])
        self.assertEqual(prefs["voice_kinds"], ["ring", "climate"])
        self.assertEqual(prefs["voice_streams"], {"climate": "music_stream"})
        self.assertEqual(prefs["ios_critical"], ["climate"])

    async def test_event_cameras_are_per_binding_and_preserved_by_old_forms(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"]["VRC400"] = {"entry": "portable"}
        for kind in self.module.recipients.ALERTS:
            form = await getattr(f, "async_step_event_" + kind)()
            self.assertEqual("event_cameras" in form["data_schema"], kind in ("motion", "sound", "cry", "ring"))
        await f.async_step_event_ring(self._event_request(event_cameras=["RV100"]))
        await f.async_step_event_cry(self._event_request(event_cameras=[]))
        await f.async_step_event_ring(self._event_request(importance="high"))
        prefs = f.config_entry.options
        self.assertEqual(prefs["event_camera_exclusions"], {
            "ring": {"VRC400": {"entry": "portable"}},
            "cry": {"RV100": {}, "VRC400": {"entry": "portable"}},
        })
        self.assertNotIn("monitor", prefs)
        mode = Stub(_active=lambda: self.module.recipients.ALL, last_sent={})
        f.hass.data["ramili_talk"] = Stub(call=None, pair=None, notification_mode=mode)
        report = (await f.async_step_routing())["description_placeholders"]["report"]
        self.assertEqual(report.count("Call button (camera not selected)"), 2)
        self.assertEqual(report.count("Crying (camera not selected)"), 4)
        await f.async_step_event_ring(self._event_request(event_cameras=["RV100", "VRC400"]))
        self.assertNotIn("ring", f.config_entry.options["event_camera_exclusions"])
        await f.async_step_event_cry(self._event_request(event_cameras=["RV100", "VRC400"]))
        self.assertEqual(f.config_entry.options["event_camera_exclusions"], {})

    async def test_event_quiet_hours_and_attachments_remain_camera_specific(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"]["RV100_2"] = {"entry": "other"}
        self.prefs.update(
            monitor={"RV100": {"binding": {}, "status": {"actions": True, "tuya": True}},
                     "RV100_2": {"binding": {"entry": "old"}, "status": {"actions": True}}},
            repeat_seconds={"sound": 5}, quiet_hours={"start": "22:00:00", "end": "07:00:00"},
        )
        edit = f.async_step_event_motion
        bad = await edit(self._event_request(repeat=3601, night=False))
        self.assertEqual(bad["errors"], {"repeat": "invalid_interval"})
        await edit(self._event_request(repeat=120, night=False, snapshots=["RV100_2"]))
        prefs = f.config_entry.options
        self.assertEqual(prefs["repeat_seconds"], {"motion": 120, "sound": 5})
        self.assertEqual(prefs["ignore_quiet_hours"], ["motion"])
        first = prefs["monitor"]["RV100"]["status"]
        second = prefs["monitor"]["RV100_2"]
        self.assertEqual(first["event_attachments"], {"motion": {"actions": False}})
        self.assertEqual(second["binding"], {"entry": "other"})
        self.assertEqual(second["status"], {"event_attachments": {"motion": {"snapshots": True}}})
        self.assertIsNone(self.module.recipients.suppressed(prefs, self.phones[0], "motion", "RV100", {}))
        self.assertEqual(self.module.recipients.suppressed(prefs, self.phones[0], "sound", "RV100", {}), "night")
        f._monitor_slot = "RV100"
        form = await f.async_step_monitor_attachments()
        self.assertIn("reset", form["data_schema"])
        await f.async_step_monitor_attachments({"reset": True, "snapshots": False, "actions": False,
                                               "navigation": "save"})
        self.assertEqual(f.config_entry.options["monitor"]["RV100"]["status"],
                         {"actions": False, "snapshots": False, "tuya": True})

    async def test_button_defaults_and_independent_choices_by_camera_and_event(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"].update(VRC400={"entry": "portable"}, RV100_2={"entry": "new"})
        self.prefs["monitor"] = {
            "RV100": {"binding": {}, "status": {
                "actions": True, "tuya": True, "event_attachments": {"cry": {"actions": False}},
            }},
            "VRC400": {"binding": {"entry": "portable"}, "status": {
                "event_attachments": {"cry": {"actions": True, "snapshots": True}},
            }},
            "RV100_2": {"binding": {"entry": "old"}, "status": {
                "event_attachments": {"ring": {"buttons": ["light"]}},
            }},
        }
        before = json.dumps(self.prefs)
        suggested = {}

        def capture(schema, values):
            suggested.update(values)
            return schema

        f.add_suggested_values_to_schema = capture
        keys = ("button_camera", "button_light", "button_pause")
        for kind, expected in (("ring", "RV100"), ("cry", "VRC400"), ("motion", "RV100"), ("sound", "RV100")):
            schema = (await getattr(f, "async_step_event_" + kind)())["data_schema"]
            self.assertNotIn("actions", schema)
            for key in keys:
                self.assertTrue(schema[key]["multiple"])
                self.assertEqual(suggested[key], [expected])
        payload = self._event_request(
            button_camera=["VRC400"], button_light=["RV100", "VRC400"], button_pause=[],
            snapshots=["RV100"], repeat=30, night=True,
        )
        await f.async_step_event_motion(payload)
        self.assertEqual(json.dumps(self.prefs), before)
        stored = f.config_entry.options["monitor"]
        self.assertEqual(stored["RV100"]["status"], {
            "actions": True, "tuya": True, "event_attachments": {
                "cry": {"actions": False}, "motion": {"buttons": ["light"], "snapshots": True},
            },
        })
        self.assertEqual(stored["VRC400"]["status"]["event_attachments"], {
            "cry": {"actions": True, "snapshots": True}, "motion": {"buttons": ["camera", "light"]},
        })
        await f.async_step_event_motion()
        for key in (*keys, "snapshots"):
            self.assertEqual(suggested[key], payload[key])
        await f.async_step_event_motion(payload)
        self.assertEqual(self.reloads, ["demo"])
        await f.async_step_event_motion({**payload, **dict.fromkeys(keys, [])})
        stored = f.config_entry.options["monitor"]
        self.assertEqual(stored["RV100"]["status"]["event_attachments"]["motion"],
                         {"actions": False, "snapshots": True})
        self.assertNotIn("motion", stored["VRC400"]["status"]["event_attachments"])
        await f.async_step_event_motion({**payload, **dict.fromkeys(keys, ["RV100", "VRC400"]), "snapshots": []})
        stored = f.config_entry.options["monitor"]
        self.assertNotIn("motion", stored["RV100"]["status"]["event_attachments"])
        self.assertEqual(stored["VRC400"]["status"]["event_attachments"]["motion"], {"actions": True})
        f._monitor_slot = "VRC400"
        await f.async_step_monitor_attachments({"reset": True, "navigation": "save"})
        self.assertNotIn("event_attachments", f.config_entry.options["monitor"]["VRC400"]["status"])
        self.assertEqual(f.config_entry.options["monitor"]["RV100"], stored["RV100"])

    async def test_reject_invalid_button_choices_and_stale_forms(self):
        self.install_entries()
        f = self.flow
        for invalid in ({"button_camera": ["RV100_3"]}, {"button_light": "RV100"}, {"button_pause": None},
                        {"button_pause": [[]]}, {"button_new": ["RV100"]},
                        {"actions": ["RV100"], "button_camera": []}):
            self.assertEqual((await f.async_step_event_ring(self._event_request(**invalid)))["reason"], "changed")
        payload = self._event_request(button_camera=["RV100"], button_pause=[], button_light=[])
        self.assertEqual((await f.async_step_event_climate(payload))["reason"], "changed")
        await f.async_step_event_ring()
        f.config_entry.data = {"cameras": {"RV100": {"entry": "new"}}}
        self.assertEqual((await f.async_step_event_ring(payload))["reason"], "changed")
        self.assertEqual(self.reloads, [])

    async def test_three_sections_and_platforms_are_visible_without_phones(self):
        self.flow.config_entry.options = {}
        menu = (await self.flow.async_step_init())["menu_options"]
        self.assertEqual(menu, ["monitor", "notifications", "readiness"])
        notifications = (await self.flow.async_step_notifications())["menu_options"]
        self.assertEqual(notifications, [
            "phones", "by_event", "events", "phone", "appearance",
            "android", "ios", "voice", "quiet", "init",
        ])
        for file in ("strings.json", "translations/ru.json", "translations/en.json"):
            steps = json.loads((ROOT / file).read_text(encoding="utf-8"))["options"]["step"]
            self.assertEqual(list(steps["init"]["menu_options"]), menu)
            self.assertEqual(list(steps["notifications"]["menu_options"]), notifications)
            self.assertEqual(set(steps["appearance"]["data"]), {
                "rv100", "vrc400", "rv100_2", "vrc400_2", "dashboard_path", "navigation", "names"
            })
            self.assertNotIn("volume", steps)
            self.assertNotIn("journal", steps)
            self.assertNotIn("connections", steps)
        for method in (self.flow.async_step_events, self.flow.async_step_voice):
            result = await method()
            self.assertEqual(result["step_id"], "choose_phones")
            self.assertEqual(result["menu_options"], ["phones", "notifications", "init"])
        result = await self.flow.async_step_test_notification()
        self.assertEqual(result["menu_options"], ["phones", "readiness", "init"])

    async def test_checks_include_connections_without_private_ids_or_side_effects(self):
        flow = self.flow
        flow.config_entry.data["cameras"]["VRC400"] = {}
        flow.hass.data["ramili_talk"] = Stub(
            pair=None, call=None, pairing_status=lambda model: model == "RV100"
        )
        self.module.readiness.form_values = lambda hass, data, *, effective: {
            "rv100_camera": "camera.demo", "rv100_volume": "number.speaker",
            "vrc400_camera": "camera.other",
        }
        states = {"camera.demo": "idle", "number.speaker": "2", "camera.other": "unavailable"}
        flow.hass.states.get = lambda eid: Stub(state=states[eid])
        before = json.dumps(flow.config_entry.options)
        result = await flow.async_step_readiness()
        self.assertEqual(result["menu_options"], ["routing", "test_notification", "test_voice", "init"])
        self.assertNotIn("data", result)
        detail = result["description_placeholders"]["report"]
        self.assertIn("ONVIF ✓ · Tuya Local ✓ · Profile ✓ · Smart Life ✓", detail)
        self.assertIn("ONVIF — · Tuya Local — · Profile ✓ · Smart Life —", detail)
        self.assertIn("Check the volume entity", detail)
        for key in (*states, "first", "second"):
            self.assertNotIn(key, detail)
        self.assertEqual(json.dumps(flow.config_entry.options), before)
        self.module.recipients.send_test.assert_not_awaited()

    async def test_checks_without_runtime_or_selected_second_camera(self):
        self.flow.hass.config.language = "ru"
        result = await self.flow.async_step_readiness()
        detail = result["description_placeholders"]["report"]
        self.assertIn("RV100", detail)
        self.assertNotIn("VRC400", detail)
        self.assertIn("Профиль —", detail)
        self.assertNotIn("Smart Life ✓", detail)
        self.assertNotIn("data", result)
        self.module.recipients.send_test.assert_not_awaited()

    async def test_appearance_preserves_delivery_and_voice(self):
        appearance = self.flow.async_step_appearance
        self.flow.config_entry.data["cameras"]["VRC400"] = {}
        self.prefs["voice_kinds"] = ["ring"]
        self.assertIn("appearance", (await self.flow.async_step_notifications())["menu_options"])
        self.assertEqual(list((await appearance())["data_schema"]), [
            "rv100", "vrc400", "dashboard_path", "navigation"
        ])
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
        self.assertEqual(list((await appearance())["data_schema"]), ["rv100", "dashboard_path", "navigation"])
        for fields in ({}, {"rv100": "", "dashboard_path": ""}):
            self.assertEqual((await appearance(fields))["data"], {
                "camera_names": {"RV100": "RV100"}, "dashboard_path": "/lovelace/0",
            })

    async def test_view_list_uses_panel_and_view_names_and_refreshes(self):
        self.flow.hass.config.language = "ru"
        home = Stub(config={"title": "Дом"}, async_load=AsyncMock(return_value={
            "views": [{"title": "Климат"}, {"title": "Видеоняни", "path": "monitor"}]
        }))
        family = Stub(config={"title": "Семья"}, async_load=AsyncMock(return_value={
            "views": [{"title": "Видеоняни", "path": "monitor", "subview": True}]
        }))
        dashboards = {"dashboard-home": home, "dashboard-family": family}
        self.flow.hass.data["lovelace"] = Stub(dashboards=dashboards)
        appearance = self.flow.async_step_appearance
        selector = (await appearance())["data_schema"]["dashboard_path"]
        self.assertEqual(selector["mode"], "dropdown")
        self.assertFalse(selector["multiple"])
        self.assertFalse(selector.get("custom_value"))
        options = {o["value"]: o["label"] for o in selector["options"]}
        self.assertEqual(options["/dashboard-home/0"], "Дом → Климат")
        self.assertEqual(options["/dashboard-home/monitor"], "Дом → Видеоняни")
        path = "/dashboard-family/monitor"
        self.assertEqual(options[path], "Семья → Видеоняни")
        saved = (await appearance({"dashboard_path": path}))["data"]
        self.assertEqual(saved["dashboard_path"], path)
        for model in ("RV100", "VRC400"):
            payload = self.module.recipients._android_data("ring", model, "demo", saved, False)
            self.assertEqual(payload["clickAction"], f"{path}?ramili-view={model}")
        home.async_load.assert_awaited_once_with(False)
        del dashboards["dashboard-family"]
        self.assertNotIn(path, str((await appearance())["data_schema"]))
        self.module.recipients.send_test.assert_not_awaited()

    async def test_dashboard_failures_keep_saved_and_manual_choices(self):
        saved = "/dashboard-offline/camera"
        self.prefs["dashboard_path"] = saved
        for exc in (RuntimeError(), FileNotFoundError(), ValueError()):
            broken = Stub(config=None, async_load=AsyncMock(side_effect=exc))
            working = Stub(config=None, async_load=AsyncMock(return_value={
                "title": "Home", "views": [{"title": "Kids", "path": "room"}]
            }))
            self.flow.hass.data["lovelace"] = Stub(dashboards={
                "dashboard-offline": broken, None: working,
            })
            selector = (await self.flow.async_step_appearance())["data_schema"]["dashboard_path"]
            options = {o["value"]: o["label"] for o in selector["options"]}
            self.assertEqual(options["/lovelace/room"], "Home → Kids")
            self.assertIn(saved, options)
            self.assertIn("manual", options)
            self.assertIn("/lovelace/0", options)

    async def test_yaml_precedence_duplicate_names_and_numeric_routes(self):
        shadowed = Stub(async_load=AsyncMock())
        dashboard = Stub(config={"require_admin": True}, async_load=AsyncMock(return_value={
            "title": "Family", "views": [
                {"title": "Camera", "path": "a"}, {"title": "Camera", "path": "b"},
                {"path": "двор"}, {"path": "a"}, {"path": "0"}, {"path": "x?fake"},
            ]
        }))
        self.flow.hass.data["lovelace"] = Stub(dashboards={
            None: shadowed, "lovelace": dashboard, "developer-tools": shadowed,
        })
        options = await self.module.dashboard_views.dashboard_choices(self.flow.hass, "")
        self.assertNotEqual(options["/lovelace/a"], options["/lovelace/b"])
        self.assertIn("admin", options["/lovelace/a"])
        for i in range(2, 6):
            self.assertIn(f"/lovelace/{i}", options)
        for path in options:
            self.assertEqual(self.module.recipients.clean_path(path), path)
        shadowed.async_load.assert_not_awaited()

    async def test_manual_path_requires_confirmation_and_preserves_other_options(self):
        self.prefs["dashboard_path"] = "/dashboard-old/room"
        appearance = self.flow.async_step_appearance
        error = await appearance({"rv100": "<bad>", "dashboard_path": "manual"})
        self.assertEqual(error["errors"], {"rv100": "invalid_name"})
        step = await appearance({"rv100": "Nursery", "dashboard_path": "manual"})
        self.assertEqual(step["step_id"], "manual_path")
        self.assertNotIn("data", step)
        manual = self.flow.async_step_manual_path
        for invalid in ("//bad.example/x", "https://example.invalid", "/api/token",
                        "/lovelace/0?bad=1", "/dashboard-main/../other"):
            result = await manual({"dashboard_path": invalid})
            self.assertEqual(result["errors"], {"dashboard_path": "invalid_path"})
            self.assertNotIn("data", result)
        path = "/dashboard-custom/nursery"
        result = await manual({"dashboard_path": path})
        self.assertEqual(result["data"], {
            **self.prefs, "camera_names": {"RV100": "Nursery"}, "dashboard_path": path,
        })
        self.assertEqual(self.prefs["dashboard_path"], "/dashboard-old/room")
        self.module.recipients.send_test.assert_not_awaited()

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
        self.assertEqual(list((await voice())["data_schema"]), ["voice_kinds", "voice_stream", "navigation"])
        for kind, stream in (("cry", "alarm_stream"), ("ring", "other")):
            result = await voice(dict(voice_kinds=[kind], voice_stream=stream))
            self.assertEqual(result["reason"], "changed")
        for kinds in ([], ["ring"]):
            saved = await voice(dict(voice_kinds=kinds, voice_stream="music_stream"))
            self.assertEqual(saved["data"], {**self.prefs, "voice_kinds": kinds,
                                             "voice_stream": "music_stream"})

    async def test_setup_check_is_read_only_and_links_to_settings(self):
        info = await self.flow.async_step_readiness()
        self.assertIn("routing", info["menu_options"])
        self.assertIn("test_notification", info["menu_options"])
        self.assertIn("RV100", info["description_placeholders"]["report"])
        self.assertNotIn("data", info)
        self.module.recipients.send_test.assert_not_awaited()

    async def test_platform_form_channels_custom_levels_and_reset(self):
        self.flow.config_entry.data["cameras"]["VRC400_2"] = {}
        form = await self.flow.async_step_android()
        self.assertEqual(len(form["data_schema"]), 6)
        self.assertTrue(form["data_schema"]["event_ring"].schema["ring"]["custom_value"])
        for invalid in (" leading", "bad\nname", "A"*65):
            result = await self.flow.async_step_android({"ring": invalid})
            self.assertEqual(result["errors"]["ring"], "invalid_channel")
        values = {"ring": "My doorbell", "ring_level": "high", "cry": "Alarm", "cry_level": "max"}
        saved = (await self.flow.async_step_android(values))["data"]
        self.assertEqual(saved["android_channels"], {"ring": "My doorbell", "cry": "Alarm"})
        self.assertEqual(saved["android_importance"], {"ring": "high", "cry": "max"})
        self.assertEqual(saved["voice_stream"], self.prefs["voice_stream"])
        self.assertNotIn("android_channels", self.prefs)
        self.module.recipients.send_test.assert_not_awaited()

    async def test_critical_sound_requires_second_confirmation(self):
        ios = self.flow.async_step_ios
        for invalid in ("../a.caf", "https://example.invalid/x.wav", "not-a-filename", "a.mp3"):
            result = await ios({"cry": invalid})
            self.assertEqual(result["errors"]["cry"], "invalid_sound")
        self.assertEqual((await ios({"ring_level": "critical", "ring": "none"}))["errors"],
                         {"ring": "critical_sound"})
        saved = (await ios({"motion_level": "time-sensitive", "motion": "default"}))["data"]
        self.assertEqual(saved["ios_critical"], [])
        result = await ios({"cry_level": "critical", "cry": "Bell.caf"})
        self.assertEqual(result["step_id"], "confirm_critical")
        self.assertNotIn("data", result)
        confirm = self.flow.async_step_confirm_critical
        for invalid in (False, 1, "true"):
            self.assertIn("confirm", (await confirm({"confirm": invalid}))["errors"])
        data = (await confirm({"confirm": True}))["data"]
        self.assertEqual(data["ios_critical"], ["cry"])
        self.assertEqual(data["ios_sounds"], {"cry": "Bell.caf"})
        self.module.recipients.send_test.assert_not_awaited()

    async def test_quiet_schedule_intervals_and_reset(self):
        step = self.flow.async_step_quiet
        self.assertEqual(set((await step())["data_schema"]), {
            "navigation", "enabled", "start", "end", "motion", "sound"
        })
        for start in ("25:34", "23:00:60", None):
            result = await step(dict(enabled=True, start=start, end="08:00"))
            self.assertEqual(result["errors"], {"start": "invalid_time"})
        result = await step(dict(enabled=True, start="07:00", end="07:00:00"))
        self.assertEqual(result["errors"], {"end": "same_time"})
        for n in (False, 3.5, 3601, -1):
            self.assertIn("sound", (await step({"sound": n}))["errors"])
        data = (await step(dict(enabled=True, start="23:00", end="06:45:00", motion=60, sound=5)))["data"]
        self.assertEqual(data["quiet_hours"], {"start": "23:00:00", "end": "06:45:00"})
        self.assertEqual(data["repeat_seconds"], {"motion": 60, "sound": 5})
        self.assertEqual((await step({"enabled": False}))["data"]["quiet_hours"], {})

    async def test_ui_language_does_not_change_the_server_or_android_channels(self):
        flow = self.flow
        module = self.module.config_flow
        flow.hass.config.language = "ru"
        module.current_request.get = lambda: {"hass_user": Stub(id="viewer")}
        store = module.async_user_store
        store.return_value = Stub(data={"language": {"language": "en"}})
        await flow.async_step_init()
        store.assert_awaited_once_with(flow.hass, "viewer")
        self.assertIn("Call button", flow._events().values())
        self.assertEqual(flow._streams()["alarm_stream"], "Alarm")
        self.assertEqual(flow.hass.config.language, "ru")
        self.assertEqual(self.module.recipients.default_channel(flow.hass), "Видеоняни")
        report = (await flow.async_step_readiness())["description_placeholders"]["report"]
        self.assertIn("Profile", report)
        self.assertNotRegex(report, "[А-Яа-яЁё]")
        choices = (await flow.async_step_appearance())["data_schema"]["dashboard_path"]["options"]
        self.assertIn("Enter a path manually…", [v["label"] for v in choices])
        store.return_value = Stub(data={"language": {"language": "de"}})
        await flow.async_step_init()
        self.assertIn("Call button", flow._events().values())
        store.side_effect = OSError()
        await flow.async_step_init()
        self.assertIn("Вызов кнопкой на камере", flow._events().values())
        store.side_effect = None
        store.return_value = Stub(data={"language": {"language": "ru-RU"}})
        flow.hass.config.language = "en"
        await flow.async_step_init()
        self.assertEqual(flow._streams()["alarm_stream"], "Будильник")
        self.assertEqual(self.module.recipients.default_channel(flow.hass), "Baby monitors")
        self.assertNotIn("language", str(self.prefs))

    async def test_first_non_russian_recipient_setup_preserves_english_channel_and_off_status(self):
        flow = self.flow
        flow.hass.config.language = "de"
        flow._user_language = "ru"
        flow.config_entry.options = {}
        flow._rows = self.phones
        flow._kinds = ["ring"]
        prefs = flow._save()["data"]
        self.assertEqual(prefs["recipient_language"], "en")
        self.assertEqual(self.module.recipients.default_channel(flow.hass, prefs), "Baby monitors")
        self.assertEqual(self.module.recipients.default_channel(flow.hass, self.prefs), "Видеоняни")
        flow.config_entry.options = prefs
        flow.hass.config.language = "ru"
        flow._user_language = "en"
        selector = Stub(current_option="Off", _active=lambda: self.module.recipients.OFF)
        flow.hass.data["ramili_talk"] = Stub(call=None, pair=None, notification_mode=selector,
                                            pairing_status=lambda slot: True)
        form = await flow.async_step_android()
        choices = form["data_schema"]["event_motion"].schema["motion"]["options"]
        self.assertIn("Baby monitors", choices)
        self.assertNotIn("Видеоняни", choices)
        report = (await flow.async_step_readiness())["description_placeholders"]["report"]
        self.assertIn("Select recipients", report)

    async def test_setup_language_and_profile_language_are_independent(self):
        module = self.module.config_flow
        wizard = module.RamiliFlow()
        wizard.hass = self.flow.hass
        wizard.hass.config.config_dir = "dummy"
        wizard.hass.async_add_executor_job = AsyncMock(return_value=("ready", ""))
        wizard._async_current_entries = lambda: []
        wizard._has_devices = lambda: True
        module.current_request.get = lambda: {"hass_user": Stub(id="viewer")}
        module.async_user_store.return_value = Stub(data={"language": {"language": "ru"}})
        module._ready = AsyncMock(return_value=True)
        module.suggestions = lambda *args: {}
        form = await wizard.async_step_prepare({})
        self.assertEqual(form["description_placeholders"]["slot"], "Новая камера")
        wizard.hass.async_add_executor_job.assert_awaited_once_with(module.prepare, "dummy", True, "en")

    async def test_speech_language_is_available_only_for_android_even_before_enabling_speech(self):
        step = self.flow.async_step_phone
        save = self.flow.async_step_phone_rules
        self.assertNotIn("voice_language", (await step({"phone": "first"}))["data_schema"])
        self.assertEqual((await save({"voice_language": "ru"}))["reason"], "changed")
        form = (await step({"phone": "second"}))["data_schema"]
        self.assertNotIn("silent", form)
        self.assertEqual(form["voice_language"]["options"], ["auto", "en", "ru"])
        self.assertEqual(form["voice_language"]["translation_key"], "voice_language")
        self.assertEqual((await save({"voice_language": "other"}))["reason"], "changed")
        selected = (await save({"voice_language": "ru"}))["data"]
        self.assertEqual(selected["phone_rules"], {
            "second": {"entry": "second", "voice_language": "ru", "muted": []}
        })
        self.assertEqual(selected["revision"], "original")
        self.assertNotIn("voice_kinds", selected)
        self.prefs.update(selected)
        kept = (await save({"pause": "15"}))["data"]
        self.assertEqual(kept["phone_rules"]["second"]["voice_language"], "ru")
        auto = (await save({"voice_language": "auto"}))["data"]
        self.assertNotIn("voice_language", auto["phone_rules"]["second"])
        self.module.recipients.send_test.assert_not_awaited()

    def test_translation_files_cover_the_same_options_and_placeholders(self):
        import re

        def structure(value):
            if isinstance(value, dict):
                return {k: structure(v) for k, v in value.items()}
            return sorted(re.findall(r"{[a-z_]+}", value))

        en = json.loads((ROOT / "translations/en.json").read_text(encoding="utf-8"))
        ru = json.loads((ROOT / "translations/ru.json").read_text(encoding="utf-8"))
        source = json.loads((ROOT / "strings.json").read_text(encoding="utf-8"))
        def resolve(value):
            if isinstance(value, dict):
                return {k: resolve(v) for k, v in value.items()}
            if value.startswith("[%key:component::ramili_talk::"):
                target = source
                for key in value.removeprefix("[%key:component::ramili_talk::").removesuffix("%]").split("::"):
                    target = target[key]
                return target
            return value

        self.assertEqual(en, resolve(source))
        self.assertEqual(structure(en), structure(ru))
        self.assertNotRegex(json.dumps(en, ensure_ascii=False), "[А-Яа-яЁё]")
        for lang in (en, ru):
            self.assertEqual(list(lang["selector"]["voice_language"]["options"]), ["auto", "en", "ru"])

    async def test_per_phone_rules_and_pause_bound_to_registration(self):
        self.prefs.update(kinds=["ring", "sound"], voice_kinds=["ring"])
        self.assertEqual((await self.flow.async_step_phone({"phone": "other"}))["reason"], "changed")
        form = await self.flow.async_step_phone({"phone": "first"})
        self.assertNotIn("silent", form["data_schema"])
        form = await self.flow.async_step_phone({"phone": "second"})
        self.assertIn("silent", form["data_schema"])
        rules = self.flow.async_step_phone_rules
        self.assertEqual((await rules({"pause": "500"}))["reason"], "changed")
        self.assertEqual((await rules({"muted": ["unknown"]}))["reason"], "changed")
        now = self.module.recipients.local_now().timestamp()
        for value in (0, 15, 30, 60):
            data = (await rules({"pause": str(value), "muted": ["sound"], "silent": ["ring"]}))["data"]
            self.assertEqual(data["phone_rules"], {"second": {
                "entry": "second", "muted": ["sound"], "silent": ["ring"],
                "pause_until": now + value * 60 if value else 0,
            }})
        self.assertNotIn("phone_rules", self.prefs)
        self.prefs.update(data)
        self.flow._rows = [self.phones[0]]
        self.flow._kinds = self.prefs["kinds"]
        self.assertEqual(self.flow._save()["data"]["phone_rules"], {})

    async def test_routing_is_a_preview_without_network_or_delivery(self):
        self.prefs.update(kinds=["motion", "ring"], voice_kinds=["ring"],
                          quiet_hours={"start": "22:00:00", "end": "06:00:00"})
        mode = Stub(_active=lambda: self.module.recipients.ALL, last_sent={})
        self.flow.hass.data["ramili_talk"] = Stub(call=None, pair=None, notification_mode=mode)
        result = await self.flow.async_step_routing()
        report = result["description_placeholders"]["report"]
        self.assertIn("Motion (quiet hours)", report)
        self.assertEqual(report.count("🔊"), 1)
        self.assertEqual(report.count("Call button"), 2)
        self.assertNotIn("notify.", report)
        self.assertNotIn("data", result)
        mode._active = lambda: self.module.recipients.HOME
        report = (await self.flow.async_step_routing())["description_placeholders"]["report"]
        self.assertIn("home presence unconfirmed", report)
        self.assertNotIn("Call button", report)
        self.module.recipients.send_test.assert_not_awaited()
        self.module.recipients.test_event.assert_not_awaited()

    async def test_routing_includes_only_opted_in_monitors_with_matching_cameras(self):
        self.prefs.update(kinds=["motion"], quiet_hours={"start": "22:00:00", "end": "06:00:00"},
                          monitor={
                              "RV100": {"binding": {"entry": "old"}, "status": {"tuya": True}},
                              "VRC400": {"binding": {"entry": "current"},
                                         "status": {"power": True, "onvif": True, "tuya": False},
                                         "climate": {"temperature": True, "humidity": False}},
                          })
        self.flow.config_entry.data["cameras"]["VRC400"] = {"entry": "current"}
        mode = Stub(_active=lambda: "Только second", last_sent={})
        self.flow.hass.data["ramili_talk"] = Stub(call=None, pair=None, notification_mode=mode)
        report = (await self.flow.async_step_routing())["description_placeholders"]["report"]
        self.assertIn("Motion (quiet hours)", report)
        self.assertIn("ONVIF connection", report)
        self.assertEqual(report.count("External power"), 1)
        self.assertIn("Temperature", report)
        self.assertNotIn("Humidity", report)
        self.assertNotIn("Tuya Local connection", report)
        self.assertNotIn("🔊", report)
        self.module.recipients.send_test.assert_not_awaited()

    async def test_routed_test_requires_confirmed_camera_and_event(self):
        self.flow.config_entry.data["cameras"]["VRC400_2"] = {}
        test = self.flow.async_step_test_notification
        cases = (await test())["data_schema"]["scenario"]["options"]
        self.assertIn("VRC400_2:battery", {opt["value"] for opt in cases})
        self.assertNotIn("RV100:battery", {opt["value"] for opt in cases})
        self.assertEqual((await test(dict(phone="first", scenario="RV100:battery", confirm=True)))["reason"], "changed")
        req = dict(phone="first", scenario="VRC400_2:battery")
        self.assertIn("confirm", (await test(req))["errors"])
        self.module.recipients.test_event.assert_not_awaited()
        self.assertEqual((await test(dict(req, confirm=True)))["reason"], "test_accepted")
        self.module.recipients.test_event.assert_awaited_once_with(
            self.flow.hass, self.flow.hass.registry, self.prefs, self.phones[0], "battery", "VRC400_2")
        self.module.recipients.send_test.assert_not_awaited()
        self.assertEqual((await test(dict(req, confirm=True)))["reason"], "changed")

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
                                        self.phones[1], "voice", "alarm_stream", prefs=self.prefs)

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

    async def test_resaving_same_phones_keeps_mode_and_voice(self):
        self.prefs["voice_kinds"] = ["ring"]
        self.flow._kinds = ["ring"]
        for rows in (self.phones, self.phones[::-1]):
            self.flow._rows = [dict(p) for p in rows]
            saved = self.flow._save()["data"]
            self.assertEqual(saved, {**self.prefs, "phones": rows})
        self.module.recipients.send_test.assert_not_awaited()

    async def test_editing_events_preserves_mode_and_only_enabled_voice_events(self):
        self.prefs.update(kinds=["ring", "sound"], voice_kinds=["ring", "sound"])
        self.flow._rows = self.phones
        self.flow._kinds = ["cry", "ring"]
        saved = self.flow._save()["data"]
        self.assertEqual(saved, {**self.prefs, "kinds": self.flow._kinds, "voice_kinds": ["ring"]})

    async def test_recipient_identity_changes_require_new_selection(self):
        self.prefs["voice_kinds"] = ["ring"]
        self.flow._kinds = ["ring"]
        first, second = self.phones
        self.rows["owner"] = Stub(id="owner", disabled_by=None, entity_id="person.owner")
        for changes in ({"owner": "owner"}, {"entry": "new"}):
            with self.subTest(changes=changes):
                self.flow._rows = [dict(first, **changes), second]
                self.rows["first"].config_entry_id = self.flow._rows[0]["entry"]
                changed = self.flow._save()["data"]
                self.assertNotEqual(changed["revision"], "original")
                self.assertEqual(changed["voice_kinds"], [])

    async def test_swapping_phone_labels_keeps_revision_and_all_speech_rules(self):
        self.prefs.update(voice_kinds=["ring", "cry", "climate"],
                          phone_rules={"first": {"entry": "first", "silent": ["ring"]}})
        self.flow._kinds = ["ring"]
        self.flow._rows = [dict(self.phones[1], label="first"), dict(self.phones[0], label="second")]
        saved = self.flow._save()["data"]
        self.assertEqual(saved["revision"], "original")
        self.assertEqual(saved["voice_kinds"], self.prefs["voice_kinds"])
        self.assertEqual(saved["phone_rules"], self.prefs["phone_rules"])
        self.flow.config_entry.options = saved
        self.flow._rows = self.phones
        again = self.flow._save()["data"]
        self.assertEqual(again["legacy_recipient_labels"], saved["legacy_recipient_labels"])
        self.flow._rows = self.phones[:1]
        self.assertFalse(self.flow._save()["data"]["legacy_recipient_labels"])

    async def test_stale_registration_is_rejected_even_for_unchanged_phones(self):
        self.flow._kinds = ["ring"]
        self.flow._rows = self.phones
        self.rows["first"].config_entry_id = "replacement"
        self.assertEqual(self.flow._save()["reason"], "changed")

    async def test_phone_change_disables_speech_but_keeps_camera_levels(self):
        self.flow.config_entry.options = {**self.prefs, "voice_kinds": ["ring"]}
        self.flow._rows = self.phones[:1]
        self.flow._kinds = ["ring"]
        changed = self.flow._save()["data"]
        self.assertEqual(changed["voice_kinds"], [])
        self.assertEqual(changed["talk_volumes"], {"RV100": 2})
        self.assertNotEqual(changed["revision"], "original")

    def install_entries(self):
        self.reloads = []
        self.flow.config_entry.entry_id = "demo"

        def update(entry, *, options):
            if entry.options == options:
                return False
            entry.options = options
            return True

        self.flow.hass.config_entries = Stub(
            async_update_entry=update, async_schedule_reload=self.reloads.append
        )

    def register_devices(self):
        self.rows["owner"] = Stub(id="owner", entity_id="person.owner", disabled_by=None)
        by_entity = {r.entity_id: r for r in self.rows.values()}
        self.flow.hass.registry.async_get = lambda key: self.rows.get(key) or by_entity.get(key)
        self.flow.hass.states.get = lambda eid: Stub(name=eid, state="unknown")
        self.flow.hass.states.async_all = lambda domain: [
            Stub(name=entity, entity_id=entity) for entity in by_entity if entity.startswith(domain + ".")
        ]

    async def test_first_setup_shows_both_thresholds_and_respects_the_choice(self):
        self.install_entries()
        self.register_devices()
        f = self.flow
        f.config_entry.options = {}
        f.config_entry.data = {"cameras": {"VRC400": {}}}
        await f.async_step_phones({"navigation": "next", "phones": ["first"]})
        step = await f.async_step_recipient({"navigation": "next", "label": "A", "owner": "none"})
        choices = [v["value"] for v in step["data_schema"]["kinds"]["options"]]
        self.assertIn("battery", choices)
        self.assertIn("critical", choices)
        await f.async_step_initial_events({"navigation": "save", "kinds": ["battery"]})
        prefs = self.module.recipients.event_preferences(f.config_entry.options, "critical")
        self.assertEqual(prefs["kinds"], ["battery"])
        self.assertTrue(prefs["split_battery"])

    async def test_first_recipients_require_events_and_explicit_delivery_selection(self):
        self.install_entries()
        self.register_devices()
        f = self.flow
        f.config_entry.options = {"talk_volumes": {"RV100": 2}}
        f.hass.config.language = "ru"
        start = await f.async_step_phones()
        self.assertEqual(list(start["data_schema"]), ["phones", "navigation"])
        data = {"navigation": "next", "phones": ["first", "second"]}
        one = await f.async_step_phones(data)
        self.assertEqual(one["step_id"], "recipient")
        self.assertEqual(one["description_placeholders"]["index"], "1")
        two = await f.async_step_recipient({"navigation":"next", "label":"A", "owner":"owner"})
        self.assertEqual(two["description_placeholders"]["index"], "2")
        self.assertFalse(two["last_step"])
        last = {"navigation":"next", "label":"B", "owner":"none"}
        pick = await f.async_step_recipient(last)
        self.assertEqual(pick["step_id"], "initial_events")
        back = await f.async_step_initial_events({"navigation":"back"})
        self.assertEqual(back["description_placeholders"]["index"], "2")
        pick = await f.async_step_recipient(last)
        self.assertEqual(pick["step_id"], "initial_events")
        errors = await f.async_step_initial_events({"navigation":"save", "kinds":[]})
        self.assertEqual(errors["errors"], {"kinds":"missing_kind"})
        self.assertEqual(self.reloads, [])
        self.assertNotIn("phones", f.config_entry.options)
        saved = await f.async_step_initial_events({"navigation":"save", "kinds":["ring", "sound"]})
        self.assertEqual(saved["step_id"], "notifications")
        self.assertIn("Получатели", saved["description_placeholders"]["status"])
        self.assertIn("Голос на Android", saved["description_placeholders"]["status"])
        self.assertEqual(self.reloads, ["demo"])
        prefs = f.config_entry.options
        self.assertEqual(prefs["phones"], [
            dict(self.phones[0], label="A", owner="owner"), dict(self.phones[1], label="B")
        ])
        self.assertEqual(prefs["kinds"], ["ring", "sound"])
        self.assertEqual(prefs["voice_kinds"], [])
        self.assertEqual(prefs["talk_volumes"], {"RV100": 2})
        self.assertTrue(prefs["revision"])
        self.module.recipients.send_test.assert_not_awaited()

    async def test_events_never_reopen_recipient_wizard_or_reset_existing_registration(self):
        self.install_entries()
        f = self.flow
        self.prefs.update(kinds=["ring", "motion"], voice_kinds=["motion", "ring"],
                          phone_rules={"first":{"entry":"first","muted":["ring"]}},
                          monitor={"RV100":{"binding":{},"status":{"snapshots":True}}})
        initial = await f.async_step_events()
        self.assertEqual(list(initial["data_schema"]), ["kinds", "navigation"])
        choices = initial["data_schema"]["kinds"]["options"]
        self.assertNotIn("battery", [v["value"] for v in choices])
        invalid = await f.async_step_events(dict(navigation="save", kinds=["battery"]))
        self.assertEqual(invalid["reason"], "changed")
        missing = await f.async_step_events(dict(navigation="save", kinds=[]))
        self.assertIn("kinds", missing["errors"])
        back = await f.async_step_events(dict(navigation="back", kinds=["motion"]))
        self.assertEqual(back["step_id"], "notifications")
        self.assertEqual(self.reloads, [])
        # No phone lookup is needed. Temporary unavailability must not drop a saved device.
        self.rows.clear()
        saved = await f.async_step_events(dict(navigation="save", kinds=["ring", "cry"]))
        self.assertEqual(saved["step_id"], "notifications")
        self.assertEqual(saved["description_placeholders"]["status"], "✓ Saved")
        self.assertEqual(f.config_entry.options, {
            **self.prefs, "kinds":["ring", "cry"], "voice_kinds":["ring"]
        })
        self.assertEqual(self.reloads, ["demo"])

    async def test_saved_phones_keep_events_and_unchanged_settings_do_not_reload(self):
        self.install_entries()
        self.register_devices()
        self.prefs["voice_kinds"] = ["ring"]
        f = self.flow
        for label in ("second", "renamed"):
            await f.async_step_phones({"navigation":"next","phones":["first","second"]})
            await f.async_step_recipient({"navigation":"next","label":"first","owner":"none"})
            result = await f.async_step_recipient({"navigation":"next","label":label,"owner":"none"})
            self.assertEqual(result["step_id"], "notifications")
            self.assertEqual(f.config_entry.options["kinds"], ["ring"])
            if label == "second":
                self.assertEqual(f.config_entry.options, self.prefs)
                self.assertEqual(self.reloads, [])
            else:
                self.assertEqual(result["description_placeholders"]["status"], "✓ Saved")
                self.assertEqual(f.config_entry.options["voice_kinds"], ["ring"])
                self.assertEqual(f.config_entry.options["revision"], "original")
                self.assertEqual(self.reloads, ["demo"])

    async def test_single_camera_skips_picker_and_separate_pages_preserve_status_fields(self):
        self.install_entries()
        f = self.flow
        old = {"seconds": 90, "onvif": True, "tuya": False, "frozen": True,
               "actions": True, "snapshots": False}
        self.prefs["monitor"] = {"RV100":{"binding":{}, "status":old, "timers":{"lullaby":30}}}
        menu = await f.async_step_monitor()
        self.assertEqual(menu["step_id"], "monitor_setup")
        self.assertNotIn("monitor", menu["menu_options"])
        status = await f.async_step_monitor_status()
        self.assertNotIn("snapshots", status["data_schema"])
        self.assertNotIn("actions", status["data_schema"])
        form = await f.async_step_attachments()
        self.assertEqual(form["step_id"], "monitor_attachments")
        self.assertEqual(list(form["data_schema"]),
                         ["snapshots", "button_camera", "button_light", "button_pause", "navigation"])
        self.assertEqual([k.default for k in form["data_schema"] if k.startswith("button_")], [True] * 3)
        result = await f.async_step_monitor_attachments({"navigation":"back","snapshots":True})
        self.assertEqual(result["step_id"], "notifications")
        self.assertEqual(self.reloads, [])
        await f.async_step_attachments()
        saved = await f.async_step_monitor_attachments(
            {"navigation":"save","actions":False,"snapshots":True})
        self.assertEqual(saved["step_id"], "notifications")
        monitor = f.config_entry.options["monitor"]["RV100"]
        self.assertEqual(monitor["status"], {**old, "snapshots":True, "actions":False})
        self.assertEqual(monitor["timers"]["lullaby"], 30)
        await f.async_step_monitor()
        saved = await f.async_step_monitor_status({"navigation":"save","seconds":60,"tuya":True})
        self.assertEqual(saved["step_id"], "monitor_setup")
        self.assertEqual(f.config_entry.options["monitor"]["RV100"]["status"], {
            "seconds":60, "snapshots":True, "actions":False, "tuya":True, "frozen":False,"onvif":False,
        })
        self.assertEqual(self.reloads, ["demo","demo"])
        self.assertEqual(self.prefs["monitor"]["RV100"]["status"], old)

    async def test_camera_default_subset_keeps_event_exceptions_until_explicit_reset(self):
        self.install_entries()
        f = self.flow
        overrides = {
            "ring": {"actions": True}, "cry": {"actions": False},
            "sound": {"buttons": ["pause"]}, "motion": {"snapshots": False},
        }
        old = {"actions": True, "event_attachments": overrides, "onvif": True}
        self.prefs["monitor"] = {"RV100": {"binding": {}, "status": old}}
        form = await f.async_step_attachments()
        self.assertIn("Motion", form["description_placeholders"]["overrides"])
        self.assertEqual(list(form["data_schema"]), [
            "snapshots", "button_camera", "button_light", "button_pause", "reset", "navigation",
        ])
        edit = f.async_step_monitor_attachments
        payload = dict(navigation="save", snapshots=True, button_camera=True, button_light=True, button_pause=False)
        for invalid in ({"button_pause": "no"}, {"button_new": True}, {"actions": True}, {"reset": 1}):
            self.assertEqual((await edit({**payload, **invalid}))["reason"], "changed")
        self.assertEqual(self.reloads, [])
        await edit(payload)
        status = f.config_entry.options["monitor"]["RV100"]["status"]
        self.assertEqual(status, {"snapshots": True, "buttons": ["camera", "light"],
                                  "event_attachments": overrides, "onvif": True})
        buttons = self.module.recipients.notification_buttons
        self.assertEqual(buttons(status, "ring"), ["camera", "light", "pause"])
        self.assertEqual(buttons(status, "cry"), [])
        self.assertEqual(buttons(status, "sound"), ["pause"])
        self.assertEqual(buttons(status, "motion"), ["camera", "light"])
        self.assertEqual(buttons(status, "battery"), [])
        form = await f.async_step_attachments()
        self.assertEqual([k.default for k in form["data_schema"] if k != "navigation"],
                         [True, True, True, False, False])
        stale = await edit({"actions": True, "navigation": "save"})
        self.assertEqual(stale["reason"], "changed")
        await edit({**payload, "reset": False})
        self.assertEqual(self.reloads, ["demo"])
        await edit({**payload, "reset": True})
        self.assertEqual(f.config_entry.options["monitor"]["RV100"]["status"],
                         {"snapshots": True, "buttons": ["camera", "light"], "onvif": True})
        self.assertNotIn("reset", (await f.async_step_attachments())["data_schema"])
        await edit({**payload, "button_pause": True})
        self.assertEqual(f.config_entry.options["monitor"]["RV100"]["status"],
                         {"snapshots": True, "actions": True, "onvif": True})
        await edit({**payload, "button_light": False, "button_camera": False})
        self.assertEqual(f.config_entry.options["monitor"]["RV100"]["status"],
                         {"snapshots": True, "actions": False, "onvif": True})

    async def test_event_selection_relative_to_partial_camera_default(self):
        self.install_entries()
        f = self.flow
        self.prefs["monitor"] = {"RV100": {"binding": {}, "status": {"buttons": ["light"]}}}
        edit = f.async_step_event_ring
        def status():
            return f.config_entry.options["monitor"]["RV100"]["status"]
        def request(camera, light, pause):
            return self._event_request(
                button_camera=["RV100"] if camera else [], button_light=["RV100"] if light else [],
                button_pause=["RV100"] if pause else [], snapshots=["RV100"],
            )
        for choice, expected in (
            ((True, True, True), {"actions": True}),
            ((False, False, False), {"actions": False}),
            ((True, False, True), {"buttons": ["camera", "pause"]}),
            ((False, True, False), {}),
        ):
            await edit(request(*choice))
            self.assertEqual(status()["event_attachments"]["ring"], {"snapshots": True, **expected})
        await edit({**request(False, True, False), "snapshots": []})
        self.assertEqual(status(), {"buttons": ["light"]})
        await edit(self._event_request(actions=["RV100"], snapshots=[]))
        self.assertEqual(status(), {"buttons": ["light"]})

    async def test_attachments_require_matching_camera_and_clear_stale_binding(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"]["VRC400"] = {"entry":"new"}
        self.prefs["monitor"] = {
            "VRC400":{"binding":{"entry":"old"}, "status":{"actions":True,"power":True}}
        }
        pick = await f.async_step_attachments()
        self.assertEqual(pick["step_id"], "attachments")
        camera = await f.async_step_attachments({"navigation":"next","slot":"VRC400"})
        self.assertEqual(camera["step_id"], "monitor_attachments")
        self.assertEqual(camera["description_placeholders"]["camera"], "VRC400")
        back = await f.async_step_monitor_attachments({"navigation":"back"})
        self.assertEqual(back["step_id"], "attachments")
        self.assertEqual((await f.async_step_attachments({"navigation":"back"}))["step_id"],"notifications")
        self.assertEqual(self.reloads, [])
        await f.async_step_attachments({"navigation":"next","slot":"VRC400"})
        await f.async_step_monitor_attachments({"navigation":"save","snapshots":True})
        self.assertEqual(f.config_entry.options["monitor"], {
            "VRC400":{"binding":{"entry":"new"},"status":{"actions":False,"snapshots":True}}
        })

    async def test_navigation_dropdown_is_last_and_back_does_not_save_or_send(self):
        self.install_entries()
        self.register_devices()
        f = self.flow
        for name in ("phones", "events", "appearance", "voice", "phone", "android", "ios", "quiet",
                     "test_voice", "test_notification"):
            with self.subTest(step=name):
                method = getattr(f, "async_step_" + name)
                form = await method()
                schema = form["data_schema"]
                self.assertEqual(list(schema)[-1], "navigation")
                self.assertEqual(schema["navigation"]["mode"], "dropdown")
                self.assertEqual(schema["navigation"]["options"][-2:], ["back", "home"])
                response = await method(dict(navigation="back", phone="second", confirm=True))
                target = "readiness" if name.startswith("test_") else "notifications"
                self.assertEqual(response["step_id"], target)
        self.assertEqual(self.reloads, [])
        self.module.recipients.send_test.assert_not_awaited()
        self.module.recipients.test_event.assert_not_awaited()

    async def test_all_options_menus_have_real_handlers(self):
        for filename in ("strings.json", "translations/ru.json", "translations/en.json"):
            steps = json.loads((ROOT / filename).read_text(encoding="utf-8"))["options"]["step"]
            for name, step in steps.items():
                self.assertTrue(hasattr(self.flow, "async_step_" + name), (filename, name))
                # The HA menu header does not receive description placeholders.
                if "menu_options" in step:
                    self.assertNotIn("{", step["title"], (filename, name))
                for destination in step.get("menu_options", {}):
                    self.assertIn(destination, steps, (filename, name, destination))
                if "data" in step:
                    self.assertIn("navigation", step["data"], (filename, name))

    async def test_camera_menu_save_back_switch_and_home(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"]["VRC400_12"] = {"entry": "last"}
        choose = await f.async_step_monitor()
        self.assertIn("VRC400 №12", str(choose["data_schema"]["slot"]))
        await f.async_step_monitor({"navigation": "next", "slot": "VRC400_12"})
        timer = await f.async_step_monitor_timers()
        self.assertEqual(set(map(str, timer["data_schema"])), {"nightlight", "lullaby", "navigation"})
        nav = timer["data_schema"]["navigation"]
        self.assertEqual(nav["options"], ["save", "back", "home"])
        for key in timer["data_schema"]:
            if key != "navigation":
                self.assertEqual(key.visible["value"], ["back", "home"])
        back = await f.async_step_monitor_timers({"navigation":"back", "lullaby":-1})
        self.assertEqual(back["step_id"], "monitor_setup")
        self.assertEqual(self.reloads, [])
        data = {"navigation":"save", "lullaby":15, "nightlight":30}
        saved = await f.async_step_monitor_timers(data)
        self.assertEqual(saved["step_id"], "monitor_setup")
        self.assertEqual(saved["description_placeholders"]["camera"], "VRC400 №12")
        self.assertEqual(self.reloads, ["demo"])
        await f.async_step_monitor_timers(data)
        self.assertEqual(self.reloads, ["demo"])
        options = f.config_entry.options
        self.assertEqual(options["monitor"]["VRC400_12"]["timers"], {"nightlight":30, "lullaby":15})
        self.assertEqual(options["phones"], self.phones)
        self.assertNotIn("navigation", options)
        await f.async_step_monitor({"navigation":"next", "slot":"RV100"})
        self.assertNotIn("power", (await f.async_step_monitor_status())["data_schema"])
        result = await f.async_step_monitor_climate({"navigation":"home"})
        self.assertEqual(result["step_id"], "init")
        self.assertEqual(self.reloads, ["demo"])
        self.module.recipients.send_test.assert_not_awaited()

    async def test_test_action_never_runs_on_navigation_or_refresh(self):
        self.install_entries()
        f = self.flow
        for method in (f.async_step_test_voice, f.async_step_test_notification):
            await method()
            ret = await method({"navigation":"home", "confirm":True, "phone":"second"})
            self.assertEqual(ret["step_id"], "init")
            self.module.recipients.send_test.assert_not_awaited()
        await f.async_step_test_voice()
        data = {"navigation":"send", "phone":"second", "confirm":True}
        result = await f.async_step_test_voice(data)
        self.assertEqual(result["step_id"], "test_accepted")
        self.assertEqual((await f.async_step_test_accepted())["step_id"], "init")
        self.assertEqual((await f.async_step_test_voice(data))["reason"], "changed")
        self.module.recipients.send_test.assert_awaited_once()
        self.assertEqual(self.reloads, [])

    async def test_nested_channels_and_climate_keep_prior_changes(self):
        self.install_entries()
        f = self.flow
        form = await f.async_step_android()
        section = form["data_schema"]["event_ring"]
        self.assertTrue(section.options["collapsed"])
        invalid = await f.async_step_android({
            "navigation":"save", "event_ring":{"ring":" invalid"}
        })
        self.assertFalse(invalid["data_schema"]["event_ring"].options["collapsed"])
        self.assertEqual(self.reloads, [])
        result = await f.async_step_android({
            "navigation":"save", "event_ring":{"ring":"Call", "ring_level":"high"}
        })
        self.assertEqual(result["step_id"], "notifications")
        self.assertEqual(f.config_entry.options["android_channels"], {"ring":"Call"})
        await f.async_step_monitor({"navigation":"next", "slot":"RV100"})
        climate = await f.async_step_monitor_climate()
        self.assertTrue(climate["data_schema"]["air_humidity"].options["collapsed"])
        data = {
            "air_temperature":{"temperature":True, "temperature_min":15, "temperature_max":24},
            "air_humidity":{"humidity":True, "humidity_min":40, "humidity_max":62},
            "minutes":10, "navigation":"save",
        }
        result = await f.async_step_monitor_climate(data)
        self.assertEqual(result["step_id"], "monitor_setup")
        prefs = f.config_entry.options
        self.assertEqual(prefs["android_channels"], {"ring":"Call"})
        self.assertEqual(prefs["monitor"]["RV100"]["climate"]["temperature_min"], 15)
        self.assertEqual(self.reloads, ["demo", "demo"])
        stale = {**prefs, "revision":"another-user"}
        f.config_entry.options = stale
        self.assertEqual((await f.async_step_monitor_climate(data))["reason"], "changed")
        self.assertIs(f.config_entry.options, stale)

    async def test_many_cameras_have_names_and_keep_volume_settings(self):
        self.install_entries()
        f = self.flow
        f.config_entry.data["cameras"].update({"RV100_3":{}, "RV100_11":{}, "VRC400_3":{}})
        self.prefs["talk_volumes"].update({"RV100_3": 3, "RV100_11": 4, "VRC400_3": 5})
        form = await f.async_step_appearance()
        self.assertIn("RV100 №11", form["data_schema"]["names"]["fields"]["rv100_11"]["label"])
        names = dict(rv100_3="Moon", rv100_11="Sun")
        await f.async_step_appearance(dict(navigation="save", names=names))
        self.assertEqual(f.config_entry.options["camera_names"]["RV100_11"], "Sun")
        self.assertEqual(f.config_entry.options["talk_volumes"]["VRC400_3"], 5)
        self.assertIn("VRC400_3:battery", f._test_events())
        self.assertNotIn("RV100_11:battery", f._test_events())


if __name__ == "__main__":
    unittest.main()
