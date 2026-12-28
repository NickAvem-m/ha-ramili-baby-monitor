"""Offline checks for Android Companion voice and explicit one-phone tests."""

import asyncio
import re
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

if __package__:
    from .test_recipients import Directory, recipients
else:
    from test_recipients import Directory, recipients


class Voice(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        util = SimpleNamespace(slugify=lambda s: re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_"))
        self.enterContext(patch.dict(sys.modules, {"homeassistant.util": util}))
        self.directory = Directory()
        self.normal, self.companion = AsyncMock(), AsyncMock()
        self.entries, self.registrations, self.actions = {}, {}, {}
        for i in (1, 2):
            data = {
                "device_id": f"device_{i}", "device_name": f"Device {i}",
                "os_name": "Android", "webhook_id": f"route_{i}",
            }
            self.directory.rows[f"phone_{i}"].unique_id = data["device_id"]
            self.entries[f"entry_{i}"] = self.registrations[data["webhook_id"]] = SimpleNamespace(
                domain="mobile_app", disabled_by=None, state=SimpleNamespace(value="loaded"),
                data=data,
            )
            self.actions[f"mobile_app_device_{i}"] = data["webhook_id"]
        self.app = {
            "notify": SimpleNamespace(
                async_send_message=self.companion, registered_targets=self.actions,
            ),
            "config_entries": self.registrations,
        }
        self.hass = SimpleNamespace(
            states=self.directory, data={"mobile_app": self.app},
            config_entries=SimpleNamespace(async_get_entry=self.entries.get),
            config=SimpleNamespace(language="ru"),
            services=SimpleNamespace(
                async_call=self.normal, has_service=lambda domain, action: action in self.actions
            ),
        )
        self.prefs = {
            "phones": self.directory.phones, "kinds": ["ring", "cry"],
            "voice_kinds": ["ring"], "voice_stream": "alarm_stream",
        }
        self.one, self.two = self.directory.phones
        self.sleep = self.enterContext(patch.object(recipients.asyncio, "sleep", new_callable=AsyncMock))

    async def push(self, mode=recipients.ALL, kind="ring",
                   message="Нажата кнопка вызова", **options):
        await recipients.push(
            self.hass, self.directory, self.prefs, lambda: mode, kind,
            "Вызов · RV100", message, **options,
        )

    async def try_phone(self, phone, kind="voice", stream="music_stream"):
        return await recipients.send_test(self.hass, self.directory, phone, kind, stream)

    async def test_only_selected_android_at_home_call_speaks_first(self):
        self.directory.get("person.example_2").state = "not_home"
        self.directory.phones.append(self.one)
        self.prefs["camera_names"] = {"RV100": "Детская"}
        self.prefs["dashboard_path"] = "/dashboard-house/cameras"
        await self.push(recipients.HOME, model="RV100", tag="ramili_rv100_ring_12345")
        self.normal.assert_not_awaited()
        spoken, visible = [call.kwargs for call in self.companion.await_args_list]
        self.assertEqual(spoken["message"], "TTS")
        self.assertEqual(spoken["target"], ["route_1"])
        self.assertEqual(spoken["data"]["media_stream"], "alarm_stream")
        self.assertEqual(spoken["data"]["tts_text"], "Вызов. Детская.")
        self.assertEqual(spoken["data"]["ttl"], 0)
        self.sleep.assert_awaited_once()
        self.assertTrue(0 < self.sleep.await_args.args[0] <= 3)
        self.assertEqual(visible["title"], "Вызов · Детская")
        self.assertEqual(visible["message"], "Нажата кнопка вызова")
        self.assertEqual(visible["target"], ["route_1"])
        self.assertEqual(visible["data"], {
            "priority": "high", "ttl": 0, "channel": "alarm_stream",
            "importance": "high", "vibrationPattern": "0, 900", "alert_once": True,
            "tag": "ramili_rv100_ring_12345", "color": "#00A279",
            "notification_icon": "mdi:phone-ring", "icon_url": "/ramili_talk/icons/ring.png",
            "clickAction": "/dashboard-house/cameras?ramili-view=RV100",
        })

    async def test_non_call_messages_first_in_both_languages(self):
        self.prefs["kinds"] = self.prefs["voice_kinds"] = list(recipients.EVENTS)
        self.prefs["camera_names"] = {"VRC400": "Bedroom"}
        for language in ("ru", "en"):
            self.hass.config.language = language
            for kind, icon, color, english in (
                ("motion", "motion-sensor", "#00988E", "Motion detected"),
                ("sound", "volume-high", "#127DCE", "Sound detected"),
                ("cry", "baby-face-outline", "#DD416C", "Crying detected"),
                ("battery", "battery-alert", "#E34038", "10%"),
            ):
                with self.subTest(kind=kind, language=language):
                    self.companion.reset_mock()
                    await self.push("Только Телефон 2", kind, "Осталось 10 %. Подключите камеру к питанию.",
                                    model="VRC400", tag="sample_tag")
                    visible, spoken = [call.kwargs for call in self.companion.await_args_list]
                    self.assertEqual(visible["target"], ["route_2"])
                    self.assertEqual(spoken["target"], ["route_2"])
                    self.assertIn("Bedroom", visible["title"])
                    self.assertEqual(visible["data"], {
                        "priority": "high", "ttl": 300 if kind == "battery" else 60,
                        "channel": "Baby monitors" if language == "en" else "Видеоняни",
                        "group": "ramili", "tag": "sample_tag", "color": color,
                        "notification_icon": "mdi:" + icon,
                        "icon_url": f"/ramili_talk/icons/{kind}.png",
                        "clickAction": "/lovelace/0?ramili-view=VRC400",
                    })
                    self.assertEqual(spoken["message"], "TTS")
                    self.assertIn("Bedroom", spoken["data"]["tts_text"])
                    self.assertIn(visible["message"], spoken["data"]["tts_text"])
                    if language == "en":
                        self.assertIn(english, visible["message"])
                    if kind == "battery":
                        term = "critical" if language == "en" else "Критический"
                        self.assertIn(term, visible["title"])
        self.sleep.assert_not_awaited()
        self.normal.assert_not_awaited()

    async def test_model_and_path_defaults_and_unique_call_tags(self):
        self.prefs.update(camera_names={"RV100": ""}, dashboard_path="//other.invalid/page",
                          voice_kinds=[])
        self.hass.config.language = "en"
        for _ in range(2):
            await self.push("Только Телефон 1")
        first, second = [call.kwargs for call in self.companion.await_args_list]
        self.assertEqual(first["title"], "Call · RV100")
        self.assertEqual(first["message"], "Call button pressed")
        self.assertEqual(first["data"]["clickAction"], "/lovelace/0?ramili-view=RV100")
        self.assertNotEqual(first["data"]["tag"], second["data"]["tag"])
        self.sleep.assert_not_awaited()

    async def test_opt_in_and_explicit_events_only(self):
        await self.push(recipients.OFF)
        self.prefs["voice_kinds"].append("motion")
        await self.push(kind="motion")
        self.normal.assert_not_awaited()
        self.companion.assert_not_awaited()
        await self.push(kind="cry")
        self.prefs.pop("voice_kinds")
        await self.push()
        self.assertEqual(self.companion.await_count, 4)
        self.assertTrue(all(c.kwargs["message"] != "TTS" for c in self.companion.await_args_list))
        self.normal.assert_not_awaited()

    async def test_only_android_with_current_registration(self):
        self.entries["entry_2"].data["os_name"] = "iOS"
        self.assertFalse(recipients.can_speak(self.hass, self.directory, self.two))
        await self.push()
        self.normal.assert_awaited_once_with(
            "notify", "send_message", {"title": "Вызов · RV100", "message": "Нажата кнопка вызова"},
            target={"entity_id": "notify.example_2"}, blocking=True,
        )
        self.assertEqual(self.companion.await_count, 2)
        for sent in self.companion.await_args_list:
            self.assertEqual(sent.kwargs["target"], ["route_1"])
        self.assertFalse(await self.try_phone(self.two))
        self.assertTrue(await self.try_phone(self.two, "notification"))

    async def test_selection_rechecked_between_normal_and_speech(self):
        async def leave_house(**kwargs):
            self.directory.get("person.example_1").state = "unknown"
            self.directory.rows["phone_2"].config_entry_id = "replaced"

        self.companion.side_effect = leave_house
        self.prefs["voice_kinds"] = ["cry"]
        await self.push(recipients.HOME, "cry")
        self.companion.assert_awaited_once()
        self.assertNotEqual(self.companion.await_args.kwargs["message"], "TTS")

    async def test_switch_off_during_call_pause_suppresses_push(self):
        mode = "Только Телефон 1"

        async def turn_off(_):
            nonlocal mode
            mode = recipients.OFF

        self.sleep.side_effect = turn_off
        await recipients.push(self.hass, self.directory, self.prefs, lambda: mode,
                              "ring", "Вызов", "Нажата кнопка вызова", model="RV100")
        self.companion.assert_awaited_once()
        self.assertEqual(self.companion.await_args.kwargs["message"], "TTS")
        self.normal.assert_not_awaited()

    async def test_no_fallback_with_stale_or_ambiguous_routes(self):
        self.assertTrue(recipients.can_speak(self.hass, self.directory, self.one))
        for name in ("Device 1", "device-1", "device_1"):
            with patch.dict(self.entries["entry_2"].data, device_name=name):
                self.assertFalse(await self.try_phone(self.one))
        with patch.dict(self.actions, mobile_app_device_1="route_2"):
            self.assertFalse(await self.try_phone(self.one))
        with patch.dict(self.registrations, route_1=self.entries["entry_2"]):
            self.assertFalse(await self.try_phone(self.one))
        with patch.dict(self.entries["entry_1"].data, webhook_id=""):
            self.assertFalse(await self.try_phone(self.one))
        with patch.object(self.directory.rows["phone_1"], "unique_id", "replaced"):
            self.assertFalse(await self.try_phone(self.one))
        with patch.object(self.entries["entry_1"].state, "value", "not_loaded"):
            self.assertFalse(await self.try_phone(self.one))
        with patch.dict(self.app, clear=True):
            self.assertFalse(await self.try_phone(self.one))
        self.directory.get("notify.example_1").state = "unavailable"
        self.assertFalse(await self.try_phone(self.one))
        self.assertFalse(await self.try_phone(self.one, "notification"))
        self.normal.assert_not_awaited()
        self.companion.assert_not_awaited()

    async def test_explicit_tests_never_fan_out_or_change_settings(self):
        self.directory.get("person.example_2").state = "not_home"
        self.prefs["voice_kinds"] = []
        self.assertTrue(await self.try_phone(self.two, "notification"))
        self.normal.assert_awaited_once()
        self.assertEqual(self.normal.await_args.kwargs["target"], {"entity_id": "notify.example_2"})
        self.companion.assert_not_awaited()
        self.assertTrue(await self.try_phone(self.one))
        self.normal.assert_awaited_once()
        self.companion.assert_awaited_once()
        self.assertEqual(self.companion.await_args.kwargs["target"], ["route_1"])
        self.assertNotIn("media_stream", self.companion.await_args.kwargs["data"])
        self.assertIn("Проверка", self.companion.await_args.kwargs["data"]["tts_text"])
        self.assertEqual(self.prefs["voice_kinds"], [])

    async def test_unknown_commands_and_volume_overrides_rejected(self):
        self.assertFalse(await self.try_phone(self.one, "other"))
        self.assertFalse(await self.try_phone(self.one, stream="alarm_stream_max"))
        self.prefs["voice_stream"] = "anything"
        await self.push()
        self.assertEqual(self.companion.await_count, 2)
        self.assertTrue(all(c.kwargs["message"] != "TTS" for c in self.companion.await_args_list))
        self.sleep.assert_not_awaited()

    async def test_ambiguous_targets_use_only_plain_entity_notifications(self):
        self.entries["entry_2"].data["device_name"] = "Device 1"
        await self.push()
        self.assertEqual(self.normal.await_count, 2)
        self.assertNotIn("route_", str(self.normal.await_args_list))
        self.companion.assert_not_awaited()
        self.sleep.assert_not_awaited()

    async def test_missing_mobile_app_methods_keep_plain_delivery_available(self):
        for changes in ({"notify": SimpleNamespace(registered_targets=self.actions)},
                        {"notify": None}, {"config_entries": None}):
            with self.subTest(changes=changes), patch.dict(self.app, changes):
                self.normal.reset_mock()
                await self.push("Только Телефон 1")
                self.normal.assert_awaited_once()
                self.assertEqual(self.normal.await_args.kwargs["target"], {"entity_id": "notify.example_1"})
        self.companion.assert_not_awaited()
        self.sleep.assert_not_awaited()

    async def test_speech_failure_sends_immediate_visible_call(self):
        self.companion.side_effect = [RuntimeError("sensitive route detail"), None]
        with self.assertLogs(recipients._LOGGER, level="WARNING") as logs:
            await self.push("Только Телефон 1")
        self.assertNotIn("sensitive", str(logs.output))
        self.assertEqual(self.companion.await_count, 2)
        self.assertEqual(self.companion.await_args.kwargs["message"], "Нажата кнопка вызова")
        self.normal.assert_not_awaited()
        self.sleep.assert_not_awaited()

    async def test_uncertain_push_not_retried_and_unload_cancels(self):
        self.prefs["voice_kinds"] = ["cry"]
        self.companion.side_effect = [TimeoutError("route"), None]
        with self.assertLogs(recipients._LOGGER, level="WARNING"):
            await self.push("Только Телефон 1", "cry")
        self.assertEqual(self.companion.await_count, 2)
        self.assertEqual(self.companion.await_args.kwargs["message"], "TTS")
        self.normal.assert_not_awaited()
        self.companion.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.try_phone(self.one)


if __name__ == "__main__":
    unittest.main()
