"""Route mobile notifications and optional speech to verified recipients."""

import asyncio
import logging
import re
from uuid import uuid4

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

# Per-event Android icons are also served by the integration for the large image.
_ICONS = {
    "ring": ("mdi:phone-ring", "#00A279"),
    "motion": ("mdi:motion-sensor", "#00988E"),
    "cry": ("mdi:baby-face-outline", "#DD416C"),
    "sound": ("mdi:volume-high", "#127DCE"),
    "battery": ("mdi:battery-alert", "#E34038"),
}
_MESSAGES = {
    "ring": ("Нажата кнопка вызова", "Call button pressed"),
    "motion": ("Обнаружено движение", "Motion detected"),
    "cry": ("Обнаружен плач", "Crying detected"),
    "sound": ("Обнаружен звук", "Sound detected"),
}

_DASHBOARD = re.compile(r"/([A-Za-z0-9][A-Za-z0-9_-]{0,63})/[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
_DEFAULT_PATH = "/lovelace/0"


def clean_path(value: str) -> str:
    """Only allow local dashboard/view paths. The notification adds its own query."""
    if value == "":
        return _DEFAULT_PATH
    path = _DASHBOARD.fullmatch(value) if isinstance(value, str) else None
    if not path:
        raise ValueError("invalid_path")
    dashboard = path[1].lower()
    if dashboard == "developer-tools" or (dashboard not in ("lovelace", "home") and "-" not in dashboard):
        raise ValueError("invalid_path")
    return value


def clean_name(value: str) -> str:
    """Keep display and spoken names plain. An empty name uses the model."""
    if not isinstance(value, str) or len(value) > 40 or any(
        not (c.isalpha() or c.isdecimal() or c in " -") for c in value
    ):
        raise ValueError("invalid_name")
    name = " ".join(value.split())
    if name and not any(c.isalnum() for c in name):
        raise ValueError("invalid_name")
    return name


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


def _android_route(hass, registry, phone):
    """Keep normal notifications available if the optional Mobile App API changes."""
    try:
        return _resolve_android(hass, registry, phone)
    except (AttributeError, ImportError, KeyError, TypeError, ValueError):
        return None


def _resolve_android(hass, registry, phone):
    """Resolve one live Android Companion registration. Never infer it from a label."""
    if not hass.data.get("mobile_app") or not _destination(phone, ALL, registry, hass.states):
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
    if (not callable(getattr(notifier, "async_send_message", None))
            or not hook or not name or entries.get(hook) is not entry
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
    return _android_route(hass, registry, phone) is not None


async def _notify(hass, target, title, message, *, route=None, data=None):
    try:
        async with asyncio.timeout(15):
            if route:
                notifier, hook = route
                await notifier.async_send_message(
                    title=title, message=message, target=[hook], data=dict(data)
                )
            else:
                await hass.services.async_call(
                    "notify", "send_message", {"title": title, "message": message},
                    target={"entity_id": target}, blocking=True,
                )
    except Exception:
        _LOGGER.warning("Ramili notification failed on one selected phone")
        return False
    return True


async def _speak(hass, registry, phone, stream, text, *, timeout=15):
    if stream not in ("music_stream", "alarm_stream"):
        return False
    try:
        route = _android_route(hass, registry, phone)
        if not route:
            return False
        notifier, hook = route
        data = {"tts_text": text, "ttl": 0, "priority": "high"}
        if stream == "alarm_stream":
            data["media_stream"] = stream
        # The notify entity only supports title and message. Use Mobile App's
        # single-target transport directly. Never put its private target into
        # the service bus, a trace or options. No empty-target fallback.
        async with asyncio.timeout(timeout):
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
        title = "Ramili Baby Monitor · Test" if english else "Видеоняни Ramili · Тест"
        message = "Test notification." if english else "Проверка уведомлений."
        return await _notify(hass, target, title, message)
    if kind == "voice":
        text = "Ramili. Voice test." if english else "Рамили. Проверка голоса."
        return await _speak(hass, registry, phone, stream, text)
    return False


def _event_text(kind, name, message, en):
    """Use the same camera label in the notification and on the speaker."""
    if kind == "ring":
        header = "Call" if en else "Вызов"
        return f"{header} · {name}", _MESSAGES[kind][en], f"{header}. {name}."
    if kind == "battery":
        header = "Low battery" if en else "Низкий заряд"
        match = re.search(r"([0-9]{1,3}) *%", message)
        level = int(match[1]) if match else None
        if level is not None and level <= 10:
            header = "Battery critical" if en else "Критический заряд"
        if en:
            message = (f"{level}% remaining. " if level is not None else "") + "Connect the charger."
        spoken = f"{name}. {header}. {message}"
    else:
        header = "Baby monitors" if en else "Видеоняни"
        message = _MESSAGES[kind][en]
        spoken = f"{name}. {message}."
    return f"{header} · {name}", message, spoken


def _android_data(kind, model, tag, prefs, en):
    try:
        path = clean_path(prefs.get("dashboard_path", ""))
    except ValueError:
        path = _DEFAULT_PATH
    icon, color = _ICONS[kind]
    data = {
        "priority": "high", "tag": tag, "notification_icon": icon, "color": color,
        "icon_url": f"/ramili_talk/icons/{kind}.png",
        "clickAction": f"{path}?ramili-view={model}",
    }
    if kind == "ring":
        data.update(channel="alarm_stream", importance="high", ttl=0,
                    vibrationPattern="0, 900", alert_once=True)
    else:
        data.update(channel="Baby monitors" if en else "Видеоняни",
                    group="ramili", ttl=300 if kind == "battery" else 60)
    return data


async def push(hass, registry, prefs, selection, kind, title, message, *, model=None, tag=None):
    """Send at most one visible notification per phone, even after a timeout."""
    if kind not in EVENTS or kind not in prefs.get("kinds", ()):
        return

    model = model or title.rpartition(" · ")[2]
    data = None
    spoken = message
    if model in ("RV100", "VRC400"):
        en = hass.config.language == "en"
        try:
            name = clean_name(prefs.get("camera_names", {}).get(model, "")) or model
        except ValueError:
            name = model
        title, message, spoken = _event_text(kind, name, message, en)
        if not tag:
            tag = f"ramili_{model.lower()}_{kind}"
            if kind == "ring":
                tag += "_" + uuid4().hex
        data = _android_data(kind, model, tag, prefs, en)
    voice = kind in prefs.get("voice_kinds", ())
    stream = prefs.get("voice_stream", "music_stream")

    async def send(phone, target):
        def active():
            return _destination(phone, selection(), registry, hass.states) == target

        if not active():
            return
        if voice and kind == "ring":
            # Never delay a call more than three seconds for a slow TTS request.
            loop = asyncio.get_running_loop()
            deadline = loop.time() + 3
            if await _speak(hass, registry, phone, stream, spoken, timeout=3):
                await asyncio.sleep(max(0, deadline - loop.time()))
            if not active():
                return
        route = _android_route(hass, registry, phone) if data else None
        await _notify(hass, target, title, message, route=route, data=data)
        if voice and kind != "ring" and active():
            await _speak(hass, registry, phone, stream, spoken)

    await asyncio.gather(*(send(phone, target) for phone, target in _selected(
        prefs["phones"], selection(), registry, hass.states
    )))
