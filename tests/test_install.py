"""Offline ZIP and HTML installer checks. Outputs use temporary directories."""

import base64
from html import unescape
import json
from pathlib import Path
import re
import stat
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools.build_install import ROOT, INTEGRATION_FILES, build_install, install_files
from tools.build_wizard import build_wizard


class LicenseNotice(unittest.TestCase):
    def test_license_in_all_archives_and_wizard(self):
        notice = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Copyright (c)", notice)
        expected = "/*\n" + notice + "*/\n"
        pip = "www/ramili-pip.js"

        with TemporaryDirectory() as temp:
            work = Path(temp).resolve()
            for model in ("RV100", "VRC400", "both"):
                for without_integration in (False, True):
                    with self.subTest(model=model, without_integration=without_integration):
                        archive = work / f"{model}-{without_integration}.zip"
                        build_install(archive, model, without_integration)
                        with ZipFile(archive) as kit:
                            text = kit.read(pip).decode("utf-8").replace("\r\n", "\n")
                            self.assertTrue(text.startswith(expected))

            output = work / "setup.html"
            build_wizard(output)
            html = output.read_text(encoding="utf-8")
            section = re.search(
                r'<details>\s*<summary>Лицензия MIT</summary>\s*'
                r'<pre id="license" lang="en">(.*?)</pre>\s*</details>',
                html, re.S,
            )
            self.assertIsNotNone(section)
            self.assertEqual(unescape(section[1]), notice)
            payload = re.search(r'<script id="kit" type="application/json">(.*?)</script>', html)
            self.assertIsNotNone(payload)
            raw = base64.b64decode(json.loads(payload[1])[pip]["bytes"], validate=True)
            self.assertTrue(raw.decode("utf-8").replace("\r\n", "\n").startswith(expected))


class InstallArchive(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.root = self.work / "project"
        self.common = {"blueprints/automation/ramili/event-alert.yaml", "www/ramili-pip.js"}
        self.rv = {"blueprints/script/ramili/ptz_step.yaml", "blueprints/script/ramili/ptz_pad.yaml", "www/ramili-ptz.js"}
        self.vrc = {"blueprints/automation/ramili/low-battery.yaml"}
        self.integration = {"custom_components/ramili_talk/" + name for name in INTEGRATION_FILES}
        extra = {
            "configuration.yaml", "www/ramili-talk.js", "www/other.js",
            "profiles/unused.yaml", "custom_components/ramili_talk/debug.py",
            "custom_components/ramili_talk/translations/draft.json",
            "custom_components/ramili_talk/profiles/ramili_rv100.yaml",
            "custom_components/ramili_talk/profiles/ramili_vrc400.yaml",
        }
        for item in self.common | self.rv | self.vrc | self.integration | extra:
            self.populate(item)
        for model in ("rv100", "vrc400"):
            self.populate(f"profiles/ramili_{model}.yaml")

    def populate(self, item):
        path = self.root / item
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(item.encode())

    def test_exact_members_and_profile_mapping(self):
        for model in ("RV100", "VRC400", "both"):
            for without_integration in (False, True):
                with self.subTest(model=model, without_integration=without_integration):
                    expected = set(self.common)
                    if model != "VRC400":
                        expected.update(self.rv, {"custom_components/tuya_local/devices/ramili_rv100.yaml"})
                    if model != "RV100":
                        expected.update(self.vrc, {"custom_components/tuya_local/devices/ramili_vrc400.yaml"})
                    if not without_integration:
                        expected.update(self.integration)
                        if model != "VRC400":
                            expected.add("custom_components/ramili_talk/profiles/ramili_rv100.yaml")
                        if model != "RV100":
                            expected.add("custom_components/ramili_talk/profiles/ramili_vrc400.yaml")
                    output = self.work / f"{model}-{without_integration}.zip"
                    names = build_install(output, model, without_integration, root=self.root)
                    self.assertEqual(names, sorted(expected))
                    with ZipFile(output) as archive:
                        self.assertEqual(archive.namelist(), names)
                        self.assertIsNone(archive.testzip())
                        for item in archive.infolist():
                            self.assertTrue(stat.S_ISREG(item.external_attr >> 16))
                            source = item.filename
                            if source.startswith(("custom_components/tuya_local/devices/", "custom_components/ramili_talk/profiles/")):
                                source = "profiles/" + Path(source).name
                            self.assertEqual(archive.read(item), source.encode())

    def test_legacy_build_switch(self):
        new = install_files(self.root, without_integration=True)
        self.assertEqual(new, install_files(self.root, without_talk=True))
        self.assertEqual(list(new), build_install(
            self.work / "legacy.zip", root=self.root, without_talk=True
        ))

    def test_guard_required_only_for_integration(self):
        guard = self.root / "custom_components/ramili_talk/profile_guard.py"
        guard.unlink()
        with self.assertRaisesRegex(ValueError, "profile_guard"):
            install_files(self.root)
        basic = install_files(self.root, without_integration=True)
        self.assertFalse(any(name.startswith("custom_components/ramili_talk/") for name in basic))

    def test_reproducible_no_overwrite(self):
        first, second = self.work / "first.zip", self.work / "second.zip"
        build_install(first, root=self.root)
        (self.root / "www/ramili-pip.js").touch()
        build_install(second, root=self.root)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        with self.assertRaises(FileExistsError):
            build_install(first, "RV100", root=self.root)
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_no_fallback_to_old_javascript(self):
        (self.root / "custom_components/ramili_talk/ramili-talk.js").unlink()
        output = self.work / "missing.zip"
        with self.assertRaisesRegex(ValueError, "ramili-talk"):
            build_install(output, root=self.root)
        self.assertFalse(output.exists())
        build_install(output, without_integration=True, root=self.root)

    def test_optional_assets(self):
        (self.root / "www/ramili-ptz.js").unlink()
        self.populate("www/ramili-panel.js")
        members = install_files(self.root)
        self.assertIn("www/ramili-panel.js", members)
        self.assertNotIn("www/ramili-ptz.js", members)

    def test_reject_links_to_files_and_directories(self):
        link = self.work / "alias"
        try:
            link.symlink_to(self.root, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest("Symlinks not available")
        with self.assertRaisesRegex(ValueError, "linked path"):
            install_files(link)
        with self.assertRaisesRegex(ValueError, "linked path"):
            build_install(link / "out.zip", root=self.root)
        (self.root / "www/ramili-panel.js").symlink_to(self.root / "missing")
        with self.assertRaisesRegex(ValueError, "linked path"):
            install_files(self.root)
