"""Route mobile notifications and optional speech to verified recipients."""

import asyncio
import logging
import re
from time import monotonic
from uuid import uuid4

from .camera_slots import valid_slot

_LOGGER = logging.getLogger(__name__)

EVENTS = {
    "ring": ("Вызов кнопкой на камере", "Call button"),
    "motion": ("Движение", "Motion"),
    "cry": ("Плач", "Crying"),
    "sound": ("Звук", "Sound"),
    "battery": ("Низкий заряд VRC400", "Low battery on VRC400"),
    "critical": ("Критический заряд VRC400 · 10 %", "Critical battery on VRC400 · 10%"),
}
BATTERY_KINDS = ("battery", "critical")
MEDIA_KINDS = ("ring", "cry", "motion", "sound")
NOTIFICATION_BUTTONS = ("camera", "light", "pause")
ALERTS = {
    **EVENTS,
    "connectivity": ("Связь, видео и питание", "Connection, video and power"),
    "climate": ("Микроклимат", "Temperature and humidity"),
}
OFF, HOME, ALL = "Выключено", "Только дома", "Все"
NO_OWNER = "none"
QUIET_KINDS = ("motion", "sound")
ANDROID_IMPORTANCE = ("low", "default", "high", "max")
IOS_LEVELS = ("passive", "active", "time-sensitive", "critical")
MONITOR_KINDS = ("connectivity", "climate")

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
    platform, route = _mobile_route(hass, registry, phone)
    return route if platform == "android" else None


def _mobile_route(hass, registry, phone):
    """Keep normal notifications available if the optional Mobile App API changes."""
    try:
        return _resolve_mobile(hass, registry, phone) or (None, None)
    except (AttributeError, ImportError, KeyError, TypeError, ValueError):
        return None, None


def _resolve_mobile(hass, registry, phone):
    """Resolve one live Companion registration. Never infer it from a label."""
    if not hass.data.get("mobile_app") or not _destination(phone, ALL, registry, hass.states):
        return None
    entry = hass.config_entries.async_get_entry(phone["entry"])
    if (not entry or entry.domain != "mobile_app" or entry.disabled_by
            or entry.state.value != "loaded"):
        return None
    platform = str(entry.data.get("os_name")).lower()
    if platform not in ("android", "ios", "ipados"):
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
    return platform, (notifier, hook)


def can_speak(hass, registry, phone: dict) -> bool:
    """Check voice availability without returning any transport credentials."""
    return _android_route(hass, registry, phone) is not None


async def _notify(hass, target, title, message, *, route=None, data=None) -> bool | None:
    """Return None on a timeout because the phone might still receive the alert."""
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
    except TimeoutError:
        _LOGGER.warning("Ramili notification timed out on one selected phone")
        return None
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


def russian(language):
    """Treat Russian locale variants alike. Default all other languages to English."""
    return (language or "en").lower().split("-")[0] == "ru"


def _english_speech(hass, prefs, phone):
    """Only override spoken text for this exact Companion registration."""
    language = phone_settings(prefs, phone).get("voice_language")
    return not russian(language if language in ("en", "ru") else hass.config.language)


async def send_test(hass, registry, phone: dict, kind: str, stream: str, *, prefs=None) -> bool:
    """Test one explicitly chosen phone, regardless of the live delivery mode."""
    target = _destination(phone, ALL, registry, hass.states)
    if not target:
        return False
    if kind == "notification":
        english = not russian(hass.config.language)
        title = "Ramili Baby Monitor · Test" if english else "Видеоняни Ramili · Тест"
        message = "Test notification." if english else "Проверка уведомлений."
        return bool(await _notify(hass, target, title, message))
    if kind == "voice":
        text = "Ramili. Voice test." if _english_speech(hass, prefs or {}, phone) else "Рамили. Проверка голоса."
        return await _speak(hass, registry, phone, stream, text)
    return False


