"""Check the frontend payload with no Home Assistant instance or network."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch


ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "ramili_talk"
MODULES = {"ramili-talk.js", "ramili-ptz.js", "ramili-pip.js", "panel.js", "video-source.js"}


class Frontend(unittest.IsolatedAsyncioTestCase):
    def test_standalone_files_match_component(self):
        for name in ("ramili-ptz.js", "ramili-pip.js"):
            bundled, standalone = COMPONENT / name, ROOT / "www" / name
            self.assertFalse(bundled.is_symlink() or standalone.is_symlink())
            self.assertEqual(bundled.read_bytes(), standalone.read_bytes())

    async def test_only_public_modules_registered_and_removed_on_unload(self):
        urls, cleanup = [], []
        entry = SimpleNamespace(async_on_unload=cleanup.append)
        register = AsyncMock()
        hass = SimpleNamespace(
            http=SimpleNamespace(async_register_static_paths=register), data={},
            async_add_executor_job=AsyncMock(side_effect=lambda fn, *args: fn(*args)),
        )
        stubs = {
            "homeassistant.components.frontend": SimpleNamespace(
                add_extra_js_url=lambda _, url: urls.append(url),
                remove_extra_js_url=lambda _, url: urls.remove(url),
            ),
            "homeassistant.components.http": SimpleNamespace(
                StaticPathConfig=lambda url, filename, cache: (url, filename, cache)
            ),
        }
        spec = spec_from_file_location("ramili_frontend", COMPONENT / "frontend.py")
        mod = module_from_spec(spec)
        with patch.dict(sys.modules, stubs):
            spec.loader.exec_module(mod)
        await mod.register_file(hass)
        register.assert_awaited_once()
        version = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))["version"]
        paths = {f"/ramili_talk/{name}": COMPONENT / name for name in MODULES}
        editor = {f"/ramili_talk/{name}": COMPONENT / name for name in (
            "matrix.js", "matrix-icons.js", "matrix.css", "rv.svg", "vrc.svg", "dream.svg",
            "settings.js", "settings-fields.js", "settings.css", "translations/ru.json", "translations/en.json"
        )}
        icons = {}
        for kind in ("battery", "cry", "motion", "ring", "sound"):
            path = COMPONENT / "icons" / f"{kind}.png"
            self.assertTrue(path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            icons[f"/ramili_talk/icons/{kind}.png"] = path
        self.assertCountEqual(
            register.await_args.args[0],
            [(url, str(path), False) for url, path in (paths | editor | icons).items()],
        )
        self.assertTrue(all(path.is_file() for path in (paths | editor).values()))
        build = mod._panel_build(COMPONENT)
        self.assertRegex(build, r"^[0-9a-f]{16}$")
        read = Path.read_bytes
        for changed in ("matrix.js", "ramili-talk.js", "ramili-pip.js"):
            with patch.object(Path, "read_bytes", lambda path: read(path) + (b" " if path.name == changed else b"")):
                self.assertNotEqual(build, mod._panel_build(COMPONENT))
        for _ in range(2):
            mod.attach(hass, entry)
            updated = ("/video-source.js", "/panel.js", "/ramili-pip.js", "/ramili-talk.js")
            self.assertCountEqual(urls, [
                f"{url}?v={version}" + (f"&ui={build}" if url.endswith(updated) else "") for url in paths
            ])
            while cleanup:
                cleanup.pop()()
            self.assertEqual(urls, [])
