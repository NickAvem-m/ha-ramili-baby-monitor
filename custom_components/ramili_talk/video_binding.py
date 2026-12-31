"""Resolve the enrolled ONVIF profile using only Home Assistant's in-memory data."""

from hashlib import sha256
import re

from homeassistant.helpers import entity_registry as er


def binding_for(hass, record):
    """The original registry UUID stays in every user preference and timer."""
    if "video_binding" in record:
        return record["video_binding"]
    manager = getattr(hass, "data", {}).get("ramili_talk")
    return getattr(manager, "video_bindings", {}).get(record["camera"])


def is_automatic(record):
    """Validate the locally stored identity before using it."""
    pin = record.get("video_binding")
    return (isinstance(pin, dict)
            and all(isinstance(pin.get(k), str) and pin[k] for k in ("onvif_entry", "profile"))
            and isinstance(pin.get("serial_fingerprint"), str)
            and re.fullmatch("[0-9a-f]{64}", pin["serial_fingerprint"]) is not None)


def _enabled(row, onvif_entry):
    return (row and not row.disabled_by and row.config_entry_id == onvif_entry
            and row.platform == "onvif" and row.entity_id.startswith("camera."))


def _enrollment_entry(hass, record, onvif_entry):
    """Check the configured Tuya link before enrolling an ONVIF profile."""
    entry = hass.config_entries.async_get_entry(onvif_entry)
    local = hass.config_entries.async_get_entry(record["entry"])
    if (not entry or entry.disabled_by or entry.domain != "onvif"
            or not local or local.disabled_by or local.domain != "tuya_local"
            or not local.unique_id):
        return None
    host = entry.options.get("host", entry.data.get("host"))
    cfg = {**local.data, **local.options}
    speaker = er.async_get(hass).async_get(record["volume"])
    if (not host or cfg.get("host") != host or cfg.get("device_id") != local.unique_id
            or str(cfg.get("protocol_version")) != "3.5"
            or not speaker or speaker.id != record["volume"] or speaker.disabled_by
            or speaker.platform != "tuya_local" or speaker.config_entry_id != local.entry_id
            or speaker.unique_id != local.unique_id + "-number_volume"):
        return None
    return entry


def _ready(entry):
    """Ignore cached data left on an unloading or retrying ONVIF entry."""
    state = getattr(entry, "state", "loaded")
    return getattr(state, "value", state) == "loaded" and getattr(entry, "runtime_data", None) is not None


def _identity(entry, token):
    """Use the same MAC-or-serial and exact profile token as HA's ONVIF camera."""
    device = getattr(entry, "runtime_data", None)
    info = getattr(device, "info", None)
    serial = getattr(info, "serial_number", None)
    if (not isinstance(serial, str) or not serial.strip()
            or serial.strip().casefold() in ("unknown", "none", "null", "n/a", "default")
            or len(set(serial.strip())) < 2):
        return None
    # Manual entries can identify a camera by serial. Discovery may use a MAC.
    uid = getattr(entry, "unique_id", None)
    if (uid and uid != serial
            and not re.fullmatch(r"(?:[0-9a-fA-F]{2}[:-]?){5}[0-9a-fA-F]{2}", uid)):
        return None
    profiles = getattr(device, "profiles", None) or ()
    if sum(getattr(p, "token", None) == token for p in profiles) != 1:
        return None
    fingerprint = sha256(serial.encode()).hexdigest()
    identity = getattr(info, "mac", None) or serial
    return fingerprint, f"{identity}#{token}"


def bind_record(hass, record):
    """Learn a pin without modifying preferences or persisting a camera serial."""
    if binding_for(hass, record) is not None:
        return record
    camera = er.async_get(hass).async_get(record["camera"])
    if (not camera or camera.id != record["camera"] or not camera.config_entry_id
            or not _enabled(camera, camera.config_entry_id)):
        return record
    token = camera.unique_id.partition("#")[2]
    entry = _enrollment_entry(hass, record, camera.config_entry_id)
    if not token or not entry or not _ready(entry) or not (identity := _identity(entry, token)):
        return record
    # During migration a different MAC can already be active. Only the original
    # serial-based config entry ties that new identity to an offline registry row.
    fingerprint, active_uid = identity
    if (active_uid != camera.unique_id
            and entry.runtime_data.info.serial_number != getattr(entry, "unique_id", None)):
        return record
    return {**record, "video_binding": {
        "onvif_entry": entry.entry_id, "profile": token, "serial_fingerprint": fingerprint,
    }}


def _live(hass, row):
    state = hass.states.get(row.entity_id)
    return (state is not None and state.state not in ("unavailable", "unknown", "off")
            and not state.attributes.get("restored"))


def video_row(hass, record):
    """Return only the current, verified profile. Never scan by name or address."""
    registry = er.async_get(hass)
    original = registry.async_get(record["camera"])
    pin = binding_for(hass, record)
    if pin is None:
        return original
    if not is_automatic({"video_binding": pin}):
        return None
    key, profile = pin["onvif_entry"], pin["profile"]
    if original and (original.id != record["camera"] or not _enabled(original, key)
                     or original.unique_id.partition("#")[2] != profile):
        return None
    # Connectivity monitors need the video leg even if Tuya Local is down.
    # settings.resolve independently rechecks the full pair before control.
    entry = hass.config_entries.async_get_entry(key)
    if not entry or entry.domain != "onvif" or entry.disabled_by:
        return None
    # Keep an unavailable original as a placeholder while ONVIF is starting.
    # This preserves Tuya alert handling without selecting a stale, live stream.
    offline = original if original and not _live(hass, original) else None
    if not _ready(entry):
        return offline
    identity = _identity(entry, profile)
    if not identity or identity[0] != pin["serial_fingerprint"]:
        return None
    expected = identity[1]
    if original and original.unique_id == expected:
        return original
    # The registry index is unique per domain/platform/unique_id. A stale entity
    # may still be 'idle' during a reload, so availability alone is insufficient.
    eid = registry.async_get_entity_id("camera", "onvif", expected)
    row = registry.async_get(eid) if eid else None
    if not row:
        return offline
    if not _enabled(row, key) or row.unique_id != expected:
        return None
    return row if _live(hass, row) else offline
