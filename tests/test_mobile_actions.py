"""Regression tests for Companion enrichments. No HA, phones or images required."""

import asyncio
from datetime import datetime, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import AsyncMock, Mock, patch

if __package__:
    from .test_recipients import Directory, recipients
else:
    from test_recipients import Directory, recipients


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk"
SLOT = "RV100_13"
CAMERA = "camera.nursery"
PRIVACY = "switch.private"
LIGHT = "light.night"
PAIR = {"camera": "video", "volume": "speaker", "entry": "local"}
STAMP = 1760000000


def load(name):
    spec = spec_from_file_location("_actions_test." + name, ROOT / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Actions(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.registry = Directory()
        self.one, self.two = self.registry.phones
        self.entries = {"local": Stub(unique_id="unit", entry_id="local")}
        self.send = AsyncMock()
        self.services = AsyncMock()
        self.selection = recipients.ALL
        self.listener = Mock()
        self.denied = set()
        self.user = Stub(is_active=True, permissions=Stub(
            check_entity=lambda eid, policy: (eid, policy) not in self.denied))
        self.now = 100
        self.mode = Stub(_active=lambda: self.selection)
        self.manager = Stub(
            available=True, cameras={SLOT: dict(PAIR)}, notification_mode=self.mode,
            targets=Mock(return_value={"camera": CAMERA}), is_talking=Mock(return_value=False),
        )
        self.status = {"snapshots": True, "actions": True}
        self.entry = Stub(entry_id="setup", data={"cameras": self.manager.cameras}, options={
            "monitor": {SLOT: {"binding": dict(PAIR), "status": self.status}},
            "phones": self.registry.phones,
            "kinds": list(recipients.EVENTS),
            "camera_names": {SLOT: "Nursery"},
            "dashboard_path": "/dashboard-baby/monitor",
            "android_channels": {"cry": "Nursery"},
            "ios_sounds": {"cry": "default"},
            "phone_rules": {
                "phone_1": {"entry": "entry_1", "silent": ["ring"]},
                "phone_2": {"entry": "entry_2", "muted": ["battery"]},
            },
        })
        self.mode._prefs = self.entry.options
        hooks, action_names = {}, {}
        for i, platform in enumerate(("Android", "iOS"), 1):
            hook = f"route_{i}"
            self.entries[f"entry_{i}"] = hooks[hook] = Stub(
                domain="mobile_app", disabled_by=None, state=Stub(value="loaded"),
                data={"device_id": f"unit_{i}", "device_name": f"unit_{i}", "os_name": platform,
                      "webhook_id": hook, "user_id": f"user_{i}"},
            )
            self.registry.rows[f"phone_{i}"].unique_id = f"unit_{i}"
            action_names[f"mobile_app_unit_{i}"] = hook
        for key, eid in (("video", CAMERA), ("speaker", "number.volume"),
                         ("privacy", PRIVACY), ("nightlight", LIGHT)):
            self.registry.rows[key] = Stub(
                id=key, entity_id=eid, config_entry_id="local", device_id="unit", disabled_by=None,
            )
            self.registry.states[eid] = Stub(state="idle" if eid == CAMERA else "off", attributes={})
        self.registry.async_get_entity_id = lambda domain, platform, uid: {
            "unit-light_nightlight": LIGHT, "unit-switch_privatnyi_rezhim": PRIVACY,
        }.get(uid)
        self.update = Mock(side_effect=lambda entry, options: setattr(entry, "options", options))
        self.hass = Stub(
            states=self.registry, is_stopping=False, config=Stub(language="ru"),
            bus=Stub(async_listen=self.listen),
            data={"mobile_app": {
                "config_entries": hooks, "notify": Stub(
                    registered_targets=action_names, async_send_message=self.send,
                )}},
            config_entries=Stub(async_get_entry=self.entries.get, async_update_entry=self.update),
            services=Stub(has_service=lambda d, n: n in action_names, async_call=self.services),
            auth=Stub(async_get_user=AsyncMock(return_value=self.user)),
        )
        deps = {
            "homeassistant.helpers": Stub(entity_registry=Stub(async_get=lambda _: self.registry)),
            "homeassistant.auth.permissions.const": Stub(POLICY_READ="read", POLICY_CONTROL="control"),
            "homeassistant.util": Stub(slugify=lambda name: name.lower()),
            "_actions_test.settings": Stub(DOMAIN="ramili_talk", profile_suffix=lambda record, suffix: suffix),
            "_actions_test.transport": Stub(LanError=ValueError),
            "_actions_test.recipients": recipients,
        }
        self.enterContext(patch.dict(sys.modules, deps))
        sys.modules["_actions_test.video_binding"] = load("video_binding")
        sys.modules["_actions_test.roles"] = load("roles")
        self.module = load("mobile_actions")
        self.module.monotonic = lambda: self.now
        self.module.time = lambda: STAMP
        self.enterContext(patch.object(recipients, "local_now",
                                       return_value=datetime.fromtimestamp(STAMP, timezone.utc)))
        self.extras = self.module.MobileActions(self.hass, self.entry, self.manager)

    def listen(self, event_type, fn):
        self.assertEqual(event_type, "mobile_app_notification_action")
        self.receive = fn
        return self.listener

    async def push(self, kind="cry"):
        self.send.reset_mock()
        await recipients.push(
            self.hass, self.registry, self.entry.options, self.mode._active,
            kind, "Title", "Event", model=SLOT, extras=self.extras,
            binding=self.entry.data["cameras"][SLOT],
        )
        return {c.kwargs["target"][0]: c.kwargs["data"] for c in self.send.await_args_list}

    async def tokens(self):
        buttons = (await self.push())["route_1"]["actions"]
        return buttons[1]["action"], buttons[2]["action"]

    def tap(self, token, owner="user_1"):
        return self.receive(Stub(data={"action": token}, context=Stub(user_id=owner)))

    async def test_event_override_applies_to_delivery_and_outstanding_buttons(self):
        light, pause = await self.tokens()
        self.status["event_attachments"] = {"cry": {"actions": False, "snapshots": False}}
        await self.tap(light)
        await self.tap(pause)
        self.services.assert_not_awaited()
        self.update.assert_not_called()
        for data in (await self.push()).values():
            self.assertNotIn("image", data)
            self.assertNotIn("actions", data)
        for data in (await self.push("motion")).values():
            self.assertIn("image", data)
            self.assertIn("actions", data)

    async def test_button_combinations_keep_the_tap_target_and_snapshot_on_both_platforms(self):
        labels = {
            "route_1": ["PiP", "Ночник", "Пауза 15 мин"],
            "route_2": ["Камера и рация", "Включить ночник", "Движение и звук · пауза 15 мин"],
        }
        for mask in range(8):
            selected = [i for i in range(3) if mask & (1 << i)]
            buttons = [("camera", "light", "pause")[i] for i in selected]
            self.status["event_attachments"] = {"cry": {"buttons": buttons}}
            self.extras.handles.clear()
            payload = await self.push()
            for route, field in (("route_1", "clickAction"), ("route_2", "url")):
                data = payload[route]
                self.assertEqual(data[field], "/dashboard-baby/monitor?ramili-view=RV100_13")
                if "camera" in buttons:
                    expected = data[field] + ("&ramili-pip=1" if field == "clickAction" else "")
                    self.assertEqual(data["actions"][0]["uri"], expected)
                self.assertIn("image", data)
                self.assertEqual("actions" in data, bool(selected))
                self.assertEqual([item["title"] for item in data.get("actions", ())],
                                 [labels[route][i] for i in selected])
            self.assertEqual(len(self.extras.handles), 2 * len(set(buttons) - {"camera"}))

    async def test_light_only_never_falls_back_to_other_buttons(self):
        self.status["event_attachments"] = {"cry": {"buttons": ["light"]}}
        for state in ("on", "unknown", "unavailable"):
            self.registry.states[LIGHT].state = state
            for data in (await self.push()).values():
                self.assertNotIn("actions", data)
                self.assertIn("image", data)
        self.assertFalse(self.extras.handles)

    async def test_recheck_each_command_on_old_notifications(self):
        light, pause = await self.tokens()
        self.status["event_attachments"] = {"cry": {"buttons": ["camera", "pause"]}}
        await self.tap(light)
        self.services.assert_not_awaited()
        self.status["event_attachments"]["cry"]["buttons"] = ["light"]
        await self.tap(pause)
        self.update.assert_not_called()
        data = (await self.push())["route_1"]
        await self.tap(data["actions"][0]["action"])
        self.services.assert_awaited_once()

    async def test_replacement_with_same_buttons_never_inherits_old_handles(self):
        light, pause = await self.tokens()
        replacement = {**PAIR, "entry": "new"}
        self.entry.data["cameras"][SLOT] = replacement
        self.entry.options["monitor"][SLOT]["binding"] = replacement
        await self.tap(light)
        await self.tap(pause)
        self.update.assert_not_called()
        self.services.assert_not_awaited()

    async def test_settings_changed_during_permission_check_suppress_stale_buttons(self):
        self.status["event_attachments"] = {"cry": {"buttons": ["pause"]}}

        async def disable(_owner):
            self.status["event_attachments"]["cry"]["buttons"].clear()
            return self.user

        self.hass.auth.async_get_user.side_effect = disable
        for data in (await self.push()).values():
            self.assertNotIn("actions", data)
        self.assertFalse(self.extras.handles)

    async def test_excluding_camera_blocks_only_that_event_and_its_old_buttons(self):
        light, pause = await self.tokens()
        self.entry.options.update(voice_kinds=["cry"], event_camera_exclusions={"cry": {SLOT: dict(PAIR)}})
        self.assertEqual(await self.push("cry"), {})
        self.send.assert_not_awaited()
        await self.tap(light)
        await self.tap(pause)
        self.services.assert_not_awaited()
        self.update.assert_not_called()
        self.assertEqual(set(await self.push("motion")), {"route_1", "route_2"})
        self.entry.data["cameras"][SLOT] = {**PAIR, "entry": "replacement"}
        self.assertEqual(set(await self.push("cry")), {"route_1", "route_2"})

    async def test_platform_payloads_respect_shared_settings_and_are_unique(self):
        self.registry.phones.append(self.one)
        payload = await self.push()
        self.assertEqual(self.send.await_count, 2)
        self.assertEqual(payload["route_1"]["channel"], "Nursery")
        self.assertEqual(payload["route_2"]["push"], {"sound": "default"})
        tokens = set()
        for hook, field in (("route_1", "clickAction"), ("route_2", "url")):
            data = payload[hook]
            self.assertEqual(data["image"], "/api/camera_proxy/" + CAMERA)
            self.assertEqual(data[field], "/dashboard-baby/monitor?ramili-view=RV100_13")
            uri, light, pause = data["actions"]
            self.assertEqual(uri["action"], "URI")
            self.assertEqual(uri["uri"], data[field] + ("&ramili-pip=1" if field == "clickAction" else ""))
            for button in (light, pause):
                self.assertTrue(button["authenticationRequired"])
                self.assertNotIn(hook, button["action"])
                tokens.add(button["action"])
        self.assertEqual(len(tokens), 4)
        self.services.assert_not_awaited()

    async def test_android_actions_preserve_motion_text_and_speech(self):
        self.entry.options["voice_kinds"] = ["motion"]
        await self.push("motion")
        calls = [call.kwargs for call in self.send.await_args_list]
        visible = {c["target"][0]: c for c in calls if c["message"] != "TTS"}
        android, ios = visible["route_1"], visible["route_2"]
        self.assertEqual([b["title"] for b in android["data"]["actions"]],
                         ["PiP", "Ночник", "Пауза 15 мин"])
        self.assertEqual(android["message"], "Обнаружено движение")
        self.assertEqual(ios["message"], "Обнаружено движение")
        self.assertEqual(ios["data"]["actions"][0]["title"], "Камера и рация")
        self.assertEqual([c["data"]["tts_text"] for c in calls if c["message"] == "TTS"],
                         ["Nursery. Обнаружено движение."])

    async def test_pause_button_preserves_cry_text_without_light(self):
        self.hass.config.language = "en"
        self.registry.states[LIGHT].state = "on"
        payload = await self.push("cry")
        self.assertEqual([b["title"] for b in payload["route_1"]["actions"]], ["PiP", "Pause 15 min"])
        android = next(c.kwargs for c in self.send.await_args_list if c.kwargs["target"] == ["route_1"])
        self.assertEqual(android["message"], "Crying detected")
        self.status["actions"] = False
        await self.push("cry")
        for call in self.send.await_args_list:
            self.assertEqual(call.kwargs["message"], "Crying detected")

    async def test_pause_only_this_phone_for_fifteen_minutes_and_never_repeat(self):
        _, pause = await self.tokens()
        await self.tap(pause, owner="user_2")
        self.update.assert_not_called()
        await self.tap(pause)
        await self.tap(pause)
        self.update.assert_called_once()
        rules = self.mode._prefs["phone_rules"]
        self.assertEqual(rules["phone_1"], {
            "entry": "entry_1", "silent": ["ring"], "pause_until": STAMP + 900,
        })
        self.assertEqual(rules["phone_2"], {"entry": "entry_2", "muted": ["battery"]})
        for kind in ("motion", "sound"):
            self.assertEqual(set(await self.push(kind)), {"route_2"})
            for offset, result in ((899, "pause"), (900, None)):
                self.assertEqual(recipients.suppressed(
                    self.entry.options, self.one, kind, SLOT, None,
                    now=datetime.fromtimestamp(STAMP + offset, timezone.utc)), result)
        for kind in ("cry", "ring"):
            self.assertEqual(set(await self.push(kind)), {"route_1", "route_2"})
        self.services.assert_not_awaited()

    async def test_pause_never_shortens_a_longer_pause(self):
        self.entry.options["phone_rules"]["phone_1"]["pause_until"] = STAMP + 3600
        _, pause = await self.tokens()
        await self.tap(pause)
        self.assertEqual(self.mode._prefs["phone_rules"]["phone_1"]["pause_until"], STAMP + 3600)

    async def test_only_one_action_per_token_even_on_concurrent_taps(self):
        light, _ = await self.tokens()
        await self.tap(light, owner="user_2")
        self.services.assert_not_awaited()
        await asyncio.gather(self.tap(light), self.tap(light))
        await self.tap(light)
        self.services.assert_awaited_once()
        call = self.services.await_args
        self.assertEqual(call.args, ("light", "turn_on"))
        self.assertEqual(call.kwargs["target"], {"entity_id": LIGHT})
        self.assertEqual(call.kwargs["context"].user_id, "user_1")
        self.update.assert_not_called()

    async def test_no_old_expired_unloaded_or_unrelated_actions(self):
        light, pause = await self.tokens()
        self.now += 600
        for token in (light, pause, "unrelated", "", None, [], {}, 0):
            await self.tap(token)
        light, pause = await self.tokens()
        self.extras.close()
        self.listener.assert_called_once()
        await self.tap(light)
        await self.tap(pause)
        self.services.assert_not_awaited()
        self.update.assert_not_called()

    async def test_settings_binding_and_authorization_change_after_delivery(self):
        self.selection = recipients.HOME
        for item, key, bad in (
            (self.status, "actions", False),
            (self.entries["entry_1"].data, "user_id", "someone_else"),
            (self.entries["entry_1"].data, "device_id", "replaced"),
            (self.manager.cameras[SLOT], "entry", "replacement"),
            (vars(self.registry.states["person.example_1"]), "state", "not_home"),
            (vars(self.manager), "available", False),
        ):
            light, pause = await self.tokens()
            with patch.dict(item, {key: bad}):
                await self.tap(light)
                await self.tap(pause)
        self.services.assert_not_awaited()
        self.update.assert_not_called()

    async def test_nightlight_rechecks_permissions_talkback_privacy_and_light_state(self):
        for eid, value in ((PRIVACY, "on"), (PRIVACY, "unknown"), (LIGHT, "on"),
                           (LIGHT, "unavailable")):
            light, _ = await self.tokens()
            with patch.object(self.registry.states[eid], "state", value):
                await self.tap(light)
        light, _ = await self.tokens()
        self.manager.is_talking.return_value = True
        await self.tap(light)
        self.manager.is_talking.return_value = False
        for permission in ((CAMERA, "read"), (CAMERA, "control"), (LIGHT, "control")):
            light, _ = await self.tokens()
            self.denied.add(permission)
            await self.tap(light)
            self.denied.clear()
        self.services.assert_not_awaited()

    async def test_only_authorized_phones_receive_enrichments(self):
        for eid, policy in ((CAMERA, "read"), (CAMERA, "control"), (PRIVACY, "read")):
            self.denied.add((eid, policy))
            for data in (await self.push()).values():
                self.assertNotIn("image", data)
                self.assertNotIn("actions", data)
            self.denied.clear()
        self.denied.add((LIGHT, "control"))
        self.assertEqual(len((await self.push())["route_1"]["actions"]), 2)
        self.denied.clear()
        self.user.is_active = False
        self.assertNotIn("actions", (await self.push())["route_1"])

    async def test_restored_entity_is_not_a_live_confirmation(self):
        light, _ = await self.tokens()
        with patch.dict(self.registry.states[PRIVACY].attributes, {"restored": True}):
            payload = (await self.push())["route_1"]
            self.assertNotIn("actions", payload)
            self.assertNotIn("image", payload)
            await self.tap(light)
        light, _ = await self.tokens()
        with patch.dict(self.registry.states[LIGHT].attributes, {"restored": True}):
            self.assertEqual(len((await self.push())["route_1"]["actions"]), 2)
            await self.tap(light)
        self.services.assert_not_awaited()

    async def test_disable_while_resolving_authorization_prevents_light(self):
        light, _ = await self.tokens()

        async def disable(_owner):
            self.status["actions"] = False
            return self.user

        self.hass.auth.async_get_user.side_effect = disable
        await self.tap(light)
        self.services.assert_not_awaited()

    async def test_image_and_actions_can_be_enabled_separately(self):
        self.status["actions"] = False
        self.hass.config.language = "en"
        for data in (await self.push("motion")).values():
            self.assertNotIn("actions", data)
            self.assertIn("image", data)
        self.status.update(actions=True, snapshots=False)
        for hook, data in (await self.push("ring")).items():
            self.assertNotIn("image", data)
            self.assertEqual(data["actions"][0]["title"], "PiP" if hook == "route_1" else "Camera & talk")

    async def test_privacy_and_unavailable_camera_do_not_leak_images(self):
        for value in ("on", "unavailable", "unknown"):
            self.registry.states[PRIVACY].state = value
            for data in (await self.push()).values():
                self.assertNotIn("actions", data)
                self.assertNotIn("image", data)
        self.registry.states[PRIVACY].state = "off"
        for value in ("off", "unavailable", "unknown"):
            self.registry.states[CAMERA].state = value
            self.assertNotIn("image", (await self.push())["route_1"])
        self.registry.states[CAMERA] = Stub(state="idle", attributes={"restored": True})
        self.assertNotIn("image", (await self.push())["route_2"])

    async def test_enrichment_off_or_failed_still_sends_one_plain_alert_per_target(self):
        self.status.clear()
        for kind in ("motion", "cry", "sound", "ring", "battery"):
            payload = await self.push(kind)
            self.assertEqual(self.send.await_count, 1 if kind == "battery" else 2)
            for data in payload.values():
                self.assertNotIn("image", data)
                self.assertNotIn("actions", data)
        self.assertFalse(self.extras.handles)
        self.status.update(snapshots=True, actions=True)
        self.assertNotIn("actions", (await self.push("battery"))["route_1"])
        self.extras.enrich = AsyncMock(side_effect=TimeoutError)
        with self.assertLogs(recipients._LOGGER, "WARNING"):
            payload = await self.push()
        self.assertEqual(self.send.await_count, 2)
        self.assertEqual(set(payload), {"route_1", "route_2"})
        self.assertNotIn("actions", payload["route_1"])
        self.services.assert_not_awaited()

    async def test_already_routed_alert_not_sent_if_selection_changes_during_enrichment(self):
        self.selection = recipients.HOME
        async def disable(*args):
            self.selection = recipients.OFF
        self.extras.enrich = disable
        self.assertEqual(await self.push(), {})
        self.send.assert_not_awaited()
        self.services.assert_not_awaited()

    async def test_journal_is_per_entry_bounded_and_excludes_notification_payloads(self):
        for i in range(60):
            self.module.record(self.hass, self.entry, SLOT, f"event_{i}")
        self.module.record(self.hass, self.entry, "VRC400", "discarded")
        rows = self.module.journal(self.hass, self.entry)
        self.assertEqual(len(rows), 50)
        self.assertEqual(rows[0], (STAMP, SLOT, PAIR["entry"], "event_59"))
        self.assertEqual(rows[-1][-1], "event_10")
        self.assertFalse(self.module.journal(self.hass, Stub(entry_id="other")))


if __name__ == "__main__":
    unittest.main()
