"""Serve a fixed list of card assets. Load the admin editor only when opened."""

from hashlib import sha256
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig

FILES = ("ramili-talk.js", "ramili-ptz.js", "ramili-pip.js", "panel.js", "video-source.js")
VERSIONED = ("video-source.js", "panel.js", "ramili-talk.js", "ramili-pip.js")
EDITOR = ("matrix.js", "matrix-icons.js", "matrix.css", "rv.svg", "vrc.svg", "dream.svg",
            "settings.js", "settings-fields.js", "settings.css", "translations/ru.json", "translations/en.json")
ICONS = ("battery", "cry", "motion", "ring", "sound")
VERSION = "0.13.0"


_PANEL_BUILD = "ramili_talk.panel_build"


def _panel_build(folder):
    """Include lazy imports and translations even for a same-version home build."""
    digest = sha256()
    for name in (*VERSIONED, *EDITOR):
        digest.update(name.encode())
        digest.update((folder / name).read_bytes())
    return digest.hexdigest()[:16]


async def register_file(hass):
    hass.data[_PANEL_BUILD] = await hass.async_add_executor_job(_panel_build, Path(__file__).parent)
    paths = [*FILES, *EDITOR, *(f"icons/{name}.png" for name in ICONS)]
    await hass.http.async_register_static_paths([
        StaticPathConfig(f"/ramili_talk/{name}", str(Path(__file__).parent / name), False)
        for name in paths
    ])


def attach(hass, entry):
    for name in FILES:
        url = f"/ramili_talk/{name}?v={VERSION}"
        if name in VERSIONED:
            url += f"&ui={hass.data[_PANEL_BUILD]}"
        add_extra_js_url(hass, url)
        entry.async_on_unload(lambda path=url: remove_extra_js_url(hass, path))
