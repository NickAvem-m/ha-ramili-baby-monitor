"""Exercise recipient selection and delivery against in-memory doubles only."""

import asyncio
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch


SOURCE = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk" / "recipients.py"
with patch.dict(sys.modules, {"ramili_test": SimpleNamespace()}):
    for name in ("camera_slots", "recipients"):
        spec = spec_from_file_location(f"ramili_test.{name}", SOURCE.with_name(name + ".py"))
        recipients = module_from_spec(spec)
        sys.modules[spec.name] = recipients
        spec.loader.exec_module(recipients)


def phone(index):
    return {
        "phone": f"phone_{index}", "entry": f"entry_{index}",
        "label": f"Телефон {index}", "owner": f"owner_{index}",
    }


class Directory:
    """HA registry lookups accept both stable references and current entity IDs."""

    def __init__(self, count=2):
        self.phones = [phone(i) for i in range(1, count + 1)]
        self.rows = {}
        self.states = {}
        for index, row in enumerate(self.phones, 1):
            for ref, eid, platform, value in (
                (row["phone"], f"notify.example_{index}", "mobile_app", "unknown"),
                (row["owner"], f"person.example_{index}", "person", "home"),
            ):
                self.rows[ref] = SimpleNamespace(
                    id=ref, entity_id=eid, platform=platform, disabled_by=None,
                    config_entry_id=row["entry"] if platform == "mobile_app" else None,
                )
                self.states[eid] = SimpleNamespace(state=value)

    def async_get(self, ref):
        return self.rows.get(ref) or next(
            (row for row in self.rows.values() if row.entity_id == ref), None
        )

    def get(self, eid):
        return self.states.get(eid)

    def is_state(self, eid, value):
        return eid in self.states and self.states[eid].state == value

    def targets(self, mode):
        return list(recipients.destinations(self.phones, mode, self, self))


class CameraOptions(unittest.TestCase):
    def test_only_local_dashboard_views(self):
        clean = recipients.clean_path
        self.assertEqual(clean(""), "/lovelace/0")
        for value in ("/lovelace/0", "/home/main", "/dashboard-demo/camera_1", "/1-demo/Floor-2"):
            self.assertEqual(clean(value), value)
        for value in (
            None, 1, " ", "https://example.invalid/home", "//dashboard-demo/main", "/lovelace",
            "/api/status", "/auth/login", "/config/home", "/developer-tools/state",
            "/Developer-Tools/state", "/lovelace/../auth", "/lovelace/%2F", r"/lovelace/\demo",
            "/lovelace/one/two", "/lovelace/main/", "/home/one?next=test", "/home/one#id",
            "/home/one\n", "/home/ two", "/home/" + "a" * 65, "/home/тест",
        ):
            with self.subTest(path=value), self.assertRaisesRegex(ValueError, "invalid_path"):
                clean(value)

    def test_plain_spoken_camera_names(self):
        clean = recipients.clean_name
        for value in ("", "Παιδί", "Детская-2", "Camera 1", "A" * 40):
            self.assertEqual(clean(value), value)
        self.assertEqual(clean("   Камера  1  "), "Камера 1")
        self.assertEqual(clean("   "), "")
        for value in (None, 42, "---", "A" * 41, "<b>Demo</b>", "one\ntwo", "X\u202e1", "X/Y"):
            with self.subTest(name=value), self.assertRaisesRegex(ValueError, "invalid_name"):
                clean(value)


