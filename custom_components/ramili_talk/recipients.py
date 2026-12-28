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


def _destination(phone, selected, registry, states):
    """Match the saved registry identities again immediately before delivery."""
    if not selected or selected == OFF:
        return None
    if selected == HOME:
        owner = person(registry, phone["owner"])
        if not owner or not states.is_state(owner.entity_id, "home"):
            return None
    elif selected not in (ALL, "Только " + phone["label"]):
        return None
    row = mobile(registry, phone["phone"], phone["entry"])
    if not row:
        return None
    state = states.get(row.entity_id)
    # A notify entity legitimately has "unknown" before its first message.
    if state is None or state.state == "unavailable":
        return None
    return row.entity_id


def _selected(phones, selected, registry, states):
    seen = set()
    for phone in phones:
        target = _destination(phone, selected, registry, states)
        if target and target not in seen:
            seen.add(target)
            yield phone, target


def destinations(phones, selected, registry, states):
    """Return each active notify entity once."""
    for _, target in _selected(phones, selected, registry, states):
        yield target


def _voice_route(hass, registry, phone):
    """Resolve one live Android Companion registration. Never infer it from a label."""
    if not _destination(phone, ALL, registry, hass.states):
        return None
    entry = hass.config_entries.async_get_entry(phone["entry"])
    if (not entry or entry.domain != "mobile_app" or entry.disabled_by
            or entry.state.value != "loaded"
            or str(entry.data.get("os_name")).lower() != "android"):
        return None
    app = hass.data.get("mobile_app", {})
    notifier = app.get("notify")
    entries = app.get("config_entries", {})
    hook = entry.data.get("webhook_id")
    name = entry.data.get("device_name")
    row = mobile(registry, phone["phone"], phone["entry"])
    if (not notifier or not hook or not name or entries.get(hook) is not entry
            or not row or not row.unique_id or row.unique_id != entry.data.get("device_id")):
        return None

    # Mobile App registers names using Core's slugify. A duplicate can silently
    # replace the earlier phone in the per-device actions, so fail closed.
    from homeassistant.util import slugify

    action = slugify(f"mobile_app_{name}")
    if (not action.startswith("mobile_app_")
            or getattr(notifier, "registered_targets", {}).get(action) != hook
            or not hass.services.has_service("notify", action)):
        return None
    for other in entries.values():
        if other is not entry and slugify(f"mobile_app_{other.data.get('device_name', '')}") == action:
            return None
    return notifier, hook


def can_speak(hass, registry, phone: dict) -> bool:
    """Check voice availability without returning any transport credentials."""
    return _voice_route(hass, registry, phone) is not None


async def _notify(hass, target, title, message):
    try:
        async with asyncio.timeout(15):
            await hass.services.async_call(
                "notify", "send_message", {"title": title, "message": message},
                target={"entity_id": target}, blocking=True,
            )
    except Exception:
        _LOGGER.warning("Ramili notification failed on one selected phone")
        return False
    return True


async def _speak(hass, registry, phone, stream, text):
    if stream not in ("music_stream", "alarm_stream"):
        return False
    try:
        route = _voice_route(hass, registry, phone)
        if not route:
            return False
        notifier, hook = route
        data = {"tts_text": text, "ttl": 0, "priority": "high"}
        if stream == "alarm_stream":
            data["media_stream"] = stream
        # The notify entity only supports title and message. Use Mobile App's
        # single-target transport directly. Never put its private target into
        # the service bus, a trace or options. No empty-target fallback.
        async with asyncio.timeout(15):
            await notifier.async_send_message(message="TTS", target=[hook], data=data)
    except Exception:
        _LOGGER.warning("Ramili speech failed on one selected phone")
        return False
    return True


async def send_test(hass, registry, phone: dict, kind: str, stream: str) -> bool:
    """Test one explicitly chosen phone, regardless of the live delivery mode."""
    target = _destination(phone, ALL, registry, hass.states)
    if not target:
        return False
    english = hass.config.language == "en"
    if kind == "notification":
        title = "Ramili Talk · Test" if english else "Ramili Talk · Тест"
        message = "Test notification." if english else "Проверка уведомлений."
        return await _notify(hass, target, title, message)
    if kind == "voice":
        text = "Ramili. Voice test." if english else "Рамили. Проверка голоса."
        return await _speak(hass, registry, phone, stream, text)
    return False


async def push(hass, registry, prefs, selection, kind, title, message):
    """Always keep the ordinary notification independent of optional speech."""
    if kind not in EVENTS or kind not in prefs.get("kinds", ()):
        return

    async def send(phone, target):
        if _destination(phone, selection(), registry, hass.states) != target:
            return
        await _notify(hass, target, title, message)
        if (kind in prefs.get("voice_kinds", ())
                and _destination(phone, selection(), registry, hass.states) == target):
            model = title.rpartition(" · ")[2]
            text = f"Видеоняня {model}. {message}"
            if hass.config.language == "en":
                text = f"{model}. {EVENTS[kind][1]}."
            await _speak(hass, registry, phone, prefs.get("voice_stream", "music_stream"), text)

    await asyncio.gather(*(send(phone, target) for phone, target in _selected(
        prefs["phones"], selection(), registry, hass.states
    )))
