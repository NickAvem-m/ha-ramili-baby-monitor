"""Serve only the frontend modules. No settings, profiles, credentials or media."""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig

FILES = ("ramili-talk.js", "ramili-ptz.js", "ramili-pip.js", "panel.js")
VERSION = "0.1.0"


async def register_file(hass):
    await hass.http.async_register_static_paths([
        StaticPathConfig(f"/ramili_talk/{name}", str(Path(__file__).with_name(name)), False)
        for name in FILES
    ])


def attach(hass, entry):
    for name in FILES:
        url = f"/ramili_talk/{name}?v={VERSION}"
        add_extra_js_url(hass, url)
        entry.async_on_unload(lambda path=url: remove_extra_js_url(hass, path))
