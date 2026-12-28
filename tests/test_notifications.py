"""Portable checks of the notification blueprint contracts. Requires PyYAML."""

from pathlib import Path
import unittest

import yaml


BASE = Path(__file__).resolve().parents[1]
TEMPLATES = BASE / "blueprints" / "automation" / "ramili"


class BlueprintLoader(yaml.SafeLoader):
    """Preserve the !input references without expanding user actions."""


BlueprintLoader.add_constructor("!input", lambda loader, node: "!" + loader.construct_scalar(node))


def load(filename):
    return yaml.load((TEMPLATES / filename).read_text(encoding="utf-8"), Loader=BlueprintLoader)


class NotificationBlueprints(unittest.TestCase):
    def test_explicit_delivery(self):
        for name in ("event-alert.yaml", "low-battery.yaml"):
            with self.subTest(name=name):
                config = load(name)
                inputs = config["blueprint"]["input"]
                self.assertEqual(config["blueprint"]["domain"], "automation")
                self.assertEqual(inputs["deliver"]["selector"], {"action": {}})
                self.assertNotIn("default", inputs["deliver"])
                trigger, = config["triggers"]
                guard, variables, delivery = config["actions"]
                self.assertEqual(guard, {"condition": "trigger", "id": trigger["id"]})
                for field in ("alert_message", "alert_title", "alert_tag"):
                    self.assertIn(field, variables["variables"])
                self.assertEqual(delivery, {"sequence": "!deliver"})

    def test_event_inputs_match_both_profiles(self):
        config = load("event-alert.yaml")
        trigger, = config["triggers"]
        self.assertEqual(trigger["trigger"], "event.received")
        self.assertEqual(trigger["options"]["event_type"], "!kind")
        kind = config["blueprint"]["input"]["kind"]
        self.assertEqual(kind["default"], "ring")
        accepted = {item["value"] for item in kind["selector"]["select"]["options"]}
        self.assertEqual(accepted, {"ring", "motion", "sound", "cry"})
        for model in ("rv100", "vrc400"):
            profile = BASE / "profiles" / f"ramili_{model}.yaml"
            entities = yaml.safe_load(profile.read_text(encoding="utf-8"))["entities"]
            found = set()
            for entity in entities:
                if entity["entity"] != "event":
                    continue
                mapped = {item["value"] for item in entity["dps"][0]["mapping"]}
                kinds = mapped & accepted
                if kinds:
                    attrs = {item["name"] for item in entity["dps"][1:]}
                    if kinds & {"ring", "motion"}:
                        self.assertTrue({f"clock_{i}" for i in range(5)} <= attrs)
                    else:
                        self.assertIn("reported_at", attrs)
                    found.update(kinds)
            self.assertEqual(found, accepted)

    def test_battery_is_discharge_only(self):
        config = load("low-battery.yaml")
        trigger, = config["triggers"]
        self.assertEqual(trigger["trigger"], "battery.level_crossed_threshold")
        self.assertEqual(trigger["options"]["threshold"], {
            "type": "between", "value_min": {"number": 0}, "value_max": {"number": "!limit"}
        })
        self.assertIn(
            {"condition": "state", "entity_id": "!external_power", "state": "off"},
            config["conditions"],
        )


if __name__ == "__main__":
    unittest.main()
