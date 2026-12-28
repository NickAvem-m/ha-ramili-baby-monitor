"""Offline contract between the RV100 profile, script blueprint and dashboard."""

from pathlib import Path
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]


class Loader(yaml.SafeLoader):
    """Keep the Home Assistant !input references as plain text in this test."""


Loader.add_constructor("!input", lambda loader, node: "!" + loader.construct_scalar(node))


class PTZ(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ROOT / "blueprints/script/ramili/ptz_step.yaml"
        cls.bp = yaml.load(source.read_text(encoding="utf-8"), Loader=Loader)

    def test_profile(self):
        profile = ROOT / "profiles/ramili_rv100.yaml"
        entities = yaml.safe_load(profile.read_text(encoding="utf-8"))["entities"]
        by_name = {item.get("name"): item for item in entities}
        fields = self.bp["blueprint"]["input"]
        stop = by_name[fields["stop_button"]["name"]]
        self.assertEqual(stop["icon"], "mdi:stop-circle-outline")
        self.assertEqual(stop["dps"][0]["id"], 116)
        privacy = by_name[fields["privacy_switch"]["name"]]
        self.assertEqual(privacy["icon"], "mdi:incognito")
        self.assertEqual(privacy["dps"][0]["id"], 105)
        for key, code in zip(("up", "right", "down", "left"), "0246"):
            entity = by_name[fields[key + "_button"]["name"]]
            self.assertEqual(entity["icon"], "mdi:arrow-" + key)
            self.assertEqual(entity["dps"][0]["id"], 119)
            self.assertEqual(entity["dps"][0]["mapping"][0]["dps_val"], code)

    def test_privacy_switch_identity_and_restored_state(self):
        variables, privacy, guard, move = self.bp["sequence"][:4]
        self.assertEqual(variables["variables"]["privacy_key"], "!privacy_switch")
        self.assertEqual(privacy["entity_id"], "!privacy_switch")
        self.assertEqual(privacy["state"], "off")
        self.assertEqual(guard["condition"], "template")
        self.assertIn("and is_state_attr(privacy_key, 'icon', 'mdi:incognito')", guard["value_template"])
        self.assertIn("and not is_state_attr(privacy_key, 'restored', true)", guard["value_template"])
        self.assertEqual(move["action"], "button.press")

    def test_arrow_assignments_checked_before_movement(self):
        variables, _, guard, move = self.bp["sequence"][:4]
        arrows = variables["variables"]["arrows"]
        for direction in ("up", "left", "down", "right"):
            with self.subTest(direction=direction):
                self.assertEqual(arrows[direction], f"!{direction}_button")
                self.assertIn(
                    f"and is_state_attr(arrows.{direction}, 'icon', 'mdi:arrow-{direction}')",
                    guard["value_template"],
                )
        self.assertEqual(move["target"]["entity_id"], "{{ arrows[direction] }}")

    def test_stop_sequence(self):
        self.assertEqual(self.bp["mode"], "single")
        self.assertEqual(self.bp["blueprint"]["input"]["step_ms"]["default"], 60)
        seq = self.bp["sequence"]
        self.assertIn("mdi:stop-circle-outline", seq[2]["value_template"])
        move, _, stop, pause, repeat = seq[-5:]
        self.assertEqual(move["action"], "button.press")
        self.assertIs(move["continue_on_error"], True)
        self.assertIs(stop["continue_on_error"], True)
        self.assertEqual(pause["delay"]["milliseconds"], 105)
        for action in (stop, repeat):
            self.assertEqual(action["action"], "button.press")
            self.assertEqual(action["target"]["entity_id"], "!stop_button")

    def test_dashboard(self):
        dashboard = ROOT / "dashboard/ptz.yaml"
        cards = yaml.safe_load(dashboard.read_text(encoding="utf-8"))["cards"]
        self.assertEqual(len(cards), 5)
        for card, direction in zip(cards, ["left", "up", None, "down", "right"]):
            tap = card["tap_action"]
            if direction:
                self.assertEqual(tap["perform_action"], "script.nursery_ptz")
                self.assertEqual(tap["data"]["direction"], direction)
                self.assertEqual(card["icon"], "mdi:arrow-" + direction)
            else:
                self.assertEqual(tap["perform_action"], "button.press")
                self.assertEqual(tap["target"]["entity_id"], "button.nursery_ptz_stop")


if __name__ == "__main__":
    unittest.main()
