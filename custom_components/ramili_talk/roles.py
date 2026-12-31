"""Match profile roles by Tuya Local registry suffix, never by a user-visible name."""

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.helpers import entity_registry as er

from .settings import profile_suffix
from .video_binding import video_row

# Stable suffixes from the two profiles in this repository.
ROLES = {
    "temperature": ("sensor", "-sensor_temperature"),
    "humidity": ("sensor", "-sensor_humidity"),
    "lullaby": ("switch", "-switch_kolybelnaia"),
    "melody": ("select", "-select_melodiia"),
    "repeat": ("select", "-select_rezhim_kolybelnoi"),
    "volume": ("number", "-number_volume"),
    "nightlight": ("light", "-light_nightlight"),
    "night_vision": ("select", "-select_night_vision"),
    "indicator": ("light", "-light_indicator"),
    "timestamp": ("switch", "-switch_metka_vremeni"),
    "crying": ("switch", "-switch_obnaruzhenie_placha"),
    "sound": ("switch", "-switch_obnaruzhenie_zvuka"),
    "sound_sensitivity": ("select", "-select_chuvstvitelnost_k_zvuku"),
    "motion": ("switch", "-switch_motion_detection"),
    "motion_sensitivity": ("select", "-select_motion_sensitivity"),
    "person_filter": ("switch", "-switch_filtr_po_cheloveku"),
    "tracking": ("switch", "-switch_slezhenie_za_dvizheniem"),
    "onvif": ("binary_sensor", "-binary_sensor_onvif_vkliuchen"),
    "sd_status": ("sensor", "-sensor_sd_status"),
    "battery": ("sensor", "-sensor_battery"),
    "powered": ("binary_sensor", "-binary_sensor_vneshnee_pitanie"),
    "threshold": ("number", "-number_porog_razriada"),
    "ptz_stop": ("button", "-button_ptz_stop"),
    "privacy": ("switch", "-switch_privatnyi_rezhim"),
}


# Keep the four movement buttons server-side. The names come from the
# Tuya Local profile's unique IDs, independent of HA entity renames.
PTZ_ROLES = {
    "UP": ("button", "-button_ptz_vverkh"),
    "RIGHT": ("button", "-button_ptz_vpravo"),
    "DOWN": ("button", "-button_ptz_vniz"),
    "LEFT": ("button", "-button_ptz_vlevo"),
    "STOP": ROLES["ptz_stop"],
    "privacy": ROLES["privacy"],
}


def ptz_entities(hass, record, access):
    """Require a complete, permitted pad on the already resolved Tuya device."""
    registry = er.async_get(hass)
    speaker = registry.async_get(record["volume"])
    camera = video_row(hass, record)
    entry = hass.config_entries.async_get_entry(record["entry"])
    if (not speaker or not speaker.device_id or not entry or not entry.unique_id
            or not camera or not access(camera.entity_id, POLICY_READ)
            or not access(camera.entity_id, POLICY_CONTROL)):
        return None
    result = {}
    for key, (domain, suffix) in PTZ_ROLES.items():
        uid = entry.unique_id + profile_suffix(record, suffix)
        eid = registry.async_get_entity_id(domain, "tuya_local", uid)
        item = registry.async_get(eid) if eid else None
        if (not item or item.disabled_by or item.platform != "tuya_local"
                or item.unique_id != uid or item.config_entry_id != entry.entry_id
                or item.device_id != speaker.device_id or eid in result.values()
                or not access(eid, POLICY_READ) or not access(eid, POLICY_CONTROL)):
            return None
        result[key] = eid
    return result


def dashboard_entities(hass, record, access, *, monitor_only=False):
    """Only return permitted siblings of this exact speaker. No device credentials."""
    registry = er.async_get(hass)
    speaker = registry.async_get(record["volume"])
    camera = video_row(hass, record)
    result = {}
    if not speaker:
        return result
    if not monitor_only:
        if not camera or not access(camera.entity_id, POLICY_READ):
            return result
        result["camera"] = camera.entity_id
    entry = hass.config_entries.async_get_entry(record["entry"])
    if not entry or not entry.unique_id:
        return {}
    for key, (domain, suffix) in ROLES.items():
        eid = registry.async_get_entity_id(domain, "tuya_local", entry.unique_id + profile_suffix(record, suffix))
        policy = POLICY_READ if domain in ("sensor", "binary_sensor") else POLICY_CONTROL
        if not eid or not access(eid, POLICY_READ) or not access(eid, policy):
            continue
        item = registry.async_get(eid)
        if (item and not item.disabled_by and item.config_entry_id == entry.entry_id
                and item.device_id == speaker.device_id):
            result[key] = eid
    return result


def matching_ptz_scripts(hass, stop, access):
    """Allow only pads that explicitly reference this camera's STOP button."""
    from homeassistant.components import script

    if not stop:
        return []
    # The shipped blueprint targets stop_button directly. It also checks
    # every arrow and the privacy switch against the button's device at run time.
    return [
        entity for entity in script.scripts_with_blueprint(hass, "ramili/ptz_pad.yaml")
        if access(entity, POLICY_READ) and access(entity, POLICY_CONTROL)
        and stop in script.entities_in_script(hass, entity)
    ]
