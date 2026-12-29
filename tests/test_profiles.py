"""Offline checks for the distributable Tuya Local profiles. Requires PyYAML."""

import json
from pathlib import Path
import unittest

import yaml


PROFILES = Path(__file__).resolve().parents[1] / "profiles"
EXPECTED = {"RV100": 37, "VRC400": 30}


def load_profile(model):
    path = PROFILES / f"ramili_{model.lower()}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def packet(cmd, digits):
    """Make synthetic metadata matching the observed ordering of DP 212."""
    return json.dumps(
        {
            "v": "5.0",
            "cost_time": "1" * digits,
            "cmd": cmd,
            "type": "image",
            "with": "resource",
            "alarm": True,
            "time": 1700000000,
            "files": ["not-a-photo"],
        },
        separators=(",", ":"),
    ).encode()


def extract(dp, payload):
    """Read one masked little-endian field. No camera or network required."""
    mask = int(dp["mask"], 16)
    offset = (mask & -mask).bit_length() - 1
    return (int.from_bytes(payload, dp["endianness"]) & mask) >> offset


def event_type(entity, payload):
    source = entity["dps"][0]
    value = str(extract(source, payload))
    for rule in source["mapping"]:
        if "dps_val" not in rule or rule["dps_val"] == value:
            return rule["value"]
    raise AssertionError("Missing fallback mapping")


class Profiles(unittest.TestCase):
    def test_profile_localization_preserves_protocol_and_entity_order(self):
        def without_labels(data):
            if isinstance(data, list):
                return [without_labels(row) for row in data]
            if isinstance(data, dict):
                return {k: without_labels(v) for k, v in data.items()
                        if k not in ("name", "value") or not isinstance(v, str)}
            return data

        for model in EXPECTED:
            src = PROFILES.parent / "custom_components/ramili_talk/bundled/en/profiles"
            raw = (src / f"ramili_{model.lower()}.yaml").read_text(encoding="utf-8")
            self.assertNotRegex(raw, r"[а-яёА-ЯЁ]")
            english = yaml.safe_load(raw)
            original = load_profile(model)
            self.assertEqual(without_labels(english), without_labels(original))
            self.assertEqual(english["products"], original["products"])
            for left, right in zip(original["entities"], english["entities"], strict=True):
                for dp, other in zip(left["dps"], right["dps"], strict=True):
                    self.assertEqual(dp["name"], other["name"])
                    for rule, alt in zip(dp.get("mapping", []), other.get("mapping", []), strict=True):
                        if rule.get("value") != alt.get("value"):
                            self.assertRegex(rule["value"], r"[а-яёА-ЯЁ]")
                            self.assertIn(left["entity"], ("light", "select"))

    def test_device_contract(self):
        product_ids = set()
        for model, count in EXPECTED.items():
            with self.subTest(model=model):
                conf = load_profile(model)
                self.assertEqual(set(conf), {"name", "products", "entities"})
                product, = conf["products"]
                self.assertEqual(set(product), {"manufacturer", "model", "id"})
                self.assertEqual(product["manufacturer"], "Ramili")
                self.assertEqual(product["model"], model)
                self.assertRegex(product["id"], r"^[a-zA-Z0-9]{16}$")
                product_ids.add(product["id"])
                entities = conf["entities"]
                self.assertEqual(len(entities), count)
                self.assertNotIn("camera", {e["entity"] for e in entities})
                points = [dp for e in entities for dp in e["dps"]]
                self.assertEqual({dp["id"] for dp in points if dp.get("hidden")}, {254})
                address, = [dp for dp in points if dp["id"] == 254]
                for key in ("hidden", "sensitive", "readonly", "optional"):
                    self.assertIs(address[key], True)
                ids = {dp["id"] for dp in points}
                self.assertTrue({138, 142, 143, 160, 212, 234, 237, 255} <= ids)
                self.assertEqual(ids & {145, 146, 147}, {145, 146, 147} if model == "VRC400" else set())
                self.assertEqual(ids & {116, 119, 161}, {116, 119, 161} if model == "RV100" else set())
                buttons = [dp for dp in points if dp["id"] == 119]
                if model == "RV100":
                    codes = [dp["mapping"][0]["dps_val"] for dp in buttons]
                    self.assertCountEqual(codes, "01234567")
                volume, = [dp for dp in points if dp["id"] == 160]
                self.assertEqual(volume["range"], {"min": 1, "max": 10})
        self.assertEqual(len(product_ids), len(EXPECTED))

    def test_event_profiles(self):
        for model in EXPECTED:
            events = [e for e in load_profile(model)["entities"] if e["entity"] == "event"]
            self.assertEqual(len(events), 4)
            self.assertTrue(all(dp.get("readonly") and dp.get("optional") for e in events for dp in e["dps"]))
            by_id = {e["dps"][0]["id"]: e for e in events}
            for dp_id, label in ((141, "sound"), (237, "cry")):
                event_dp, time_dp = by_id[dp_id]["dps"]
                self.assertEqual(time_dp["name"], "reported_at")
                self.assertEqual(time_dp["id"], dp_id)
                self.assertEqual([r["value"] for r in event_dp["mapping"]], [None, label])
            shared = [e for e in events if e["dps"][0]["id"] == 212]
            self.assertEqual(len(shared), 2)
            for e in shared:
                dp = e["dps"][0]
                self.assertEqual(dp["name"], "event")
                self.assertEqual(dp["mapping"][-1], {"value": None, "hidden": True})
                self.assertTrue(all(d["type"] == "base64" and d["id"] == 212 for d in e["dps"]))
                self.assertEqual([d["name"] for d in e["dps"][1:]], [f"clock_{n}" for n in range(5)])
            for cmd, expected in (
                ("ipc_motion", "motion"), ("ipc_doorbell", "ring"),
                ("ipc_unconnected", "missed"), ("ipc_unknown", None),
                ("ipc_doorbell_extra", None), ("ipc_unconnected_x", None),
                ("ipc_motion_x", None),
            ):
                for digits in range(1, 7):
                    with self.subTest(model=model, command=cmd, digits=digits):
                        payload = packet(cmd, digits)
                        detected = []
                        for event in shared:
                            result = event_type(event, payload)
                            if result is None:
                                continue
                            detected.append(result)
                            clock = b"".join(
                                extract(d, payload).to_bytes(6, "little")
                                for d in event["dps"][1:]
                            )
                            self.assertIn(b'"time":1700000000,', clock)
                            self.assertNotIn(b"not-a-photo", clock)
                        self.assertEqual(detected, [expected] if expected else [])


if __name__ == "__main__":
    unittest.main()
