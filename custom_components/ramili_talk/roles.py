"""Match profile roles by Tuya Local registry suffix, never by a user-visible name."""

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.helpers import entity_registry as er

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


def dashboard_entities(hass, record, access):
    """Only return permitted siblings of this exact speaker. No device credentials."""
    registry = er.async_get(hass)
    speaker = registry.async_get(record["volume"])
    camera = registry.async_get(record["camera"])
    result = {}
    if not speaker or not camera or not access(camera.entity_id, POLICY_READ):
        return result
    result["camera"] = camera.entity_id
    entry = hass.config_entries.async_get_entry(record["entry"])
    if not entry or not entry.unique_id:
        return {}
    for key, (domain, suffix) in ROLES.items():
        eid = registry.async_get_entity_id(domain, "tuya_local", entry.unique_id + suffix)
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
