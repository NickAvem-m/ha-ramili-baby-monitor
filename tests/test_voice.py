"""Offline checks for Android Companion voice and explicit one-phone tests."""

import asyncio
from datetime import datetime, timezone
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

    async def test_low_and_critical_battery_have_independent_android_routes(self):
        self.prefs.update(
            kinds=["battery"], voice_kinds=["battery"], android_channels={"battery": "Old"},
            phone_rules={"phone_2": {"entry": "entry_2", "muted": ["battery"]}},
        )
        await self.push(kind="critical", model="VRC400", message="10%")
        visible, speech = [call.kwargs for call in self.companion.await_args_list]
        self.assertEqual(visible["target"], ["route_1"])
        self.assertEqual(visible["data"]["channel"], "Old")
        self.assertEqual(speech["data"]["media_stream"], "alarm_stream")
        self.assertNotIn("split_battery", self.prefs)
        self.prefs.update(
            split_battery=True, kinds=["battery", "critical"], voice_kinds=["critical"],
            voice_streams={"critical": "music_stream"},
            android_channels={"battery": "Battery", "critical": "Urgent"},
            android_importance={"battery": "low", "critical": "high"},
            phone_rules={"phone_1": {"entry": "entry_1", "muted": ["critical"]},
                         "phone_2": {"entry": "entry_2", "muted": ["battery"]}},
        )
        self.companion.reset_mock()
        await self.push(kind="battery", model="VRC400", message="25%")
        await self.push(kind="critical", model="VRC400", message="10%")
        low, high, speech = [call.kwargs for call in self.companion.await_args_list]
        for message, target, channel, importance in (
            (low, "route_1", "Battery", "low"), (high, "route_2", "Urgent", "high")
        ):
            self.assertEqual(message["target"], [target])
            data = message["data"]
            self.assertEqual(data["channel"], channel)
            self.assertEqual(data["importance"], importance)
            self.assertEqual(data["ttl"], 300)
            self.assertEqual(data["icon_url"], "/ramili_talk/icons/battery.png")
        self.assertNotEqual(low["data"]["tag"], high["data"]["tag"])
        self.assertEqual(speech["target"], ["route_2"])
        self.assertNotIn("media_stream", speech["data"])  # Companion defaults to media.

    async def test_monitor_off_and_per_phone_voice_are_respected(self):
        self.prefs.update(
            disabled_monitors=["connectivity"], voice_kinds=["climate"],
            voice_streams={"climate": "music_stream"},
            phone_rules={"phone_1": {"entry": "entry_1", "voice_language": "en"},
                         "phone_2": {"entry": "entry_2", "silent": ["climate"]}},
        )
        for kind in ("connectivity", "climate"):
            await recipients.push_monitor(
                self.hass, self.directory, self.prefs, lambda: recipients.ALL, kind, "Title", "Body",
                model="RV100", phrases=("Температура", "Temperature"),
            )
        self.assertEqual(self.companion.await_count, 3)
        spoken, = (c.kwargs for c in self.companion.await_args_list if c.kwargs["message"] == "TTS")
        self.assertEqual(spoken["target"], ["route_1"])
        self.assertNotIn("media_stream", spoken["data"])  # Companion defaults to media.
        self.assertEqual(spoken["data"]["tts_text"], "RV100. Temperature")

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

    async def test_voice_language_is_per_phone_for_all_events_and_preserves_delivery(self):
        self.prefs.update(
            kinds=list(recipients.EVENTS), voice_kinds=list(recipients.EVENTS),
            camera_names={"VRC400": "Room 1"},
            phone_rules={
                "phone_1": {"entry": "entry_1", "voice_language": "en"},
                "phone_2": {"entry": "entry_2", "voice_language": "ru"},
            },
        )
        expected = {
            "ring": ("Call.", "Вызов."),
            "motion": ("Motion detected", "Обнаружено движение"),
            "cry": ("Crying detected", "Обнаружен плач"),
            "sound": ("Sound detected", "Обнаружен звук"),
            "battery": ("Battery critical. 10% remaining.", "Критический заряд. Осталось 10 %."),
        }
        for language in ("ru", "en", "de"):
            self.hass.config.language = language
            for kind, (english, russian) in expected.items():
                with self.subTest(kind=kind, language=language):
                    self.companion.reset_mock()
                    await self.push(kind=kind, model="VRC400", message="10%")
                    self.assertEqual(self.companion.await_count, 4)
                    visible, spoken = {}, {}
                    for call in self.companion.await_args_list:
                        payload = call.kwargs
                        target, = payload["target"]
                        if payload["message"] == "TTS":
                            spoken[target] = payload["data"]["tts_text"]
                        else:
                            visible[target] = payload
                    self.assertEqual(visible["route_1"], visible["route_2"] | {"target": ["route_1"]})
                    self.assertIn(english, spoken["route_1"])
                    self.assertIn(russian, spoken["route_2"])
                    self.assertTrue(all("Room 1" in text for text in spoken.values()))
                    if language != "ru":
                        self.assertNotRegex(visible["route_1"]["message"], "[А-Яа-яЁё]")
                    else:
                        self.assertRegex(visible["route_1"]["message"], "[А-Яа-яЁё]")

    async def test_android_channel_defaults_follow_registration_and_custom_names_are_literal(self):
        self.hass.config.language = "fr"
        for changes, expected in (
            ({}, "Видеоняни"),
            ({"recipient_language": "en"}, "Baby monitors"),
            ({"android_channels": {"cry": "Custom channel"}}, "Custom channel"),
        ):
            self.prefs.update(changes)
            self.companion.reset_mock()
            await self.push("Только Телефон 1", "cry")
            self.companion.assert_awaited_once()
            alert = self.companion.await_args.kwargs
            self.assertEqual(alert["data"]["channel"], expected)
            self.assertEqual(alert["message"], "Crying detected")

    async def test_speech_test_honours_registration_and_defaults_to_server_language(self):
        self.hass.config.language = "de"
        for rule, phrase in (
            ({}, "Voice test"),
            ({"entry": "entry_1", "voice_language": "ru"}, "Проверка голоса"),
            ({"entry": "replaced", "voice_language": "ru"}, "Voice test"),
            ({"entry": "entry_1", "voice_language": "other"}, "Voice test"),
        ):
            self.prefs["phone_rules"] = {"phone_1": rule}
            self.companion.reset_mock()
            self.assertTrue(await recipients.send_test(
                self.hass, self.directory, self.one, "voice", "music_stream", prefs=self.prefs
            ))
            self.companion.assert_awaited_once()
            payload = self.companion.await_args.kwargs
            self.assertEqual(payload["target"], ["route_1"])
            self.assertIn(phrase, payload["data"]["tts_text"])
            self.assertEqual(set(payload["data"]), {"tts_text", "priority", "ttl"})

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
        self.normal.assert_not_awaited()
        ios = [call.kwargs for call in self.companion.await_args_list
               if call.kwargs["target"] == ["route_2"]]
        self.assertEqual(len(ios), 1)
        self.assertEqual(ios[0]["message"], "Нажата кнопка вызова")
        self.assertEqual(set(ios[0]["data"]), {"tag", "url"})
        self.assertEqual(ios[0]["data"]["url"], "/lovelace/0?ramili-view=RV100")
        self.assertEqual(self.companion.await_count, 3)
        self.assertFalse(await self.try_phone(self.two))
        self.assertTrue(await self.try_phone(self.two, "notification"))

    async def test_custom_android_channel_is_independent_of_alarm_speech(self):
        self.prefs.update(android_channels={"ring": "My doorbell"}, android_importance={"ring": "low"})
        await self.push("Только Телефон 1")
        speech, popup = [call.kwargs["data"] for call in self.companion.await_args_list]
        self.assertEqual(speech["media_stream"], "alarm_stream")
        self.assertNotIn("channel", speech)
        self.assertEqual(popup["channel"], "My doorbell")
        self.assertEqual(popup["importance"], "low")
        self.assertNotIn("media_stream", popup)

    async def test_apple_critical_requires_confirmed_kind_and_no_voice(self):
        self.entries["entry_2"].data["os_name"] = "iPadOS"
        self.prefs.update(ios_levels={"ring": "critical"}, ios_sounds={"ring": "Nursery.caf"},
                          dashboard_path="/dashboard-kids/room")
        for allowed in ([], ["cry"], ["ring"]):
            self.prefs["ios_critical"] = allowed
            self.companion.reset_mock()
            await self.push("Только Телефон 2", model="RV100_2")
            self.companion.assert_awaited_once()
            data = self.companion.await_args.kwargs["data"]
            self.assertEqual(data["url"], "/dashboard-kids/room?ramili-view=RV100_2")
            self.assertNotIn("channel", data)
            self.assertNotIn("tts_text", data)
            if "ring" in allowed:
                self.assertEqual(data["push"], {
                    "sound": {"name": "Nursery.caf", "critical": 1}, "interruption-level": "critical"
                })
            else:
                self.assertEqual(data["push"], {"sound": "Nursery.caf"})
        self.sleep.assert_not_awaited()

    async def test_event_test_uses_single_saved_route_without_real_event_or_speech(self):
        self.entries["entry_2"].data["os_name"] = "iOS"
        self.prefs.update(ios_levels={"motion": "time-sensitive"}, ios_sounds={"motion": "default"})
        self.assertTrue(await recipients.test_event(
            self.hass, self.directory, self.prefs, self.two, "motion", "VRC400_2"))
        self.companion.assert_awaited_once()
        data = self.companion.await_args.kwargs
        self.assertEqual(data["target"], ["route_2"])
        self.assertIn("Тест", data["title"])
        self.assertEqual(data["data"]["push"], {"sound": "default", "interruption-level": "time-sensitive"})
        self.assertEqual(data["data"]["url"], "/lovelace/0?ramili-view=VRC400_2")
        self.assertTrue(data["data"]["tag"].startswith("ramili_test_"))
        self.actions.clear()
        self.assertFalse(await recipients.test_event(
            self.hass, self.directory, self.prefs, self.two, "motion", "VRC400_2"))
        self.companion.assert_awaited_once()
        self.normal.assert_not_awaited()

    async def test_phone_specific_disable_voice_and_replaced_registration(self):
        self.prefs["phone_rules"] = {
            "phone_1": {"entry": "entry_1", "muted": ["ring"]},
            "phone_2": {"entry": "entry_2", "silent": ["ring"]},
        }
        await self.push()
        self.companion.assert_awaited_once()
        result = self.companion.await_args.kwargs
        self.assertEqual(result["target"], ["route_2"])
        self.assertNotEqual(result["message"], "TTS")
        self.prefs["phone_rules"]["phone_1"]["entry"] = "stale"
        self.companion.reset_mock()
        await self.push("Только Телефон 1")
        self.assertEqual(self.companion.await_count, 2)

    async def test_paused_phone_protects_call_cry_and_battery_then_resumes(self):
        self.prefs["kinds"] = list(recipients.EVENTS)
        self.prefs["voice_kinds"] = []
        now = datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc)
        self.prefs["phone_rules"] = {"phone_1": {"entry": "entry_1", "pause_until": now.timestamp() + 1}}
        with patch.object(recipients, "local_now", return_value=now):
            for kind in recipients.EVENTS:
                self.companion.reset_mock()
                await self.push(kind=kind, model="VRC400")
                targets = [call.kwargs["target"] for call in self.companion.await_args_list]
                self.assertIn(["route_2"], targets)
                self.assertEqual(["route_1"] in targets, kind not in ("motion", "sound"))
        with patch.object(recipients, "local_now", return_value=now.replace(second=1)):
            self.companion.reset_mock()
            await self.push(kind="motion")
            self.assertEqual(self.companion.await_count, 2)

    async def test_overnight_and_daytime_schedule_boundaries(self):
        schedule = {"start": "22:00:00", "end": "07:00:00"}
        for start, end in (("22", "07"), ("07", "22")):
            schedule.update(start=start + ":00:00", end=end + ":00:00")
            for hour in (0, 6, 7, 8, 21, 22, 23):
                now = datetime(2026, 1, 1, hour)
                expected = 7 <= hour < 22
                self.assertEqual(recipients.in_schedule(schedule, now),
                                 expected if start == "07" else not expected)
        self.prefs.update(kinds=["motion", "cry"], voice_kinds=["motion"], quiet_hours=schedule)
        with patch.object(recipients, "local_now", return_value=datetime(2026, 1, 1, 10)):
            await self.push(kind="motion")
            self.companion.assert_not_awaited()
            await self.push(kind="cry")
            self.assertEqual(self.companion.await_count, 2)

    async def test_intervals_are_separate_for_each_phone_kind_and_camera(self):
        self.prefs.update(kinds=["motion", "sound"], repeat_seconds={"motion": 30, "sound": 20})
        sent = {}
        with patch.object(recipients, "monotonic", return_value=0):
            await asyncio.gather(*(self.push("Только Телефон 1", "motion", sent=sent) for _ in range(2)))
        self.companion.assert_awaited_once()
        with patch.object(recipients, "monotonic", return_value=29):
            await self.push(kind="motion", sent=sent)
            self.assertEqual(self.companion.await_count, 2)
            self.assertEqual(self.companion.await_args.kwargs["target"], ["route_2"])
            await self.push(kind="motion", model="RV100_2", sent=sent)
            await self.push(kind="sound", sent=sent)
            self.assertEqual(self.companion.await_count, 6)
        with patch.object(recipients, "monotonic", return_value=30):
            await self.push(kind="motion", sent=sent)
            self.assertEqual(self.companion.await_count, 7)
            self.assertEqual(self.companion.await_args.kwargs["target"], ["route_1"])

    async def test_definite_failure_frees_interval_but_timeout_does_not_retry(self):
        self.prefs.update(kinds=["motion"], repeat_seconds={"motion": 60})
        sent = {}
        self.companion.side_effect = [RuntimeError(), TimeoutError()]
        with patch.object(recipients, "monotonic", return_value=0):
            with self.assertLogs(recipients._LOGGER, level="WARNING"):
                await self.push("Только Телефон 1", "motion", sent=sent)
                self.assertEqual(sent, {})
                await self.push("Только Телефон 1", "motion", sent=sent)
                self.assertEqual(len(sent), 1)
                await self.push("Только Телефон 1", "motion", sent=sent)
        self.assertEqual(self.companion.await_count, 2)

    async def test_slow_failure_cannot_remove_next_sound_interval(self):
        self.prefs.update(kinds=["sound"], repeat_seconds={"sound": 5})
        sent = {}
        started, release = asyncio.Event(), asyncio.Event()

        async def first_is_slow(**kwargs):
            if not started.is_set():
                started.set()
                await release.wait()
                raise RuntimeError()

        self.companion.side_effect = first_is_slow
        with patch.object(recipients, "monotonic", return_value=0) as clock:
            slow = asyncio.create_task(self.push("Только Телефон 1", "sound", sent=sent))
            await asyncio.wait_for(started.wait(), timeout=1)
            clock.return_value = 6
            await self.push("Только Телефон 1", "sound", sent=sent)
            with self.assertLogs(recipients._LOGGER, level="WARNING"):
                release.set()
                await slow
            await self.push("Только Телефон 1", "sound", sent=sent)
            self.assertEqual(self.companion.await_count, 2)
            self.assertEqual(sent[("phone_1", "RV100", "sound")], 6)

    async def test_monitor_uses_current_selection_and_camera_name_without_voice(self):
        self.prefs.update(camera_names={"RV100_2": "North"}, voice_kinds=["connectivity"])
        for selection in (recipients.OFF, "Только Телефон 1"):
            await recipients.push_monitor(
                self.hass, self.directory, self.prefs, lambda: selection, "connectivity",
                "Video", "Видео недоступно.", model="RV100_2")
        self.companion.assert_awaited_once()
        alert = self.companion.await_args.kwargs
        self.assertEqual(alert["target"], ["route_1"])
        self.assertEqual(alert["title"], "Видеоняни · North")
        self.assertEqual(alert["message"], "Видео недоступно.")
        self.assertNotIn("icon_url", alert["data"])

    async def test_connection_dispatch_distinguishes_failure_from_uncertain_delivery(self):
        self.prefs.update(voice_kinds=[])
        self.companion.side_effect = [RuntimeError(), TimeoutError()]
        with self.assertLogs(recipients._LOGGER, "WARNING"):
            reserved = await recipients.push_monitor(
                self.hass, self.directory, self.prefs, lambda: recipients.ALL, "connectivity",
                "Video", "Видео недоступно.", model="RV100")
        self.assertEqual(reserved, {"phone_2"})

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
