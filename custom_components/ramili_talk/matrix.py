"""Admin view of notification delivery, with single-cell compare-and-set edits."""

from hashlib import blake2s
import json

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.helpers import entity_registry as er

from . import recipients
from .camera_slots import model_for
from .transport import LanError


def _revision(manager, entry):
    """Bind a column index to this loaded entry, including concurrent settings edits."""
    selector = manager.notification_mode
    values = (entry.entry_id, dict(entry.data), dict(entry.options),
              str(getattr(entry, "modified_at", "")),
              (selector.entity_id, selector.current_option, selector.options) if selector else None)
    data = json.dumps(values, sort_keys=True, default=dict).encode()
    return blake2s(data, key=manager.matrix_key, digest_size=16).hexdigest()


def _kinds(cameras):
    battery = any(model_for(slot) == "VRC400" for slot in cameras)
    return (*recipients.MEDIA_KINDS, *(recipients.BATTERY_KINDS if battery else ()),
            *recipients.MONITOR_KINDS)


def _checks(prefs, cameras, kind):
    group, keys = (("status", ("onvif", "tuya", "power", "frozen")) if kind == "connectivity"
                   else ("climate", ("temperature", "humidity")))
    for slot, binding in cameras.items():
        check = prefs.get("monitor", {}).get(slot, {})
        if check.get("binding") == binding and any(check.get(group, {}).get(k) for k in keys):
            return True
    return False


def _camera(prefs, slot, binding):
    monitor = prefs.get("monitor", {}).get(slot, {})
    status = monitor.get("status", {}) if monitor.get("binding") == binding else {}
    buttons = {kind: recipients.notification_buttons(status, kind) for kind in recipients.MEDIA_KINDS}
    return {
        "model": slot, "label": recipients.camera_name(prefs, slot),
        "blocked": {kind: not recipients.event_camera_enabled(prefs, kind, slot, binding)
                    for kind in recipients.MEDIA_KINDS},
        "buttons": buttons,
        "actions": [kind for kind, selected in buttons.items() if selected],
        "snapshots": [kind for kind in recipients.MEDIA_KINDS
                      if recipients.attachment_enabled(status, kind, "snapshots")],
    }


def _matrix(manager, entry, registry, now):
    """Return only display values. No registry, notification or owner identifiers."""
    prefs = recipients.event_preferences(entry.options, "critical")
    selector = manager.notification_mode
    selected = selector._active() if selector else recipients.OFF
    phones = prefs.get("phones", ())
    eligible = {p["phone"] for p, _ in recipients._selected(
        phones, selected, registry, manager.hass.states,
    )}
    enabled = {k: recipients.alert_enabled(prefs, k) for k in _kinds(manager.cameras)}
    inactive = {
        slot: {k for k in recipients.MONITOR_KINDS if not _checks(prefs, {slot: binding}, k)}
        for slot, binding in manager.cameras.items()
    }
    cameras = [_camera(prefs, slot, binding) for slot, binding in manager.cameras.items()]
    rows = []
    for phone in phones:
        settings = recipients.phone_settings(prefs, phone)
        until = settings.get("pause_until", 0)
        platform, _ = recipients._mobile_route(manager.hass, registry, phone)
        android = platform == "android"
        available = recipients._destination(phone, recipients.ALL, registry, manager.hass.states)
        included = phone["phone"] in eligible
        modes, blocked = {}, {}
        camera_blocks = {slot: {} for slot in manager.cameras}
        for kind, on in enabled.items():
            muted = kind in settings.get("muted", ())
            modes[kind] = 0 if muted else 2 if android and recipients.has_voice(prefs, phone, kind) else 1
            if not on or muted:
                why = "disabled"
            elif not available:
                why = "unavailable"
            elif not included:
                why = "home" if selected == recipients.HOME else "mode"
            else:
                # Keep the specific camera's restrictions for preview. The
                # overview is blocked only when no camera can send this event.
                reasons = []
                for slot, binding in manager.cameras.items():
                    if kind in recipients.BATTERY_KINDS and model_for(slot) != "VRC400":
                        continue
                    reason = "no_checks" if kind in inactive[slot] else recipients.suppressed(
                        prefs, phone, kind, slot, selector.last_sent, now=now, binding=binding,
                    )
                    if reason:
                        camera_blocks[slot][kind] = reason
                    reasons.append(reason)
                why = next((r for r in reasons if r != "camera"), "camera") if all(reasons) else None
            blocked[kind] = why
        rows.append({
            "label": phone["label"], "android": android, "platform": platform, "eligible": included,
            "pause_until": until if until > now.timestamp() else 0,
            "modes": modes, "blocked": blocked, "camera_blocks": camera_blocks,
        })
    schedule = prefs.get("quiet_hours") or {}
    return {
        "revision": _revision(manager, entry), "phones": rows, "enabled": enabled,
        "night": {"active": recipients.in_schedule(schedule, now), "enabled": bool(schedule),
                  "start": schedule.get("start", "22:00")[:5],
                  "end": schedule.get("end", "07:00")[:5]},
        "cameras": cameras,
        "mode": selector.current_option if selector else "",
        "options": list(selector.options) if selector else [],
        "entity": selector.entity_id if selector else "",
    }