def _event_text(kind, name, message, en):
    """Use the same camera label in the notification and on the speaker."""
    if kind == "ring":
        header = "Call" if en else "Вызов"
        return f"{header} · {name}", _MESSAGES[kind][en], f"{header}. {name}."
    if kind in BATTERY_KINDS:
        header = "Low battery" if en else "Низкий заряд"
        match = re.search(r"([0-9]{1,3}) *%", message)
        level = int(match[1]) if match else None
        if kind == "critical" or (level is not None and level <= 10):
            header = "Battery critical" if en else "Критический заряд"
        if en:
            message = (f"{level}% remaining. " if level is not None else "") + "Connect the charger."
        else:
            message = (f"Осталось {level} %. " if level is not None else "") + "Подключите камеру к питанию."
        spoken = f"{name}. {header}. {message}"
    else:
        header = "Baby monitors" if en else "Видеоняни"
        message = _MESSAGES[kind][en]
        spoken = f"{name}. {message}."
    return f"{header} · {name}", message, spoken


def valid_channel(value):
    """Allow custom channel names, including non-Latin text, without control characters."""
    return (isinstance(value, str) and 1 <= len(value) <= 64
            and value == value.strip() and value.isprintable())


def valid_sound(value):
    """Companion sound names, never file paths or URLs."""
    return (value in ("default", "none") or isinstance(value, str) and len(value) <= 64
            and bool(re.fullmatch(r"[\w -]+\.(?:wav|caf|aiff)", value, re.I)))


def _click_path(prefs, model):
    try:
        path = clean_path(prefs.get("dashboard_path", ""))
    except ValueError:
        path = _DEFAULT_PATH
    return f"{path}?ramili-view={model}"


def default_channel(hass, prefs=None):
    """Preserve existing Android channel IDs and their phone-side sound settings."""
    language = (prefs or {}).get("recipient_language", hass.config.language)
    return "Baby monitors" if language == "en" else "Видеоняни"


def _android_data(kind, model, tag, prefs, channel):
    data = {"priority": "high", "tag": tag, "clickAction": _click_path(prefs, model)}
    artwork = "battery" if kind == "critical" else kind
    if artwork in _ICONS:
        icon, color = _ICONS[artwork]
        data.update(notification_icon=icon, color=color, icon_url=f"/ramili_talk/icons/{artwork}.png")
    if kind == "ring":
        data.update(channel="alarm_stream", importance="high", ttl=0,
                    vibrationPattern="0, 900", alert_once=True)
    else:
        data.update(channel=channel,
                    group="ramili", ttl=300 if kind in BATTERY_KINDS else 60)
    if valid_channel(channel := prefs.get("android_channels", {}).get(kind)):
        data["channel"] = channel
    if (importance := prefs.get("android_importance", {}).get(kind)) in ANDROID_IMPORTANCE:
        data["importance"] = importance
    return data


def _ios_data(kind, model, tag, prefs):
    data = {"tag": tag, "url": _click_path(prefs, model)}
    level = prefs.get("ios_levels", {}).get(kind)
    sound = prefs.get("ios_sounds", {}).get(kind)
    push = {}
    if level == "critical":
        # Critical requires a second, explicit consent for this event type.
        if kind in prefs.get("ios_critical", ()) and sound != "none":
            name = sound if valid_sound(sound) else "default"
            push = {"interruption-level": "critical", "sound": {"name": name, "critical": 1}}
    elif level in IOS_LEVELS:
        push["interruption-level"] = level
    if not push.get("sound") and valid_sound(sound):
        push["sound"] = sound
    if push:
        data["push"] = push
    return data


def camera_name(prefs, model):
    default = model.replace("_", " ", 1)
    try:
        return clean_name(prefs.get("camera_names", {}).get(model, "")) or default
    except ValueError:
        return default


def _payload(hass, registry, phone, kind, model, tag, prefs):
    platform, route = _mobile_route(hass, registry, phone)
    if platform == "android":
        return route, _android_data(kind, model, tag, prefs, default_channel(hass, prefs))
    if platform in ("ios", "ipados"):
        return route, _ios_data(kind, model, tag, prefs)
    return None, None


async def test_event(hass, registry, prefs, phone, kind, model):
    """Exercise the saved channel and link on exactly one verified Companion device."""
    target = _destination(phone, ALL, registry, hass.states)
    if not target or kind not in ALERTS or not valid_slot(model):
        return False
    tag = "ramili_test_" + uuid4().hex
    route, data = _payload(hass, registry, phone, kind, model, tag, event_preferences(prefs, kind))
    if not route:
        # A plain notification would misleadingly report a successful route test.
        return False
    en = not russian(hass.config.language)
    label = "Test" if en else "Тест"
    title = f"{label} · {camera_name(prefs, model)} · {ALERTS[kind][en]}"
    message = "Tap to open the camera." if en else "Нажмите, чтобы открыть камеру."
    return bool(await _notify(hass, target, title, message, route=route, data=data))


