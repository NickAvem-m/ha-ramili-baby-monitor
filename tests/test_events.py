"""Offline tests of the built-in alerts. No HA, services or camera required."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk" / "events.py"
SPEC = spec_from_file_location("ramili_events", SOURCE)
events = module_from_spec(SPEC)
SPEC.loader.exec_module(events)
NOW = 1_700_000_000


def state(value, kind=None, timestamp=NOW):
    attrs = {"event_type": kind}
    if kind in ("ring", "motion", "missed"):
        clock = f'true,"time":{timestamp},'.encode().ljust(30, b" ")
        for i in range(5):
            attrs[f"clock_{i}"] = int.from_bytes(clock[6 * i:6 * i + 6], "little")
    elif kind:
        attrs["reported_at"] = str(timestamp)
    return SimpleNamespace(state=value, attributes=attrs)


class EventReports(unittest.TestCase):
    def test_device_timestamp_windows(self):
        for kind, window in (("ring", 20), ("motion", 45), ("cry", 45), ("sound", 45)):
            for age in (-6, -5, 0, window, window + 1):
                with self.subTest(kind=kind, age=age):
                    history = events._History(NOW - 90)
                    new = state("first", kind, NOW - age)
                    self.assertEqual(events._epoch(new), NOW - age)
                    self.assertEqual(
                        history.accept(kind, state("unknown"), new, NOW), -5 <= age <= window
                    )

    def test_missing_and_invalid_device_times(self):
        for word in (-1, 1 << 48, None, "invalid", 0):
            bad = state("first", "motion")
            bad.attributes["clock_2"] = word
            self.assertEqual(events._epoch(bad), 0)
        bad = state("first", "ring")
        del bad.attributes["clock_4"]
        bad.attributes["reported_at"] = str(NOW)
        self.assertEqual(events._epoch(bad), 0)
        for value in ("invalid", None, "", "nan", float("inf")):
            bad = state("first", "sound")
            bad.attributes["reported_at"] = value
            self.assertEqual(events._epoch(bad), 0)
        self.assertEqual(events._epoch(state("unknown", "ring")), 0)
        self.assertEqual(events._epoch(state("unavailable", "sound")), 0)

    def test_ignored_reports(self):
        for old, new in (
            (None, state("first", "ring")),
            (state("unavailable"), state("first", "ring")),
            (state("first"), None),
            (state("first"), state("unknown", "ring")),
            (state("first"), state("unavailable", "ring")),
            (state("first"), state("first", "ring")),
            (state("first"), state("second", "missed")),
            (state("first"), state("second", "cry")),
            (state("first", "ring"), state("second", "ring")),
            (state("first", "missed"), state("second", "ring")),
        ):
            with self.subTest(old=old, new=new):
                history = events._History(NOW - 30)
                self.assertFalse(history.accept("ring", old, new, NOW))

    def test_startup_and_reconnect(self):
        history = events._History(NOW)
        unknown = state("unknown")
        self.assertFalse(history.accept("cry", unknown, state("old", "cry", NOW - 1), NOW))
        history.remember(state("existing", "cry"), NOW)
        self.assertFalse(history.accept("cry", unknown, state("replay", "cry"), NOW + 1))
        first = state("first", "cry", NOW + 2)
        self.assertTrue(history.accept("cry", unknown, first, NOW + 2))
        self.assertFalse(history.accept("cry", first, state("unavailable"), NOW + 3))
        self.assertFalse(history.accept("cry", unknown, first, NOW + 10))
        self.assertTrue(history.accept("cry", unknown, state("new", "cry", NOW + 11), NOW + 11))

    def test_interval_and_out_of_order_replays(self):
        history = events._History(NOW - 30)
        unknown = state("unknown")
        first = state("first", "sound", NOW - 10)
        self.assertTrue(history.accept("sound", unknown, first, NOW))
        self.assertFalse(history.accept("sound", first, state("soon", "sound", NOW + 4), NOW + 4))
        second = state("second", "sound", NOW + 5)
        self.assertTrue(history.accept("sound", unknown, second, NOW + 5))
        self.assertFalse(history.accept("sound", unknown, first, NOW + 11))
        self.assertFalse(history.accept("sound", unknown, second, NOW + 11))
        # A broken clock must not permanently suppress future events.
        bad = state("bad", "sound", NOW + 3600)
        self.assertFalse(history.accept("sound", second, bad, NOW + 12))
        self.assertTrue(history.accept("sound", bad, state("next", "sound", NOW + 13), NOW + 13))


class BatteryReports(unittest.TestCase):
    def test_crossing(self):
        for old, new, limit, expected in (
            ("21", "20", "20.0", 20),
            ("31", "30", "30", 30),
            ("100", "0", "50", 0),
            ("11", "8", "10", 8),
            ("11", "10", "50", 10),
            ("49", "9", "50", 9),
            ("51", "8", "50", 8),
            ("10", "9", "50", None),
            ("9", "11", "50", None),
            ("20", "19", "20", None),
            ("19", "20", "20", None),
            ("21", "21", "20", None),
            ("21", "20", "10", None),
            ("unknown", "19", "20", None),
            ("21", "unavailable", "20", None),
            ("101", "20", "20", None),
            ("21", "-1", "20", None),
        ):
            with self.subTest(old=old, new=new, limit=limit):
                self.assertEqual(events._low_battery(old, new, "off", limit), expected)

    def test_power_and_fallback(self):
        for power in ("on", "unknown", "unavailable", None):
            self.assertIsNone(events._low_battery("21", "19", power, "20"))
        for limit in ("unknown", "unavailable", None, "nan", "51", "9"):
            self.assertEqual(events._low_battery("21", "20", "off", limit), 20)
            self.assertIsNone(events._low_battery("22", "21", "off", limit))


if __name__ == "__main__":
    unittest.main()
