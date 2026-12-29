"""Check profile recovery in a disposable Marketplace installation."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).resolve().parents[1]

spec = spec_from_file_location(
    "profile_guard", ROOT / "custom_components/ramili_talk/profile_guard.py"
)
guard = module_from_spec(spec)
spec.loader.exec_module(guard)


class Marketplace(unittest.IsolatedAsyncioTestCase):
    async def test_wait_for_slow_install_after_final_progress(self):
        repo = SimpleNamespace(installing=True)
        repos = SimpleNamespace(get_by_full_name=lambda name:
                                repo if name == "make-all/tuya-local" else None)
        item = SimpleNamespace(runtime_data=SimpleNamespace(repositories=repos))
        hass = SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda _: [item]))

        async def finish():
            repo.installing = False

        repo.async_wait_for_install = AsyncMock(side_effect=finish)
        self.assertTrue(await guard._ready(hass))
        self.assertTrue(await guard._ready(hass))
        repo.async_wait_for_install.assert_awaited_once()
        repo.installing = True
        repo.async_wait_for_install.side_effect = TimeoutError
        with self.assertLogs("profile_guard", level="WARNING"):
            self.assertFalse(await guard._ready(hass))


class Recovery(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        components = self.root / "custom_components"
        component = components / "ramili_talk"
        shutil.copytree(ROOT / "custom_components" / "ramili_talk", component)
        self.ref = component / "profiles"
        self.dest = components / "tuya_local/devices"
        self.dest.mkdir(parents=True)
        self.manifest = self.dest.parent / "manifest.json"
        self.manifest.write_text('{"domain":"tuya_local"}')
        self.assertEqual(guard.prepare(self.root, install=True), ("ready", ""))
        self.rv = self.dest / "ramili_rv100.yaml"
        self.vrc = self.dest / "ramili_vrc400.yaml"

    def test_release_checksums_and_idempotence(self):
        for file in (self.rv, self.vrc):
            file.unlink()
        self.assertEqual(guard.restore(self.root, ["RV100", "VRC400"]),
                         {"RV100": "restored", "VRC400": "restored"})
        for file in (self.rv, self.vrc):
            self.assertEqual(file.read_bytes(), (ROOT / "profiles" / file.name).read_bytes())
        with patch.object(guard, "_publish", side_effect=AssertionError):
            self.assertEqual(guard.restore(self.root, ["RV100", "VRC400"]),
                             {"RV100": "ok", "VRC400": "ok"})

    def test_only_selected_model(self):
        for file in (self.rv, self.vrc):
            file.unlink()
        unrelated = self.dest / "unrelated.yaml"
        unrelated.write_bytes(b"untouched")
        self.assertEqual(guard.restore(self.root, ["RV100", "OTHER", "../other"]),
                         {"RV100": "restored"})
        self.assertFalse(self.vrc.exists())
        self.assertEqual(unrelated.read_bytes(), b"untouched")
        self.assertEqual(set(self.dest.iterdir()), {self.rv, unrelated})

    def test_never_replace_modified_or_empty_file(self):
        for data in (b"new vendor version", b""):
            self.rv.write_bytes(data)
            self.vrc.unlink()
            result = guard.restore(self.root, ["RV100", "VRC400"])
            self.assertEqual(result, {"RV100": "conflict", "VRC400": "restored"})
            self.assertEqual(self.rv.read_bytes(), data)

    def test_missing_damaged_or_swapped_reference(self):
        self.rv.unlink()
        source = self.ref / self.rv.name
        source.unlink()
        for data in (None, b"", b"corrupt", self.vrc.read_bytes(), b"x" * 140000):
            if data is not None:
                source.write_bytes(data)
            self.assertEqual(guard.restore(self.root, ["RV100"]), {"RV100": "reference"})
            self.assertFalse(self.rv.exists())

    def test_windows_checkout_line_endings(self):
        self.rv.unlink()
        source = self.ref / self.rv.name
        source.write_bytes(source.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        self.assertEqual(guard.restore(self.root, ["RV100"]), {"RV100": "restored"})

    def test_missing_or_unrelated_integration(self):
        self.rv.unlink()
        for data in ("{}", "[]", "bad", '{"domain":"other"}', None):
            if data is None:
                self.manifest.unlink()
            else:
                self.manifest.write_text(data)
            self.assertEqual(guard.restore(self.root, ["RV100"]), {"RV100": "integration"})
            self.assertFalse(self.rv.exists())
        self.manifest.write_text('{"domain":"tuya_local"}')
        self.vrc.unlink()
        self.dest.rmdir()
        self.assertEqual(guard.restore(self.root, ["RV100"]), {"RV100": "integration"})
        self.assertFalse(self.dest.exists())

    def test_linked_source_target_and_directory(self):
        self.rv.unlink()
        try:
            self.rv.symlink_to(self.root / "missing")
        except (NotImplementedError, OSError):
            self.skipTest("Symlinks not available")
        self.assertEqual(guard.restore(self.root, ["RV100"]), {"RV100": "access"})
        self.assertFalse((self.root / "missing").exists())
        self.rv.unlink()
        ref = self.ref / self.rv.name
        ref.unlink()
        ref.symlink_to(ROOT / "profiles" / self.rv.name)
        self.assertEqual(guard.restore(self.root, ["RV100"]), {"RV100": "reference"})
        moved = self.root / "other"
        self.dest.rename(moved)
        self.dest.symlink_to(moved, target_is_directory=True)
        self.assertEqual(guard.restore(self.root, ["VRC400"]), {"VRC400": "integration"})

    def test_concurrent_file_wins_and_temporary_files_removed(self):
        self.rv.unlink()

        def create_during_publish(_, dest):
            dest.write_bytes(b"created elsewhere")
            raise FileExistsError

        with patch.object(guard.os, "link", side_effect=create_during_publish):
            self.assertEqual(guard.restore(self.root, ["RV100"]), {"RV100": "conflict"})
        self.assertEqual(self.rv.read_bytes(), b"created elsewhere")
        self.assertEqual(set(self.dest.iterdir()), {self.rv, self.vrc})

    def test_failed_publication_leaves_no_partial_file(self):
        self.rv.unlink()
        with patch.object(guard.os, "link", side_effect=PermissionError):
            self.assertEqual(guard.restore(self.root, ["RV100"]), {"RV100": "access"})
        self.assertEqual(list(self.dest.iterdir()), [self.vrc])

    def test_only_linked_enabled_tuya_entries(self):
        local = SimpleNamespace(domain="tuya_local", disabled_by=None,
                                data={"type": "ramili_rv100"}, options={})
        registry = {"camera_a": local}
        hass = SimpleNamespace(config_entries=SimpleNamespace(async_get_entry=registry.get))
        entry = SimpleNamespace(data={"cameras": {
            "RV100": {"entry": "camera_a"}, "VRC400": {"entry": "removed"}}})
        self.assertEqual(guard._linked(hass, entry), {"RV100": local})
        for change in ({"domain": "other"}, {"disabled_by": "user"},
                       {"data": {"type": "ramili_vrc400"}},
                       {"options": {"type": "other"}}):
            with patch.multiple(local, **change):
                self.assertEqual(guard._linked(hass, entry), {})
