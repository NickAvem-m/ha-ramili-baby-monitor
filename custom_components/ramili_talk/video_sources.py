"""Follow verified ONVIF profiles without changing camera or notification settings."""

from time import time

from homeassistant.core import async_noop, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store

from .repairs import sync_video_repairs
from .settings import DOMAIN
from .video_binding import bind_record, disabled_video_row, is_automatic, video_row

SOURCE_CHANGED = f"{DOMAIN}_video_source_changed"


def video_store(hass, entry):
    return Store(hass, 1, f"{DOMAIN}.video.{entry.entry_id}", private=True, atomic_writes=True)


async def setup_sources(hass, entry, manager):
    """Remember identity separately. A source change must never reset a user's rules."""
    store = video_store(hass, entry)
    loaded = await store.async_load() or {}
    saved = {}
    registry = er.async_get(hass)
    for slot, pair in manager.cameras.items():
        row = loaded.get(slot) if isinstance(loaded, dict) else None
        if isinstance(row, dict) and row.get("pair") == pair and is_automatic(row):
            saved[slot] = row
            manager.video_bindings[pair["camera"]] = row["video_binding"]

    signature = None
    had_issues = False
    subscriptions = {}
    tracked = set()
    stop_states = async_noop
    closed = False
    pending = None
    dirty = saved != loaded

    @callback
    def refresh():
        nonlocal pending, tracked, stop_states, dirty, signature, had_issues
        pending = None
        if closed or hass.is_stopping or not manager.available or entry.data["cameras"] != manager.cameras:
            return
        entries = set()
        new_ids = set()
        blocked = {}
        for slot, pair in manager.cameras.items():
            original = registry.async_get(pair["camera"])
            if slot not in saved:
                learned = bind_record(hass, pair)
                if is_automatic(learned):
                    pin = learned["video_binding"]
                    manager.video_bindings[pair["camera"]] = pin
                    saved[slot] = {"pair": dict(pair), "video_binding": pin, "last_id": pair["camera"]}
                    dirty = True
            item = saved.get(slot)
            if item:
                entries.add(item["video_binding"]["onvif_entry"])
            elif original and original.config_entry_id:
                entries.add(original.config_entry_id)
            current = video_row(hass, pair)
            if item and not current and (disabled := disabled_video_row(hass, slot, pair, for_notice=True)):
                blocked[slot] = disabled
            state = hass.states.get(current.entity_id) if current else None
            live = bool(state and state.state not in ("unknown", "unavailable", "off")
                        and not state.attributes.get("restored"))
            if item and live and current.id != item.get("last_id"):
                item.update(last_id=current.id, last_change=int(time()))
                dirty = True
            manager.video_status[slot] = {
                "automatic": item is not None,
                "last_change": item.get("last_change") if item else None,
            }
            new_ids.add((slot, current.entity_id if current else None, live, item is not None,
                         blocked[slot].id if slot in blocked else None))

        if blocked or had_issues or signature is None:
            sync_video_repairs(hass, entry, blocked)
            had_issues = bool(blocked)

        # Track all profiles of each paired ONVIF entry. New registry rows and
        # setup retries can arrive in either order, including after HA startup.
        camera_ids = set()
        for key in entries:
            onvif = hass.config_entries.async_get_entry(key)
            if not onvif or onvif.domain != "onvif":
                continue
            if key not in subscriptions:
                subscriptions[key] = onvif.async_on_state_change(schedule)
            camera_ids.update(r.entity_id for r in er.async_entries_for_config_entry(registry, key)
                              if r.platform == "onvif" and r.entity_id.startswith("camera."))
        if camera_ids != tracked:
            stop_states()
            tracked = camera_ids
            stop_states = (async_track_state_change_event(hass, camera_ids, schedule)
                           if camera_ids else async_noop)
        if dirty:
            dirty = False
            store.async_delay_save(lambda: {k: dict(v) for k, v in saved.items()}, 0)
        previous, signature = signature, new_ids
        if previous is not None and previous != new_ids:
            for listener in tuple(manager.video_listeners):
                listener()
            # Clients re-request their own permission-filtered map. No camera
            # identifiers, user information or hardware details on the bus.
            hass.bus.async_fire(SOURCE_CHANGED)

    @callback
    def schedule(_event=None):
        nonlocal pending
        if not closed and pending is None:
            pending = hass.loop.call_soon(refresh)

    @callback
    def registry_changed(event):
        if event.data.get("entity_id", "").startswith(("camera.", "number.")):
            schedule()

    @callback
    def stop():
        nonlocal closed
        closed = True
        if pending is not None:
            pending.cancel()
        stop_states()
        for unsubscribe in subscriptions.values():
            unsubscribe()
        if had_issues and not hass.is_stopping:
            sync_video_repairs(hass, entry, {})

    entry.async_on_unload(stop)
    entry.async_on_unload(hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, registry_changed))
    refresh()
    entry.async_on_unload(async_at_started(hass, schedule))
