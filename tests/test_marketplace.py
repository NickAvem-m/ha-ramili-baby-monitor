"""Exercise the Marketplace folder without Home Assistant or any live devices."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "ramili_talk"
spec = spec_from_file_location("profile_guard", COMPONENT / "profile_guard.py")
guard = module_from_spec(spec)
spec.loader.exec_module(guard)


class Marketplace(unittest.TestCase):
    def setUp(self):
        area = TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name).resolve()
        components = self.root / "custom_components"
        self.talk = components / COMPONENT.name
        shutil.copytree(COMPONENT, self.talk)
        self.tuya = components / "tuya_local"
        self.devices = self.tuya / "devices"
        self.devices.mkdir(parents=True)
        (self.tuya / "manifest.json").write_text('{"domain":"tuya_local"}')
        self.rv = self.devices / "ramili_rv100.yaml"
        self.vrc = self.devices / "ramili_vrc400.yaml"

    def test_language_selection_and_recovery(self):
        for language in ("en", "en-GB", "fr", "de"):
            with self.subTest(language=language):
                self.assertEqual(guard.prepare(self.root, False, language)[0], "prepare")
                self.assertFalse(self.rv.exists() or self.vrc.exists())
                self.assertEqual(guard.prepare(self.root, True, language), ("ready", ""))
                for rel in guard._BLUEPRINTS:
                    dest = self.root / "blueprints" / rel
                    self.assertEqual(dest.read_bytes(), (self.talk / "bundled/en/blueprints" / rel).read_bytes())
                for file in (self.rv, self.vrc):
                    self.assertEqual(file.read_bytes(), (self.talk / "bundled/en/profiles" / file.name).read_bytes())
                self.assertEqual(guard.prepare(self.root, True, "ru"), ("ready", ""))
                self.assertIn("Baby monitor", self.rv.read_text())
                self.rv.unlink()
                self.vrc.unlink()
                result = guard._restore_installed(self.root, ["RV100"], {"RV100"})
                self.assertEqual(result, {"RV100": "restored", "VRC400": "restored"})
                self.assertIn("Baby monitor", self.rv.read_text())
                self.assertIn("Baby monitor", self.vrc.read_text())
                self.rv.unlink()
                self.vrc.unlink()
                shutil.rmtree(self.root / "blueprints")

    def test_no_implicit_conversion_or_overwrite(self):
        self.assertEqual(guard.prepare(self.root, True, "ru-RU"), ("ready", ""))
        old = self.rv.read_bytes()
        self.assertEqual(guard.prepare(self.root, True, "en"), ("ready", ""))
        self.assertEqual(old, (ROOT / "profiles" / self.rv.name).read_bytes())
        self.assertEqual(self.rv.read_bytes(), old)
        self.vrc.unlink()
        self.rv.write_bytes(old + b"# user changes")
        self.assertEqual(guard.prepare(self.root, True, "en"), ("conflict", self.rv.name))
        self.assertFalse(self.vrc.exists())
        self.assertEqual(self.rv.read_bytes(), old + b"# user changes")

    def test_english_profile_pin_and_path(self):
        ref = self.talk / "bundled/en/profiles" / self.rv.name
        ref.write_bytes(ref.read_bytes() + b"# changed")
        self.assertEqual(guard.prepare(self.root, True, "en"), ("reference", self.rv.name))
        self.assertFalse(self.rv.exists() or self.vrc.exists())
        path = self.talk / "bundled/en"
        path.rename(self.root / "redirect")
        path.symlink_to(self.root / "redirect", target_is_directory=True)
        self.assertEqual(guard.prepare(self.root, True, "en")[0], "reference")
        self.assertFalse(self.rv.exists() or self.vrc.exists())

    def test_update_before_pairing_second_model(self):
        self.assertEqual(guard.prepare(self.root, True), ("ready", ""))
        self.rv.unlink()
        self.vrc.unlink()
        self.assertEqual(guard._restore_installed(self.root, ()), {})
        self.assertFalse(self.rv.exists() or self.vrc.exists())
        self.assertEqual(guard._restore_installed(self.root, ("RV100",)),
                         {"RV100": "restored", "VRC400": "restored"})
        self.assertEqual(guard.prepare(self.root), ("ready", ""))
        self.rv.write_bytes(b"# user change")
        self.vrc.unlink()
        self.assertEqual(guard._restore_installed(self.root, ("VRC400",)),
                         {"RV100": "conflict", "VRC400": "restored"})
        self.assertEqual(self.rv.read_bytes(), b"# user change")
        shutil.rmtree(self.talk / "bundled")
        self.rv.unlink()
        self.assertEqual(guard._restore_installed(self.root, ("VRC400",)), {"VRC400": "ok"})
        self.assertFalse(self.rv.exists())

    def test_brand_changes_keep_the_existing_domain_and_translation_keys(self):
        manifest = json.loads((self.talk / "manifest.json").read_bytes())
        self.assertEqual(manifest["domain"], "ramili_talk")
        self.assertEqual(manifest["name"], "Ramili Baby Monitor")
        for lang, title in (("ru", "Видеоняни Ramili"), ("en", manifest["name"])):
            text = json.loads((self.talk / "translations" / f"{lang}.json").read_bytes())
            self.assertEqual(text["title"], title)
            links = text["options"]["step"]["readiness"]["description"]
            self.assertIn("{report}", links)
            for service in ("onvif", "tuya_local"):
                self.assertIn(f"(/config/integrations/integration/{service})", links)

    def test_self_contained_integration(self):
        manifest = json.loads((self.talk / "manifest.json").read_bytes())
        hacs = json.loads((ROOT / "hacs.json").read_bytes())
        self.assertEqual(hacs["name"], manifest["name"])
        self.assertEqual(manifest["domain"], COMPONENT.name)
        self.assertFalse(hacs.get("zip_release") or hacs.get("content_in_root"))
        self.assertTrue(manifest["codeowners"])
        self.assertTrue(manifest["documentation"].startswith("https://github.com/"))
        self.assertTrue(manifest["issue_tracker"].endswith("/issues"))
        self.assertTrue((self.talk / "brand/icon.png").is_file())
        self.assertEqual((self.talk / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
        for rel in guard._BLUEPRINTS:
            self.assertEqual((self.talk / "bundled/blueprints" / rel).read_bytes(),
                             (ROOT / "blueprints" / rel).read_bytes())
        for profile in (self.rv.name, self.vrc.name):
            self.assertEqual((self.talk / "profiles" / profile).read_bytes(),
                             (ROOT / "profiles" / profile).read_bytes())

    def test_pip_license_in_marketplace(self):
        notice = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Copyright (c)", notice)
        pip = (self.talk / "ramili-pip.js").read_text(encoding="utf-8")
        self.assertTrue(pip.startswith("/*\n" + notice + "*/\n"))

    def test_preview_confirmation_and_repeat(self):
        state, names = guard.prepare(self.root)
        self.assertEqual(state, "prepare")
        self.assertEqual(len(names.splitlines()), 6)
        self.assertFalse(self.rv.exists() or self.vrc.exists() or (self.root / "blueprints").exists())
        self.assertEqual(guard.prepare(self.root, True), ("ready", ""))
        files = [self.rv, self.vrc, *(self.root / "blueprints" / k for k in guard._BLUEPRINTS)]
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in files}
        self.assertEqual(guard.prepare(self.root, True), ("ready", ""))
        self.assertEqual({p: (p.read_bytes(), p.stat().st_mtime_ns) for p in files}, before)
        files[-1].unlink()
        self.assertEqual(len(guard.prepare(self.root)[1].splitlines()), 1)
        self.assertEqual(guard.prepare(self.root, True), ("ready", ""))
        self.assertEqual(files[-1].read_bytes(), before[files[-1]][0])

    def test_missing_dependency_and_partial_download(self):
        (self.tuya / "manifest.json").unlink()
        self.assertEqual(guard.prepare(self.root, True)[0], "integration")
        (self.tuya / "manifest.json").write_text('{"domain":"tuya_local"}')
        (self.talk / "bundled/blueprints" / guard._BLUEPRINTS[-1]).unlink()
        self.assertEqual(guard.prepare(self.root, True)[0], "reference")
        self.assertFalse(self.rv.exists() or self.vrc.exists())

    def test_keep_local_edits_even_between_preview_and_save(self):
        self.assertEqual(guard.prepare(self.root)[0], "prepare")
        bp = self.root / "blueprints" / guard._BLUEPRINTS[-1]
        bp.parent.mkdir(parents=True)
        bp.write_bytes(b"custom")
        self.assertEqual(guard.prepare(self.root, True)[0], "conflict")
        self.assertEqual(bp.read_bytes(), b"custom")
        self.assertFalse(self.rv.exists() or self.vrc.exists())
        bp.unlink()
        self.vrc.write_bytes(b"custom")
        self.assertEqual(guard.prepare(self.root, True)[0], "conflict")
        self.assertEqual(self.vrc.read_bytes(), b"custom")
        self.assertFalse(self.rv.exists())

    def test_refuse_redirected_blueprint_folder(self):
        try:
            (self.root / "blueprints").symlink_to(self.devices, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("No support for symlinks")
        self.assertEqual(guard.prepare(self.root, True)[0], "access")
        self.assertEqual(list(self.devices.iterdir()), [])

    def test_manual_install_keeps_its_selected_files(self):
        for subdir in ["brand", "bundled"]:
            shutil.rmtree(self.talk / subdir)
        self.assertEqual(guard.prepare(self.root), ("manual", ""))
        self.assertFalse(self.rv.exists() or self.vrc.exists())
