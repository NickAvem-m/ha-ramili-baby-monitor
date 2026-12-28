"""Persist only stable registry references and user-assigned display labels."""

import asyncio
import logging

_LOGGER = logging.getLogger(__name__)

EVENTS = {
    "ring": ("Вызов кнопкой на камере", "Call button"),
    "motion": ("Движение", "Motion"),
    "cry": ("Плач", "Crying"),
    "sound": ("Звук", "Sound"),
    "battery": ("Низкий заряд VRC400", "Low battery on VRC400"),
}
OFF, HOME, ALL = "Выключено", "Только дома", "Все"
NO_OWNER = "none"


def choices(phones):
    return [OFF, HOME, ALL, *("Только " + phone["label"] for phone in phones)]


def check_label(value, others):
    label = " ".join(value.split())
    if not label or len(label) > 32:
        raise ValueError("invalid_label")
    if label.casefold() in {"дома", *(row["label"].casefold() for row in others)}:
        raise ValueError("duplicate_label")
    return label


def mobile(registry, ref, expected=None):
    """Reject other integrations, replaced phones and disabled notify entities."""
    row = registry.async_get(ref)
    if (row is None or row.id != ref or row.disabled_by or row.platform != "mobile_app"
            or not row.entity_id.startswith("notify.") or not row.config_entry_id
            or (expected is not None and row.config_entry_id != expected)):
        return None
    return row


def person(registry, ref):
    row = registry.async_get(ref) if ref else None
    if row and row.id == ref and not row.disabled_by and row.entity_id.startswith("person."):
        return row
    return None


def destinations(phones, selected, registry, states):
    """Match saved registry identities again for every message. Unknown means skip."""
    if not selected or selected == OFF:
        return
    seen = set()
    for phone in phones:
        if selected == HOME:
            owner = person(registry, phone["owner"])
            if not owner or not states.is_state(owner.entity_id, "home"):
                continue
        elif selected not in (ALL, "Только " + phone["label"]):
            continue
        row = mobile(registry, phone["phone"], phone["entry"])
        if not row or row.entity_id in seen:
            continue
        state = states.get(row.entity_id)
        # A notify entity legitimately has "unknown" before its first message.
        if state is None or state.state == "unavailable":
            continue
        seen.add(row.entity_id)
        yield row.entity_id


async def push(hass, registry, prefs, selection, kind, title, message):
    """Isolate delivery failures. Never send to a group or to an inferred target."""
    if kind not in EVENTS or kind not in prefs.get("kinds", ()):
        return

    async def send(target):
        if target not in destinations(prefs["phones"], selection(), registry, hass.states):
            return
        try:
            async with asyncio.timeout(15):
                await hass.services.async_call(
                    "notify", "send_message", {"title": title, "message": message},
                    target={"entity_id": target}, blocking=True,
                )
        except Exception:
            _LOGGER.warning("Ramili notification failed on one selected phone")

    selected = selection()
    await asyncio.gather(*(send(eid) for eid in destinations(
        prefs["phones"], selected, registry, hass.states
    )))
