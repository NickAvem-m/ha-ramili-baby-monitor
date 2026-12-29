"""Resolve paired ONVIF and Tuya Local registry entries without copying credentials."""

from homeassistant.helpers import entity_registry as er

from .camera_slots import MODELS, model_for, valid_slot

# Marketplace, config entries and stored pairings all depend on the original domain.
DOMAIN = "ramili_talk"


def integration_title(hass):
    """Use a localized default for the single configuration entry."""
    return "Видеоняни Ramili" if hass.config.language == "ru" else "Ramili Baby Monitor"


_MUSIC = {
    "play": ("switch", "kolybelnaia"),
    "mode": ("select", "rezhim_kolybelnoi"),
    "melody": ("select", "melodiia"),
}


def _lookup(hass, entity, domain, platform):
    item = er.async_get(hass).async_get(entity)
    if (item is None or item.disabled_by or item.platform != platform
            or not item.entity_id.startswith(domain + ".") or not item.config_entry_id):
        raise ValueError("wrong_device")
    entry = hass.config_entries.async_get_entry(item.config_entry_id)
    if not entry or entry.disabled_by or entry.domain != platform:
        raise ValueError("wrong_device")
    return item, entry


def _resolve(hass, model, camera, volume):
    video, onvif = _lookup(hass, camera, "camera", "onvif")
    speaker, local = _lookup(hass, volume, "number", "tuya_local")
    cfg = {**local.data, **local.options}
    if (not local.unique_id or cfg.get("device_id") != local.unique_id
            or speaker.unique_id != local.unique_id + "-number_volume"
            or cfg.get("type") != "ramili_" + model_for(model).lower()):
        raise ValueError("wrong_profile")
    if str(cfg.get("protocol_version")) != "3.5":
        raise ValueError("invalid_protocol")
    # Never direct speech to a different LAN address than the selected video.
    video_host = onvif.options.get("host", onvif.data.get("host"))
    if not video_host or cfg.get("host") != video_host:
        raise ValueError("wrong_device")
    return video, speaker, local, cfg


def make_config(hass, user_input):
    """Persist only HA registry references. They survive changes to entity IDs."""
    cameras, seen = {}, set()
    slots = dict.fromkeys(k.rpartition("_")[0].upper() for k in user_input
                          if k.endswith(("_camera", "_volume")))
    for model in slots:
        if not valid_slot(model):
            raise ValueError("wrong_profile")
        prefix = model.lower()
        camera = user_input.get(prefix + "_camera")
        volume = user_input.get(prefix + "_volume")
        if not (camera or volume):
            continue
        if not (camera and volume):
            raise ValueError("incomplete_pair")
        video, speaker, local, cfg = _resolve(hass, model, camera, volume)
        # An ONVIF camera can expose several profiles. Only one video may
        # own a physical speaker, even if a different stream was selected.
        identities = {("host", cfg["host"]), ("device", local.unique_id),
                      ("onvif", video.config_entry_id)}
        if not seen.isdisjoint(identities):
            raise ValueError("duplicate_device")
        seen.update(identities)
        cameras[model] = {"camera": video.id, "volume": speaker.id, "entry": local.entry_id}
    if not cameras:
        raise ValueError("no_cameras")
    return {"cameras": cameras}


def form_values(hass, data):
    values = {}
    registry = er.async_get(hass)
    for model, record in data.get("cameras", {}).items():
        for key in ("camera", "volume"):
            if item := registry.async_get(record[key]):
                values[model.lower() + "_" + key] = item.entity_id
    return values


def resolve(hass, model, record):
    """Check the association again immediately before use."""
    video, speaker, local, cfg = _resolve(hass, model, record["camera"], record["volume"])
    if local.entry_id != record["entry"]:
        raise ValueError("wrong_device")
    entities = {"camera": video.entity_id, "volume": speaker.entity_id}
    registry = er.async_get(hass)
    for key, (domain, name) in _MUSIC.items():
        uid = f"{local.unique_id}-{domain}_{name}"
        eid = registry.async_get_entity_id(domain, "tuya_local", uid)
        if not eid:
            continue
        item = registry.async_get(eid)
        if (item and not item.disabled_by and item.config_entry_id == local.entry_id
                and item.device_id == speaker.device_id):
            entities[key] = eid
    return entities, local, cfg


def suggestions(hass, cameras, editing=None):
    """Offer verified, unassigned video/speaker pairs. Never expose network details."""
    registry = er.async_get(hass)
    used = [record for slot, record in cameras.items() if slot != editing]
    taken_local = {record["entry"] for record in used}
    taken_video = {video.config_entry_id for record in used
                   if (video := registry.async_get(record["camera"]))}
    videos = [
        item for item in registry.entities.values()
        if item.platform == "onvif" and item.entity_id.startswith("camera.")
        and item.config_entry_id not in taken_video and not item.disabled_by
    ]
    profiles = {"ramili_" + m.lower(): m for m in MODELS}
    found = {}
    for local in hass.config_entries.async_entries("tuya_local"):
        if local.disabled_by or not local.unique_id or local.entry_id in taken_local:
            continue
        model = profiles.get(local.options.get("type", local.data.get("type")))
        if not model or (editing and model_for(editing) != model):
            continue
        volume = registry.async_get_entity_id(
            "number", "tuya_local", local.unique_id + "-number_volume"
        )
        if not volume:
            continue
        for video in videos:
            try:
                _, speaker, resolved, _ = _resolve(hass, model, video.entity_id, volume)
            except ValueError:
                continue
            if resolved.entry_id != local.entry_id:
                continue
            # A registration change must invalidate the form, not redirect the speaker.
            key = f"{model}:{video.id}:{speaker.id}:{local.entry_id}"
            found[key] = {"model": model, "camera": video.entity_id, "volume": volume}
    return found