class RecipientModes(unittest.TestCase):
    def setUp(self):
        self.directory = Directory()

    def test_labels_and_choices(self):
        check = recipients.check_label
        self.assertEqual(check("  Телефон\n 1\t", []), "Телефон 1")
        self.assertEqual(check("Т" * 32, []), "Т" * 32)
        for value in ("", "  \t", "Т" * 33):
            with self.assertRaisesRegex(ValueError, "invalid_label"):
                check(value, [])
        for value in (" ДОМа ", "телефон   1", "ТЕЛЕФОН 2"):
            with self.assertRaisesRegex(ValueError, "duplicate_label"):
                check(value, self.directory.phones)
        self.assertEqual(recipients.choices(self.directory.phones), [
            "Выключено", "Только дома", "Все", "Только Телефон 1", "Только Телефон 2"
        ])

    def test_three_or_more_phones_with_mixed_presence(self):
        for count in (3, 5):
            with self.subTest(count=count):
                directory = Directory(count)
                modes = recipients.choices(directory.phones)
                self.assertEqual(modes[:3], ["Выключено", "Только дома", "Все"])
                self.assertEqual(len(modes), 3 + count)
                targets = [f"notify.example_{i}" for i in range(1, count + 1)]
                directory.get("person.example_2").state = "not_home"
                self.assertEqual(directory.targets("Все"), targets)
                self.assertEqual(directory.targets("Только дома"), targets[:1] + targets[2:])
                for name, target in zip(modes[3:], targets):
                    self.assertEqual(directory.targets(name), [target])

    def test_explicit_modes_and_no_duplicates(self):
        directory = self.directory
        directory.phones.append(phone(1))
        for mode in (None, "", recipients.OFF, "Только удалённый", "notify.example_1"):
            self.assertEqual(directory.targets(mode), [])
        self.assertEqual(directory.targets(recipients.ALL), ["notify.example_1", "notify.example_2"])
        self.assertEqual(directory.targets("Только Телефон 2"), ["notify.example_2"])
        directory.phones.clear()
        self.assertEqual(directory.targets(recipients.ALL), [])

    def test_home_requires_current_presence(self):
        directory = self.directory
        directory.phones[1]["owner"] = None
        self.assertEqual(directory.targets(recipients.HOME), ["notify.example_1"])
        for value in ("unknown", "unavailable", "not_home", "work"):
            directory.get("person.example_1").state = value
            self.assertEqual(directory.targets(recipients.HOME), [])
        del directory.states["person.example_1"]
        self.assertEqual(directory.targets(recipients.HOME), [])
        self.assertEqual(directory.targets(recipients.ALL), ["notify.example_1", "notify.example_2"])
        self.assertEqual(directory.targets("Только Телефон 2"), ["notify.example_2"])

    def test_invalid_person_and_notify_records(self):
        for ref, changes in (
            ("owner_1", {"disabled_by": "user"}),
            ("owner_1", {"id": "replacement"}),
            ("owner_1", {"entity_id": "sensor.example"}),
            ("phone_1", {"platform": "group"}),
            ("phone_1", {"entity_id": "sensor.example"}),
            ("phone_1", {"disabled_by": "integration"}),
            ("phone_1", {"config_entry_id": None}),
            ("phone_1", {"config_entry_id": "different_entry"}),
            ("phone_1", {"id": "replacement"}),
        ):
            with self.subTest(ref=ref, changes=changes):
                directory = Directory()
                directory.states["sensor.example"] = SimpleNamespace(state="home")
                directory.rows[ref].__dict__.update(changes)
                self.assertEqual(directory.targets(recipients.HOME), ["notify.example_2"])
        self.assertIsNone(recipients.mobile(self.directory, "notify.example_1"))
        self.assertIsNone(recipients.person(self.directory, "person.example_1"))

    def test_rename_replacement_and_availability(self):
        directory = self.directory
        for ref, new in (("phone_1", "notify.renamed"), ("owner_1", "person.renamed")):
            row = directory.rows[ref]
            directory.states[new] = directory.states.pop(row.entity_id)
            row.entity_id = new
        self.assertEqual(directory.targets(recipients.HOME), ["notify.renamed", "notify.example_2"])
        directory.get("notify.renamed").state = "unavailable"
        self.assertEqual(directory.targets(recipients.ALL), ["notify.example_2"])
        del directory.states["notify.renamed"]
        self.assertEqual(directory.targets(recipients.ALL), ["notify.example_2"])
        del directory.rows["phone_2"]
        self.assertEqual(directory.targets(recipients.ALL), [])


class Push(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = Directory()
        self.call = AsyncMock()
        self.hass = SimpleNamespace(
            states=self.directory, services=SimpleNamespace(async_call=self.call)
        )
        self.prefs = {"phones": self.directory.phones, "kinds": ["ring"]}

    async def push(self, kind="ring", selection=lambda: recipients.ALL):
        await recipients.push(
            self.hass, self.directory, self.prefs, selection, kind, "Видеоняня", "Событие"
        )

    async def test_only_enabled_known_events_go_to_the_chosen_phone(self):
        self.assertEqual(set(recipients.EVENTS), {"ring", "motion", "sound", "cry", "battery", "critical"})
        await self.push("motion")
        self.prefs["kinds"].append("missed")
        await self.push("missed")
        await self.push(selection=lambda: recipients.OFF)
        self.call.assert_not_awaited()
        for kind in recipients.EVENTS:
            self.prefs["kinds"] = [kind]
            await self.push(kind, lambda: "Только Телефон 2")
            self.call.assert_awaited_once_with(
                "notify", "send_message", {"title": "Видеоняня", "message": "Событие"},
                target={"entity_id": "notify.example_2"}, blocking=True,
            )
            self.call.reset_mock()

    async def test_selection_rechecked_before_send(self):
        # The user switches off notifications after the initial target lookup.
        modes = iter([recipients.ALL, recipients.OFF, recipients.OFF])
        await self.push(selection=lambda: next(modes))
        self.call.assert_not_awaited()

    async def test_failed_phone_does_not_block_another_or_expose_error_details(self):
        async def send(*args, target, **kwargs):
            if target["entity_id"] == "notify.example_1":
                raise RuntimeError("internal detail")

        self.call.side_effect = send
        with self.assertLogs(recipients._LOGGER, level="WARNING") as logs:
            await self.push()
        self.assertCountEqual(
            [call.kwargs["target"]["entity_id"] for call in self.call.await_args_list],
            ["notify.example_1", "notify.example_2"],
        )
        self.assertEqual(len(logs.output), 1)
        self.assertNotIn("internal detail", logs.output[0])
        self.assertNotIn("notify.example", logs.output[0])

    async def test_timeout_and_unload_cancellation(self):
        async def pending(*args, **kwargs):
            await asyncio.Event().wait()

        self.call.side_effect = pending
        timeout = asyncio.timeout
        with patch.object(recipients.asyncio, "timeout", side_effect=lambda _: timeout(0)):
            with self.assertLogs(recipients._LOGGER, level="WARNING") as logs:
                await self.push(selection=lambda: "Только Телефон 1")
        self.assertEqual(len(logs.output), 1)
        self.call.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.push(selection=lambda: "Только Телефон 1")


if __name__ == "__main__":
    unittest.main()
