"""Offline matrix requests with simulated Companion registrations and clock."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import sys
from time import monotonic
from types import MappingProxyType, SimpleNamespace as Stub
from unittest.mock import Mock, patch

if __package__:
    from . import test_camera_slots as slots
else:
    import test_camera_slots as slots


READ = {"type": "ramili_talk/matrix"}
WRITE = {"type": "ramili_talk/matrix_set"}


class Matrix(slots.CameraRegistry):
    def setUp(self):
        super().setUp()
        self.module.ConfigEntryState = Stub(LOADED="loaded")
        self.conn.user.is_admin = True
        self.hass.is_stopping = False
        self.hass.config = Stub(language="ru")
        self.now = datetime(2026, 1, 25, 23, 30, tzinfo=timezone.utc)
        self.enterContext(patch.dict(sys.modules, {"homeassistant.util": Stub(
            dt=Stub(now=lambda: self.now), slugify=lambda value: value.lower(),
        )}))
        self.hass.services.has_service = lambda domain, action: domain == "notify"
        self.hass.states.get = lambda eid: Stub(state="unknown")
        self.hass.states.is_state = lambda eid, value: eid == "person.private1" and value == "home"
        phones = []
        notifier = Stub(async_send_message=Mock(), registered_targets={})
        app = {"notify": notifier, "config_entries": {}}
        self.hass.data = {"mobile_app": app}
        for i, os_name in enumerate(("Android", "Android", "iOS"), 1):
            uid = f"private{i}"
            hook = f"secret_{i}"
            app_entry = Stub(entry_id=f"app{i}", domain="mobile_app", disabled_by=None,
                             state=Stub(value="loaded"), data=dict(
                                 os_name=os_name, webhook_id=hook, device_id=uid, device_name=uid,
                             ))
            self.entries[app_entry.entry_id] = app["config_entries"][hook] = app_entry
            notifier.registered_targets["mobile_app_" + uid] = hook
            self.register(app_entry, "notify." + uid, uid)
            self.register(Stub(entry_id="owner", domain="person"), "person." + uid, uid)
            phones.append(dict(label=f"Phone {i}", phone="reg_notify." + uid,
                               owner="reg_person." + uid, entry=f"app{i}"))
        cameras = self.settings.make_config(self.hass, self.values)["cameras"]
        self.prefs = dict(
            phones=phones, revision="keep", kinds=["motion", "cry", "battery", "sound"],
            voice_kinds=["cry", "battery"], voice_stream="alarm_stream",
            talk_volumes={"RV100": 9}, camera_names={"RV100": "Demo"},
            monitor={"RV100": {"binding": cameras["RV100"], "status": {
                "actions": True, "onvif": True,
                "event_attachments": {"motion": {"snapshots": True}, "cry": {"actions": False}},
            }}},
        )
        self.entry = Stub(entry_id="main", state="loaded", domain="ramili_talk", disabled_by=None,
                          data=MappingProxyType({"cameras": cameras}), options=MappingProxyType(self.prefs))
        self.entries["main"] = self.entry
        self.manager = self.module.RamiliCoordinator(self.hass, self.entry.data, entry=self.entry)
        self.hass.data["ramili_talk"] = self.manager
        self.selector = self.manager.notification_mode = Stub(
            _prefs=self.entry.options, entity_id="select.mode", last_sent={},
            current_option="Все", options=["Выключено", "Только дома", "Все"],
            _active=lambda: self.selector.current_option,
        )

        def update(entry, *, options):
            self.assertIs(entry, self.entry)
            entry.options = MappingProxyType(options)
            return True

        self.update = self.hass.config_entries.async_update_entry = Mock(side_effect=update)

    async def read(self):
        return await self.manager.handle(self.conn, READ)

    async def change(self, matrix, value, index=0, kind="motion"):
        msg = WRITE | dict(index=index, revision=matrix["revision"], kind=kind, value=value)
        return await self.manager.handle(self.conn, msg)

    async def test_projection_is_safe_with_legacy_battery_and_multiple_cameras(self):
        self.prefs["event_camera_exclusions"] = {"cry": {"RV100": self.manager.cameras["RV100"]}}
        before = deepcopy(self.prefs)
        matrix = await self.read()
        self.assertEqual(matrix["entity"], "select.mode")
        self.assertEqual(matrix["mode"], "Все")
        self.assertEqual([p["platform"] for p in matrix["phones"]], ["android", "android", "ios"])
        self.assertEqual(matrix["phones"][0]["modes"]["critical"], 2)
        self.assertEqual(matrix["phones"][2]["modes"]["critical"], 1)
        self.assertEqual(matrix["phones"][0]["blocked"]["climate"], "no_checks")
        self.assertIsNone(matrix["phones"][0]["blocked"]["connectivity"])
        cameras = matrix["phones"][0]["camera_blocks"]
        self.assertNotIn("connectivity", cameras["RV100"])
        self.assertEqual(cameras["VRC400"]["connectivity"], "no_checks")
        camera = matrix["cameras"][0]
        self.assertEqual(camera["label"], "Demo")
        self.assertTrue(camera["blocked"]["cry"])
        self.assertEqual(camera["snapshots"], ["motion"])
        self.assertNotIn("cry", camera["actions"])
        self.assertIn("motion", camera["actions"])
        for token in ("private", "secret", "app1", "local1", "reg_notify", "owner", "person."):
            self.assertNotIn(token, json.dumps(matrix))
        self.assertEqual(matrix, await self.read())
        self.assertEqual(self.prefs, before)
        self.update.assert_not_called()

    async def test_buttons_project_legacy_switches_and_per_event_subsets_by_binding(self):
        status = self.prefs["monitor"]["RV100"]["status"]
        status["event_attachments"]["motion"].update(buttons=["pause", "camera", "unknown", "pause"])
        self.prefs["monitor"]["VRC400"] = {"binding": {"entry": "old"}, "status": status}
        cameras = {c["model"]: c for c in (await self.read())["cameras"]}
        first, second = cameras["RV100"], cameras["VRC400"]
        self.assertEqual(first["buttons"], {
            "ring": ["camera", "light", "pause"], "motion": ["camera", "pause"],
            "cry": [], "sound": ["camera", "light", "pause"],
        })
        self.assertEqual(first["actions"], ["ring", "motion", "sound"])
        self.assertEqual(first["snapshots"], ["motion"])
        self.assertEqual(second["buttons"], {kind: [] for kind in first["buttons"]})
        self.assertEqual(second["actions"], [])
        self.assertEqual(second["snapshots"], [])
        self.update.assert_not_called()

    async def test_atomic_voice_and_muting_preserve_other_phones_and_mode(self):
        self.prefs["phone_rules"] = {"reg_notify.private2": {
            "entry": "app2", "voice_language": "en", "silent": ["sound"], "muted": ["cry"],
        }}
        before = deepcopy(self.prefs)
        matrix = await self.read()
        changed = await self.change(matrix, 2)
        self.assertEqual([p["modes"]["motion"] for p in changed["phones"]], [2, 1, 1])
        self.assertEqual(self.prefs, before)
        self.assertIs(self.entry.options, self.selector._prefs)
        self.assertEqual(self.entry.options["revision"], "keep")
        self.assertEqual(self.entry.options["talk_volumes"], before["talk_volumes"])
        self.assertEqual(self.entry.options["phone_rules"]["reg_notify.private2"],
                         before["phone_rules"]["reg_notify.private2"] | {"silent": ["sound", "motion"]})
        self.assertEqual(changed, await self.change(changed, 2))
        self.update.assert_called_once()
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await self.change(matrix, 1)
        muted = await self.change(changed, 0)
        self.assertEqual([p["modes"]["motion"] for p in muted["phones"]], [0, 1, 1])
        self.assertIn("motion", self.entry.options["limited_audiences"])
        normal = await self.change(muted, 1)
        self.assertNotIn("motion", self.entry.options["limited_audiences"])
        self.assertEqual([p["modes"]["motion"] for p in normal["phones"]], [1, 1, 1])
        self.assertEqual(self.selector.current_option, "Все")
        self.hass.data["mobile_app"]["notify"].async_send_message.assert_not_called()

    async def test_recipient_change_is_confirmed_and_rejects_stale_or_reordered_options(self):
        self.selector.options.extend("Только " + p["label"] for p in self.prefs["phones"])
        self.selector.select_option = Mock(side_effect=lambda value: setattr(self.selector, "current_option", value))
        before = await self.read()
        off = await self.change(before, 0, kind="recipients")
        self.assertEqual(off["mode"], "Выключено")
        self.assertEqual(off["phones"][0]["modes"]["cry"], 2)
        self.assertEqual(off["phones"][0]["blocked"]["cry"], "mode")
        self.assertEqual(off, await self.change(off, 0, kind="recipients"))
        self.selector.select_option.assert_called_once_with("Выключено")
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await self.change(before, 1, kind="recipients")
        only = await self.change(off, 5, kind="recipients")
        self.assertEqual(only["mode"], "Только Phone 3")
        self.assertEqual([p["eligible"] for p in only["phones"]], [False, False, True])
        for value in (-1, 6, True):
            with self.assertRaisesRegex(RuntimeError, "invalid_value"):
                await self.change(only, value, kind="recipients")
        self.selector.options[3:5] = self.selector.options[4:2:-1]
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await self.change(only, 3, kind="recipients")
        self.selector.select_option = Mock()
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await self.change(await self.read(), 1, kind="recipients")
        self.update.assert_not_called()
        self.hass.data["mobile_app"]["notify"].async_send_message.assert_not_called()

    async def test_critical_muting_does_not_change_low_battery(self):
        result = await self.change(await self.read(), 0, kind="critical")
        self.assertEqual([p["modes"]["battery"] for p in result["phones"]], [2, 2, 1])
        self.assertEqual([p["modes"]["critical"] for p in result["phones"]], [0, 2, 1])
        self.assertTrue(self.entry.options["split_battery"])

    async def test_presence_quiet_hours_timer_and_per_camera_interval(self):
        self.selector.current_option = "Только дома"
        self.prefs.update(quiet_hours={"start": "22:00:00", "end": "07:00:00"},
                          ignore_quiet_hours=["sound"], repeat_seconds={"sound": 60})
        matrix = await self.read()
        self.assertTrue(matrix["night"]["active"])
        self.assertEqual(matrix["phones"][0]["blocked"]["motion"], "night")
        self.assertEqual(matrix["phones"][1]["blocked"]["motion"], "home")
        self.assertIsNone(matrix["phones"][0]["blocked"]["sound"])
        self.selector.last_sent[("reg_notify.private1", "RV100", "sound")] = monotonic()
        phone = (await self.read())["phones"][0]
        self.assertIsNone(phone["blocked"]["sound"])
        self.assertEqual(phone["camera_blocks"]["RV100"]["sound"], "interval")
        self.assertNotIn("sound", phone["camera_blocks"]["VRC400"])
        for model in self.manager.cameras:
            self.selector.last_sent[("reg_notify.private1", model, "sound")] = monotonic()
        self.assertEqual((await self.read())["phones"][0]["blocked"]["sound"], "interval")
        paused = await self.change(matrix, 60, kind="pause")
        row = paused["phones"][0]
        self.assertEqual(row["pause_until"], self.now.timestamp() + 3600)
        self.assertEqual(row["blocked"]["motion"], "pause")
        self.assertEqual(row["blocked"]["sound"], "pause")
        self.assertIsNone(row["blocked"]["cry"])
        self.assertEqual(paused, await self.change(paused, 15, kind="pause"))
        self.update.assert_called_once()
        self.now += timedelta(hours=2)
        self.assertEqual((await self.read())["phones"][0]["pause_until"], 0)
        paused = await self.change(paused, 30, kind="pause")
        self.assertEqual((await self.change(paused, 0, kind="pause"))["phones"][0]["pause_until"], 0)

    async def test_reject_invalid_or_stale_edits(self):
        matrix = await self.read()
        for index, kind, value, code in (
            (0, "pause", 1, "invalid_value"), (0, "motion", True, "invalid_value"),
            (0, "fake", 0, "invalid_value"), (-1, "cry", 0, "invalid_value"),
            (True, "cry", 0, "invalid_value"), (3, "cry", 0, "invalid_value"),
            (2, "motion", 2, "no_android"), (1, "ring", 1, "event_disabled"),
        ):
            with self.subTest(index=index, kind=kind, value=value), self.assertRaisesRegex(RuntimeError, code):
                await self.change(matrix, value, index, kind)
        for key in ("call", "pair", "ptz"):
            with patch.object(self.manager, key, object()), self.assertRaisesRegex(RuntimeError, "busy"):
                await self.change(matrix, 0)
        self.rows["notify.private1"].config_entry_id = "replacement"
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            await self.change(matrix, 2)
        self.prefs["phones"].reverse()
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await self.change(matrix, 1)
        self.denied.add(("select.mode", "control"))
        with self.assertRaisesRegex(RuntimeError, "forbidden"):
            await self.read()
        self.conn.user.is_admin = False
        with self.assertRaisesRegex(RuntimeError, "admin_required"):
            await self.change(matrix, 0)
        with self.assertRaisesRegex(RuntimeError, "admin_required"):
            await self.read()
        self.update.assert_not_called()