def _toggle(values, key, enabled):
    if enabled and key not in values:
        return [*values, key]
    return [v for v in values if enabled or v != key]


def _edit(manager, entry, registry, now, msg):
    """Validate one explicit change against the snapshot that the admin saw."""
    if manager.call or manager.pair or manager.ptz:
        raise LanError("busy")
    if msg.get("revision") != _revision(manager, entry):
        raise LanError("changed")
    index, kind, value = (msg.get(key) for key in ("index", "kind", "value"))
    if kind == "recipients":
        selector = manager.notification_mode
        if not selector:
            raise LanError("unavailable")
        if (type(index) is not int or index != 0 or type(value) is not int
                or not 0 <= value < len(selector.options)):
            raise LanError("invalid_value")
        option = selector.options[value]
        if option != selector.current_option:
            selector.select_option(option)
        if selector.current_option != option:
            raise LanError("changed")
        return
    phones = entry.options.get("phones", ())
    if (type(index) is not int or not 0 <= index < len(phones) or type(value) is not int
            or (kind == "pause" and value not in (0, 15, 30, 60))
            or (kind != "pause" and (kind not in _kinds(manager.cameras) or value not in (0, 1, 2)))):
        raise LanError("invalid_value")
    phone = phones[index]
    ref = phone["phone"]
    if (not manager.notification_mode or not recipients.mobile(registry, ref, phone["entry"])
            or sum(p["phone"] == ref for p in phones) != 1):
        raise LanError("unavailable")

    prefs = recipients.event_preferences(entry.options, kind)
    rules = dict(prefs.get("phone_rules", {}))
    before = recipients.phone_settings(prefs, phone)
    rule = {**before, "entry": phone["entry"]}
    updated = {**prefs, "phone_rules": rules}
    if kind == "pause":
        old = before.get("pause_until", 0)
        rule["pause_until"] = max(old, int(now.timestamp()) + value * 60) if value else 0
        if rule["pause_until"] == old:
            return
    else:
        if not recipients.alert_enabled(prefs, kind):
            raise LanError("event_disabled")
        if value == 2 and not recipients.can_speak(manager.hass, registry, phone):
            raise LanError("no_android")
        muted = before.get("muted", ())
        if (kind in muted) != (value == 0):
            rule["muted"] = _toggle(muted, kind, value == 0)
            # Match event_options._set_audience for newly enrolled phones.
            restricted = value == 0 or any(
                kind in recipients.phone_settings(prefs, other).get("muted", ())
                for other in phones if other["phone"] != ref
            )
            if restricted or "limited_audiences" in prefs:
                updated["limited_audiences"] = _toggle(
                    prefs.get("limited_audiences", ()), kind, restricted,
                )
        if value == 2 and kind not in prefs.get("voice_kinds", ()):
            # Enabling the shared speech switch must not opt in another
            # phone, including a temporarily unavailable registration.
            updated["voice_kinds"] = [*prefs.get("voice_kinds", ()), kind]
            for other in phones:
                if other["phone"] == ref:
                    continue
                saved = recipients.phone_settings(prefs, other)
                rules[other["phone"]] = {
                    **saved, "entry": other["entry"],
                    "silent": _toggle(saved.get("silent", ()), kind, True),
                }
        if value and kind in updated.get("voice_kinds", ()):
            silent = before.get("silent", ())
            if (kind in silent) != (value == 1):
                rule["silent"] = _toggle(silent, kind, value == 1)
        if (rule == {**before, "entry": phone["entry"]}
                and updated.get("voice_kinds") == prefs.get("voice_kinds")):
            return
    rules[ref] = rule

    # As in the mobile pause action, these are live routing rules only.
    # Keep the existing select, call session and cooldown history intact.
    if not manager.hass.config_entries.async_update_entry(entry, options=updated):
        raise LanError("changed")
    manager.notification_mode._prefs = entry.options


def handle_matrix(manager, entry, conn, msg):
    """No await between the revision check, option update and fresh read."""
    selector = manager.notification_mode
    if selector:
        if selector._prefs != entry.options:
            raise LanError("changed")
        if not all(conn.user.permissions.check_entity(selector.entity_id, right)
                   for right in (POLICY_READ, POLICY_CONTROL)):
            raise LanError("forbidden")
    registry = er.async_get(manager.hass)
    now = recipients.local_now()
    if msg["type"] == "ramili_talk/matrix_set":
        _edit(manager, entry, registry, now, msg)
    return _matrix(manager, entry, registry, now)
