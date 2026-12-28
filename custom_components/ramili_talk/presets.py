"""Use only positions exposed by HA's selected ONVIF profile."""

import re

from homeassistant.helpers import entity_registry as er


def presets(hass, record):
    """Read the cached GetPresets response. Never guess a position or move to probe."""
    camera = er.async_get(hass).async_get(record["camera"])
    if (not camera or camera.disabled_by or camera.platform != "onvif"
            or not camera.config_entry_id or not hass.services.has_service("onvif", "ptz")):
        return []
    entry = hass.config_entries.async_get_entry(camera.config_entry_id)
    if not entry or entry.disabled_by or entry.domain != "onvif":
        return []
    device = getattr(entry, "runtime_data", None)
    if not getattr(getattr(device, "capabilities", None), "ptz", False):
        return []
    info = getattr(device, "info", None)
    identity = getattr(info, "mac", None) or getattr(info, "serial_number", None)
    if not identity:
        return []
    for profile in getattr(device, "profiles", None) or ():
        token = getattr(profile, "token", None)
        if not token or camera.unique_id != f"{identity}#{token}":
            continue
        saved = getattr(getattr(profile, "ptz", None), "presets", None)
        if not isinstance(saved, (list, tuple)):
            return []
        return list(dict.fromkeys(
            name for name in saved
            if isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9._:-]{1,64}", name)
        ))
    return []
