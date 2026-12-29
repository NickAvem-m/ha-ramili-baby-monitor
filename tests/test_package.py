"""Offline checks for examples, references, and bundled illustrations."""
from pathlib import Path
import re
import unittest
from urllib.parse import parse_qs, unquote, urlsplit
from xml.etree import ElementTree

import yaml


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
GUIDES = [*ROOT.glob("*.md"), *DOCS.rglob("*.md")]


class Package(unittest.TestCase):
    def test_links(self):
        for guide in GUIDES:
            links = re.findall(r"\[[^\]]*\]\(([^)]+)\)", guide.read_text(encoding="utf-8"))
            for link in links:
                with self.subTest(page=guide.relative_to(ROOT), target=link):
                    parsed = urlsplit(link)
                    if parsed.scheme:
                        self.assertEqual(parsed.scheme, "https")
                        continue
                    target = (guide.parent / parsed.path).resolve() if parsed.path else guide
                    self.assertTrue(target.is_relative_to(ROOT))
                    self.assertTrue(target.is_file())
                    if parsed.fragment and target.suffix == ".md":
                        titles = re.findall(
                            r"^#{1,6} +(.+)$", target.read_text(encoding="utf-8"), re.M
                        )
                        anchors = {
                            re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles
                        }
                        self.assertIn(unquote(parsed.fragment), anchors)

    def test_bilingual_navigation(self):
        english = (ROOT / "README.md").read_text(encoding="utf-8")
        russian = (ROOT / "README.ru.md").read_text(encoding="utf-8")
        self.assertIn("[Русский](README.ru.md)", english)
        self.assertIn("[English](README.md)", russian)
        # docs/english.md is the single-page English walkthrough.
        names = {path.name for path in DOCS.glob("*.md")} - {"english.md"}
        self.assertEqual(names, {path.name for path in (DOCS / "en").glob("*.md")})
        for name in sorted(names):
            with self.subTest(page=name):
                self.assertIn(f"(docs/{name}", russian)
                self.assertIn(f"(docs/en/{name}", english)
                ru = (DOCS / name).read_text(encoding="utf-8")
                en = (DOCS / "en" / name).read_text(encoding="utf-8")
                self.assertIn(f"[English](en/{name})", ru)
                self.assertIn(f"[Русский](../{name})", en)
                self.assertIn("(../README.ru.md)", ru)
                self.assertIn("(../../README.md)", en)

    def test_english_screenshots(self):
        pages = [ROOT / "README.md", ROOT / "README.en.md", DOCS / "english.md",
                 *(DOCS / "en").glob("*.md")]
        for page in pages:
            text = page.read_text(encoding="utf-8")
            for path in re.findall(r"!\[[^\]]*\]\(([^)]+\.(?:png|jpg))\)", text):
                with self.subTest(page=page.relative_to(ROOT), image=path):
                    image = (page.parent / path).resolve()
                    self.assertEqual(image.parent, ROOT / "assets" / "en")
                    self.assertTrue((ROOT / "assets" / image.name).is_file())

    def test_marketplace_install_order(self):
        expected = ["make-all/tuya-local", "NickAvem-m/ha-ramili-baby-monitor"]
        for page in ["README.md", "README.en.md", "README.ru.md", "docs/install.md",
                     "docs/english.md", "docs/en/install.md"]:
            with self.subTest(page=page):
                text = (ROOT / page).read_text(encoding="utf-8")
                projects = []
                for url in re.findall(r"https://my[.]home-assistant[.]io/redirect/marketplace_repository/[?][^)]+", text):
                    params = parse_qs(urlsplit(url).query)
                    self.assertEqual(params["category"], ["integration"])
                    projects.append(params["owner"][0] + "/" + params["repository"][0])
                self.assertEqual(projects, expected)
                wizard = "https://my.home-assistant.io/redirect/config_flow_start/?domain=ramili_talk"
                self.assertIn(wizard, text)
                self.assertGreater(text.index(wizard), text.index("repository=ha-ramili-baby-monitor"))
                for project in expected:
                    self.assertIn(f"\nhttps://github.com/{project}\n", text)

    def test_yaml_examples(self):
        marker = chr(96) * 3
        pattern = rf"^{marker}ya?ml\n(.*?)\n{marker}$"
        for guide in GUIDES:
            blocks = re.findall(pattern, guide.read_text(encoding="utf-8"), re.S | re.M)
            for i, block in enumerate(blocks):
                with self.subTest(page=guide.name, example=i):
                    self.assertIsInstance(yaml.safe_load(block), (dict, list))

    def test_dashboard_defaults(self):
        for model in ("rv100", "vrc400"):
            card = ROOT / "dashboard" / f"{model}.yaml"
            video, controls = yaml.safe_load(card.read_text(encoding="utf-8"))["cards"]
            self.assertEqual(video["camera_view"], "auto")
            self.assertTrue(video["entity"].startswith("camera."))
            for tile in [video, *controls["cards"]]:
                self.assertEqual(tile["tap_action"]["action"], "more-info")
                self.assertEqual(tile["hold_action"]["action"], "none")

    def test_illustrations_are_self_contained(self):
        for filename in ("cover.svg", "flow.svg", "cards.svg"):
            svg = ElementTree.parse(ROOT / "assets" / filename)
            for element in svg.iter():
                self.assertNotIn(element.tag.split("}")[-1], {"image", "script", "foreignObject"})
                for key, value in element.attrib.items():
                    if key.endswith("href"):
                        self.assertTrue(value.startswith("#"))
                    if "url(" in value:
                        self.assertTrue(value.startswith("url(#"))


if __name__ == "__main__":
    unittest.main()
