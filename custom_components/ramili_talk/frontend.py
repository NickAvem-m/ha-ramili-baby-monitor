"""Serve only the frontend modules and five public notification icons."""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig

FILES = ("ramili-talk.js", "ramili-ptz.js", "ramili-pip.js", "panel.js")
ICONS = ("battery", "cry", "motion", "ring", "sound")
VERSION = "0.7.0"


async def register_file(hass):
    paths = [*FILES, *(f"icons/{name}.png" for name in ICONS)]
    await hass.http.async_register_static_paths([
        StaticPathConfig(f"/ramili_talk/{name}", str(Path(__file__).parent / name), False)
        for name in paths
    ])


def attach(hass, entry):
    for name in FILES:
        url = f"/ramili_talk/{name}?v={VERSION}"
        add_extra_js_url(hass, url)
        entry.async_on_unload(lambda path=url: remove_extra_js_url(hass, path))