def local_now():
    """Follow HA's local timezone, including DST on overnight schedules."""
    from homeassistant.util import dt as dt_util

    return dt_util.now()


def in_schedule(schedule, now):
    if not schedule:
        return False
    start, end = schedule["start"], schedule["end"]
    clock = now.strftime("%H:%M:%S")
    if start <= end:
        return start <= clock < end
    return clock >= start or clock < end


def phone_settings(prefs, phone):
    rules = prefs.get("phone_rules", {}).get(phone["phone"], {})
    return rules if rules.get("entry") == phone["entry"] else {}


def event_camera_enabled(prefs, kind, model, binding):
    """An excluded camera never suppresses a different pair reusing its slot."""
    if kind not in MEDIA_KINDS or binding is None:
        return True
    excluded = prefs.get("event_camera_exclusions", {}).get(kind, {})
    return excluded.get(model) != binding


def suppressed(prefs, phone, kind, model, sent, *, now=None, binding=None):
    """Use one eligibility check in both the read-only preview and dispatch."""
    if not event_camera_enabled(prefs, kind, model, binding):
        return "camera"
    rules = phone_settings(prefs, phone)
    if kind in rules.get("muted", ()):
        return "disabled"
    if kind not in QUIET_KINDS:
        return None
    schedule = None if kind in prefs.get("ignore_quiet_hours", ()) else prefs.get("quiet_hours")
    until = rules.get("pause_until", 0)
    if until or schedule:
        now = now or local_now()
        if until > now.timestamp():
            return "pause"
        if in_schedule(schedule, now):
            return "night"
    interval = prefs.get("repeat_seconds", {}).get(kind, 0)
    if interval and sent and (previous := sent.get((phone["phone"], model, kind))) is not None:
        if monotonic() - previous < interval:
            return "interval"
    return None


def event_preferences(prefs, kind):
    """Expand the old shared battery rule before editing either threshold.

    Never mutate the entry on load. The first save of either rule preserves
    the old route on the other one, including opt-outs and iOS consent.
    """
    if kind not in BATTERY_KINDS or prefs.get("split_battery"):
        return prefs
    copy = {**prefs, "split_battery": True}
    for key in ("kinds", "voice_kinds", "ios_critical", "limited_audiences"):
        values = prefs.get(key, ())
        if "battery" in values and "critical" not in values:
            copy[key] = [*values, "critical"]
    for key in ("android_channels", "android_importance", "ios_levels", "ios_sounds", "voice_streams"):
        values = prefs.get(key, {})
        if "battery" in values and "critical" not in values:
            copy[key] = {**values, "critical": values["battery"]}
    if "phone_rules" in prefs:
        rules = {}
        for ref, row in prefs["phone_rules"].items():
            rules[ref] = dict(row)
            for key in ("muted", "silent"):
                values = row.get(key, ())
                if "battery" in values and "critical" not in values:
                    rules[ref][key] = [*values, "critical"]
        copy["phone_rules"] = rules
    return copy


def alert_enabled(prefs, kind):
    if kind in MONITOR_KINDS:
        return kind not in prefs.get("disabled_monitors", ())
    return kind in prefs.get("kinds", ())


def voice_mode(prefs, kind):
    if kind not in prefs.get("voice_kinds", ()):
        return "off"
    return prefs.get("voice_streams", {}).get(kind, prefs.get("voice_stream", "music_stream"))


def notification_buttons(status, kind=None):
    """Read the camera defaults or apply the given event's own selection."""
    if kind is not None and kind not in MEDIA_KINDS:
        return []
    event = status.get("event_attachments", {}).get(kind, {}) if kind else {}
    source = event if "buttons" in event or "actions" in event else status
    if "buttons" not in source:
        return list(NOTIFICATION_BUTTONS) if source.get("actions") is True else []
    selected = source["buttons"]
    if not isinstance(selected, (list, tuple)):
        return []
    return [name for name in NOTIFICATION_BUTTONS if name in selected]


def button_settings(selected):
    """Keep full and empty selections compatible with the old on/off switch."""
    if 0 < len(selected) < len(NOTIFICATION_BUTTONS):
        return {"buttons": selected}
    return {"actions": bool(selected)}


