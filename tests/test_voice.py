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
        self.normal, self.speech = AsyncMock(), AsyncMock()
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
                async_send_message=self.speech, registered_targets=self.actions,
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

    async def push(self, mode=recipients.ALL, kind="ring"):
        await recipients.push(
            self.hass, self.directory, self.prefs, lambda: mode, kind,
            "Вызов · RV100", "Нажата кнопка вызова",
        )

    async def try_phone(self, phone, kind="voice", stream="music_stream"):
        return await recipients.send_test(self.hass, self.directory, phone, kind, stream)

    async def test_only_selected_android_at_home_and_no_duplicates(self):
        self.directory.get("person.example_2").state = "not_home"
        self.directory.phones.append(self.one)
        await self.push(recipients.HOME)
        self.normal.assert_awaited_once()
        self.assertEqual(self.normal.await_args.kwargs["target"], {"entity_id": "notify.example_1"})
        self.assertNotIn("route_", str(self.normal.await_args))
        self.speech.assert_awaited_once()
        sent = self.speech.await_args.kwargs
        self.assertEqual(sent["message"], "TTS")
        self.assertEqual(sent["target"], ["route_1"])
        self.assertEqual(sent["data"]["media_stream"], "alarm_stream")
        self.assertIn("RV100", sent["data"]["tts_text"])
        self.assertIn("Нажата кнопка вызова", sent["data"]["tts_text"])
        self.assertEqual(sent["data"]["ttl"], 0)

    async def test_opt_in_and_explicit_events_only(self):
        await self.push(recipients.OFF)
        self.prefs["voice_kinds"].append("motion")
        await self.push(kind="motion")
        self.normal.assert_not_awaited()
        await self.push(kind="cry")
        self.prefs.pop("voice_kinds")
        await self.push()
        self.assertEqual(self.normal.await_count, 4)
        self.speech.assert_not_awaited()

    async def test_only_android_with_current_registration(self):
        self.entries["entry_2"].data["os_name"] = "iOS"
        self.assertFalse(recipients.can_speak(self.hass, self.directory, self.two))
        await self.push()
        self.assertEqual(self.normal.await_count, 2)
        self.speech.assert_awaited_once()
        self.assertEqual(self.speech.await_args.kwargs["target"], ["route_1"])
        self.assertFalse(await self.try_phone(self.two))
        self.assertTrue(await self.try_phone(self.two, "notification"))

    async def test_selection_rechecked_between_normal_and_speech(self):
        async def leave_house(*args, **kwargs):
            self.directory.get("person.example_1").state = "unknown"
            self.directory.rows["phone_2"].config_entry_id = "replaced"

        self.normal.side_effect = leave_house
        await self.push(recipients.HOME)
        self.speech.assert_not_awaited()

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
        self.speech.assert_not_awaited()

    async def test_explicit_tests_never_fan_out_or_change_settings(self):
        self.directory.get("person.example_2").state = "not_home"
        self.prefs["voice_kinds"] = []
        self.assertTrue(await self.try_phone(self.two, "notification"))
        self.normal.assert_awaited_once()
        self.assertEqual(self.normal.await_args.kwargs["target"], {"entity_id": "notify.example_2"})
        self.speech.assert_not_awaited()
        self.assertTrue(await self.try_phone(self.one))
        self.normal.assert_awaited_once()
        self.speech.assert_awaited_once()
        self.assertEqual(self.speech.await_args.kwargs["target"], ["route_1"])
        self.assertNotIn("media_stream", self.speech.await_args.kwargs["data"])
        self.assertIn("Проверка", self.speech.await_args.kwargs["data"]["tts_text"])
        self.assertEqual(self.prefs["voice_kinds"], [])

    async def test_unknown_commands_and_volume_overrides_rejected(self):
        self.assertFalse(await self.try_phone(self.one, "other"))
        self.assertFalse(await self.try_phone(self.one, stream="alarm_stream_max"))
        self.prefs["voice_stream"] = "anything"
        await self.push()
        self.assertEqual(self.normal.await_count, 2)
        self.speech.assert_not_awaited()

    async def test_isolated_failures_and_unload(self):
        self.speech.side_effect = RuntimeError("sensitive route detail")
        with self.assertLogs(recipients._LOGGER, level="WARNING") as logs:
            await self.push()
            self.assertFalse(await self.try_phone(self.one))
        self.assertNotIn("sensitive", str(logs.output))
        self.assertEqual(self.normal.await_count, 2)
        self.speech.reset_mock(side_effect=True)
        self.normal.side_effect = RuntimeError("unavailable")
        with self.assertLogs(recipients._LOGGER, level="WARNING"):
            await self.push()
        self.assertEqual(self.speech.await_count, 2)
        self.speech.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.try_phone(self.one)


if __name__ == "__main__":
    unittest.main()
