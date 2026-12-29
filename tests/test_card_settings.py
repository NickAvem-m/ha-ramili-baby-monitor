"""Card commands against the same fake camera registry as the pairing tests."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import sys
from types import MappingProxyType, SimpleNamespace as Stub
from unittest.mock import Mock, patch

if __package__:
    from . import test_camera_slots as slots
else:
    import test_camera_slots as slots


VOLUME = {"type": "ramili_talk/talk_volume", "model": "RV100_13", "camera": "camera.cam5"}
LOG = {"type": "ramili_talk/event_log"}
EDITOR = {"type": "ramili_talk/settings"}


class CardSettings(slots.CameraRegistry):
    def setUp(self):
        super().setUp()
        hass = self.hass
        hass.is_stopping = False
        hass.config = Stub(language="ru")
        self.conn.user.is_admin = True
        self.module.ConfigEntryState = Stub(LOADED="loaded")
        dt = Stub(utc_from_timestamp=lambda t: datetime.fromtimestamp(t, timezone.utc),
                  as_local=lambda t: t.astimezone(timezone(timedelta(hours=3))))
        self.enterContext(patch.dict(sys.modules, {"homeassistant.util": Stub(dt=dt)}))
        self.prefs = {
            "camera_names": {"RV100_13": "Детская", "VRC400": "  Другая  ",
                             "RV100": "RV100", "RV100_2": "<invalid>"},
            "talk_volumes": {"VRC400": 3},
            "monitor": {"VRC400": {"timers": {"lullaby": 60}}},
            "phones": [{"phone": "private", "owner": "person"}],
            "revision": "recipients", "voice_kinds": ["cry"], "voice_stream": "alarm_stream",
        }
        self.entry = Stub(entry_id="main", disabled_by=None, state="loaded", domain="ramili_talk",
                          data={"cameras": self.extended().cameras},
                          options=MappingProxyType(deepcopy(self.prefs)))
        self.entries[self.entry.entry_id] = self.entry
        hass.data = {}

        def update(entry, *, options):
            self.assertIs(entry, self.entry)
            entry.options = MappingProxyType(options)
            return True

        self.update = hass.config_entries.async_update_entry = Mock(side_effect=update)
        self.reload()

    def reload(self):
        self.manager = self.module.RamiliCoordinator(
            self.hass, self.entry.data, self.entry.options.get("talk_volumes"), entry=self.entry,
        )
        self.hass.data["ramili_talk"] = self.manager
        self.manager.notification_mode = Stub(_prefs=self.entry.options, entity_id="select.mode")

    async def request(self, msg):
        return await self.manager.handle(self.conn, msg)

    async def test_level_updates_only_this_preference_and_survives_reload(self):
        state = await self.request(VOLUME)
        self.assertEqual(state["name"], "Детская")
        self.assertEqual(len(state["revision"]), 16)
        self.assertEqual(state["level"], 7)
        self.update.assert_not_called()
        for value in (0, 10, 4):
            request = VOLUME | dict(level=value, expected=state["level"], revision=state["revision"])
            state = await self.request(request)
            self.assertEqual(state["level"], value)
            self.assertNotEqual(state["revision"], request["revision"])
            self.assertEqual(self.manager._talk_minimum("RV100_13"), value)
            self.assertEqual(self.entry.options, self.prefs | {
                "talk_volumes": {"VRC400": 3, "RV100_13": value}
            })
            self.assertIs(self.manager.notification_mode._prefs, self.entry.options)
        self.reload()
        self.assertEqual((await self.request(VOLUME))["level"], 4)
        self.assertEqual(self.update.call_count, 3)

    async def test_no_recipients_or_existing_levels(self):
        self.entry.options = {}
        self.reload()
        self.manager.notification_mode = None
        state = await self.request(VOLUME)
        self.assertNotIn("name", state)
        change = VOLUME | dict(level=7, expected=7, revision=state["revision"])
        self.assertEqual(await self.request(change), state)
        self.update.assert_not_called()
        await self.request(change | {"level": 1})
        self.assertEqual(self.entry.options, {"talk_volumes": {"RV100_13": 1}})

    async def test_concurrent_cards_do_not_revert_other_settings(self):
        second = VOLUME | {"model": "VRC400", "camera": "camera.cam2"}
        first_state = await self.request(VOLUME)
        next_state = await self.request(second)
        # A timer or a pause may be saved by another client without a reload.
        self.entry.options = {**self.entry.options, "phone_rules": {"private": {"pause_until": 42}}}
        self.manager.notification_mode._prefs = self.entry.options
        change = VOLUME | dict(level=1, expected=7, revision=first_state["revision"])
        await self.request(change)
        await self.request(second | dict(level=2, expected=3, revision=next_state["revision"]))
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await self.request(change)
        self.assertEqual(self.entry.options["talk_volumes"], {"RV100_13": 1, "VRC400": 2})
        self.assertEqual(self.entry.options["phone_rules"]["private"]["pause_until"], 42)
        self.assertEqual(self.update.call_count, 2)

    async def test_admin_settings_summary_is_read_only_and_respects_mode(self):
        self.manager.notification_mode = None
        self.assertEqual(await self.request(EDITOR), {
            "entry_id": "main", "mode": None, "eligible": [],
        })
        self.entry.options = {**self.prefs, "phones": [
            {"phone": "p1", "entry": "m1", "owner": None, "label": "Phone 1"},
            {"phone": "p2", "entry": "m2", "owner": None, "label": "Phone 2"},
        ]}
        self.hass.registry.async_get = lambda ref: Stub(
            id=ref, config_entry_id="m1", platform="mobile_app", disabled_by=None,
            entity_id="notify.phone",
        )
        self.hass.states.get = lambda entity: Stub(state="unknown")
        self.manager.notification_mode = Stub(_active=lambda: "Все", current_option="All")
        self.assertEqual(await self.request(EDITOR), {
            "entry_id": "main", "mode": "All", "eligible": ["p1"],
        })
        self.manager.notification_mode._active = lambda: "Выключено"
        self.assertEqual((await self.request(EDITOR))["eligible"], [])
        self.update.assert_not_called()
        self.entry.disabled_by = "user"
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            await self.request(EDITOR)

    async def test_permissions_for_every_read_and_write(self):
        state = await self.request(VOLUME)
        change = VOLUME | dict(level=2, expected=7, revision=state["revision"])
        self.conn.user.is_admin = False
        for request in (VOLUME, change, LOG, EDITOR):
            with self.assertRaisesRegex(RuntimeError, "admin_required"):
                await self.request(request)
        self.conn.user.is_admin = True
        for entity in ("number.speaker5", "camera.cam5"):
            for permission in ("read", "control"):
                self.denied = {(entity, permission)}
                for request in (VOLUME, change):
                    with self.assertRaisesRegex(RuntimeError, "forbidden"):
                        await self.request(request)
        self.update.assert_not_called()

    async def test_invalid_stale_and_busy_writes_are_rejected(self):
        state = await self.request(VOLUME)
        change = VOLUME | dict(level=2, expected=7, revision=state["revision"])
        for field in ("level", "expected"):
            for invalid in (-1, 11, 3.5, True, False, "3", None):
                with self.assertRaisesRegex(RuntimeError, "invalid_level"):
                    await self.request(change | {field: invalid})
        for delta, reason in (({"expected": 8}, "changed"), ({"camera": "camera.cam6"}, "camera_changed"),
                              ({"revision": ""}, "changed")):
            with self.assertRaisesRegex(RuntimeError, reason):
                await self.request(change | delta)
        for key in ("call", "pair"):
            with patch.object(self.manager, key, object()):
                with self.assertRaisesRegex(RuntimeError, "busy"):
                    await self.request(change)
        self.manager.notification_mode._prefs = {}
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await self.request(change)
        self.reload()
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await self.request(change)
        self.update.assert_not_called()

    async def test_reassignment_and_renamed_camera(self):
        self.rows["camera.cam5"].entity_id = "camera.renamed"
        with self.assertRaisesRegex(RuntimeError, "camera_changed"):
            await self.request(VOLUME)
        self.entry.data = {"cameras": {"RV100": self.manager.cameras["RV100"]}}
        for req in (VOLUME, LOG):
            with self.assertRaisesRegex(RuntimeError, "unavailable"):
                await self.request(req)
        self.update.assert_not_called()

    async def test_names_are_public_only_on_permitted_rows(self):
        state = await self.request(VOLUME | {"model": "RV100", "camera": "camera.cam1"})
        self.assertNotIn("name", state)
        self.conn.user.is_admin = False
        for response in ("panel", "targets"):
            request = {"type": "ramili_talk/" + response}
            self.denied.clear()
            rows = await self.request(request)
            self.assertEqual(rows["RV100_13"]["name"], "Детская")
            self.assertEqual(rows["VRC400"]["name"], "Другая")
            for slot in ("RV100", "RV100_2"):
                self.assertNotIn("name", rows[slot])
            self.denied.update({("camera.cam5", "read"), ("camera.cam2", "control")})
            rows = await self.request(request)
            self.assertNotIn("Детская", str(rows))
            self.assertNotIn("Другая", str(rows))
            self.assertNotIn("name", self.manager.targets("RV100_13"))

    async def test_log_filters_hidden_replaced_and_unrecognised_events(self):
        from _ramili_camera_slot_test.mobile_actions import journal

        history = journal(self.hass, self.entry)
        history.extend([
            (5, "RV100_13", "local5", "cry"), (4, "VRC400", "local2", "battery"),
            (3, "RV100", "local1", "frozen"), (2, "RV100_13", "local1", "ring"),
            (1, "RV100", "local1", "unknown"), (0, "RV100_99", "local5", "motion"),
        ])
        self.denied.add(("camera.cam2", "read"))
        self.assertEqual(await self.request(LOG), {"events": [
            {"time": "01.01 03:00:05", "model": "RV100_13", "camera": "camera.cam5",
             "name": "Детская", "label": "Плач"},
            {"time": "01.01 03:00:03", "model": "RV100", "camera": "camera.cam1",
             "name": "RV100", "label": "Возможно, видео зависло"},
        ]})
        self.denied.add(("camera.cam5", "control"))
        self.rows["camera.cam1"].disabled_by = "user"
        self.assertEqual(await self.request(LOG), {"events": []})
        self.assertEqual(len(history), 6)

    async def test_journal_uses_viewer_language_without_changing_shared_history(self):
        from _ramili_camera_slot_test.mobile_actions import record

        record(self.hass, self.entry, "RV100_13", "motion")
        record(self.hass, self.entry, "RV100_13", "frozen")
        en = (await self.request(LOG | {"language": "en"}))["events"]
        ru = (await self.request(LOG | {"language": "ru"}))["events"]
        self.assertEqual([x["label"] for x in en], ["Frame may be frozen", "Motion"])
        self.assertEqual([x["label"] for x in ru], ["Возможно, видео зависло", "Движение"])
        self.assertEqual(en[0]["name"], "Детская")
        self.assertEqual(ru, (await self.request(LOG))["events"])
        self.update.assert_not_called()

    async def test_log_reuses_the_existing_fifty_event_ring(self):
        from _ramili_camera_slot_test.mobile_actions import record

        self.hass.config.language = "en"
        self.assertEqual(await self.request(LOG), {"events": []})
        for _ in range(60):
            record(self.hass, self.entry, "VRC400", "sound")
        record(self.hass, self.entry, "RV100_13", "video_ok")
        events = (await self.request(LOG))["events"]
        self.assertEqual(len(events), 50)
        self.assertEqual(events[0]["label"], "Frames updating")
        self.assertEqual(events[-1]["label"], "Sound")
        self.update.assert_not_called()