def attachment_enabled(status, kind, name):
    if name == "actions":
        return bool(notification_buttons(status, kind))
    return status.get("event_attachments", {}).get(kind, {}).get(name, status.get(name, False))


def has_voice(prefs, phone, kind):
    return (kind in prefs.get("voice_kinds", ())
            and kind not in phone_settings(prefs, phone).get("silent", ()))


async def push_monitor(hass, registry, prefs, selection, kind, title, message, *, model, tag=None,
                       phrases=None):
    """Monitoring requires camera-side opt-in and its own delivery permission."""
    if kind not in MONITOR_KINDS or not valid_slot(model) or not alert_enabled(prefs, kind):
        return set()
    name = camera_name(prefs, model)
    if kind == "connectivity":
        title = "Видеоняни" if russian(hass.config.language) else "Baby monitors"
    title = f"{title} · {name}"
    tag = tag or f"ramili_{model.lower()}_{kind}"
    speech = tuple(f"{name}. {text}" for text in phrases) if phrases else None
    return await _dispatch(hass, registry, prefs, selection, kind, title, message, model, tag, speech=speech)


async def push(hass, registry, prefs, selection, kind, title, message, *, model=None, tag=None,
               sent=None, extras=None, binding=None):
    """Send at most one visible notification per phone, even after a timeout."""
    if kind == "critical":
        prefs = event_preferences(prefs, kind)
    if kind not in EVENTS or not alert_enabled(prefs, kind):
        return
    model = model or title.rpartition(" · ")[2]
    speech = (message, message)
    if valid_slot(model):
        name = camera_name(prefs, model)
        texts = [_event_text(kind, name, message, en) for en in (False, True)]
        title, message, _ = texts[not russian(hass.config.language)]
        speech = (texts[0][2], texts[1][2])
        if not tag:
            tag = f"ramili_{model.lower()}_{kind}"
            if kind == "ring":
                tag += "_" + uuid4().hex
    await _dispatch(hass, registry, prefs, selection, kind, title, message, model, tag,
                    speech=speech, sent=sent, extras=extras, binding=binding)


async def _dispatch(hass, registry, prefs, selection, kind, title, message, model, tag,
                    *, speech=None, sent=None, extras=None, binding=None):
    async def send(phone, target):
        def active():
            return _destination(phone, selection(), registry, hass.states) == target

        if not active() or suppressed(prefs, phone, kind, model, sent, binding=binding):
            return
        reservation = None
        if sent is not None and kind in QUIET_KINDS:
            # Reserve before awaiting the transport so concurrent events cannot race.
            key = phone["phone"], model, kind
            reservation = sent[key] = monotonic()
        voice = speech is not None and has_voice(prefs, phone, kind)
        if voice:
            spoken = speech[_english_speech(hass, prefs, phone)]
        stream = voice_mode(prefs, kind)
        if voice and kind == "ring":
            # Never delay a call more than three seconds for a slow TTS request.
            loop = asyncio.get_running_loop()
            deadline = loop.time() + 3
            if await _speak(hass, registry, phone, stream, spoken, timeout=3):
                await asyncio.sleep(max(0, deadline - loop.time()))
            if not active():
                return
        route = data = None
        if valid_slot(model):
            route, data = _payload(hass, registry, phone, kind, model, tag, prefs)
        if extras and route:
            try:
                async with asyncio.timeout(2):
                    await extras.enrich(phone, model, kind, data)
            except Exception:
                _LOGGER.warning("Optional Ramili notification controls unavailable")
            if not active() or _mobile_route(hass, registry, phone)[1] != route:
                return
        accepted = await _notify(hass, target, title, message, route=route, data=data)
        # Release only this failed attempt. A newer event may have started while
        # awaiting a slow response. Timeouts keep the reservation to avoid duplicates.
        if accepted is False and reservation is not None and sent.get(key) == reservation:
            del sent[key]
        if voice and kind != "ring" and active():
            await _speak(hass, registry, phone, stream, spoken)
        # A timeout leaves delivery uncertain. Do not repeat the same
        # notification on restart just because the acknowledgement was late.
        return phone["phone"] if accepted is not False else None

    results = await asyncio.gather(*(send(phone, target) for phone, target in _selected(
        prefs["phones"], selection(), registry, hass.states
    )))
    return {ref for ref in results if ref is not None}
