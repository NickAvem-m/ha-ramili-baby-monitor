"""One editable page per mobile alert. Share routing data with the standard HA forms."""

import voluptuous as vol

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import NumberSelector, NumberSelectorConfig

from . import recipients
from .alert_options import _custom, _navigable, _select
from .camera_slots import model_for, slot_label, valid_slot

_BUTTON_FIELDS = {"button_" + name: name for name in recipients.NOTIFICATION_BUTTONS}


def _toggle(items, key, enabled):
    """Preserve ordering for existing settings and for HA's recipient selector."""
    if enabled and key not in items:
        return [*items, key]
    return [v for v in items if v != key or enabled]


def _event_step(kind):
    async def open_event(self, user_input=None):
        return await self._event_page(kind, user_input)

    # The decorator needs a distinct step id to add the HA navigation controls.
    open_event.__name__ = "async_step_event_" + kind
    return _navigable(back="by_event", saved="by_event")(open_event)


def _selected_phones(prefs, kind):
    return [p["phone"] for p in prefs.get("phones", ())
            if kind not in recipients.phone_settings(prefs, p).get("muted", ())]


def _set_audience(prefs, kind, selected):
    """Keep per-phone overrides attached to this exact Companion registration."""
    rules = dict(prefs.get("phone_rules", {}))
    for phone in prefs["phones"]:
        ref = phone["phone"]
        old = recipients.phone_settings(prefs, phone)
        muted = old.get("muted", [])
        new = _toggle(muted, kind, ref not in selected)
        if muted != new:
            rules[ref] = {**old, "entry": phone["entry"], "muted": new}
    if rules:
        prefs["phone_rules"] = rules
    # A new phone should not join an explicitly limited audience automatically.
    restricted = len(selected) != len(prefs["phones"])
    if restricted or "limited_audiences" in prefs:
        prefs["limited_audiences"] = _toggle(prefs.get("limited_audiences", ()), kind, restricted)


def _camera_page(prefs, slot, record):
    page = prefs.get("monitor", {}).get(slot, {})
    return page if page.get("binding") == record else {"binding": dict(record)}


def _set_event_cameras(prefs, kind, cameras, selected):
    """Store opt-outs only. Newly paired cameras retain the default behaviour."""
    excluded = dict(prefs.get("event_camera_exclusions", {}))
    bindings = {slot: dict(pair) for slot, pair in cameras.items() if slot not in selected}
    if bindings:
        excluded[kind] = bindings
    else:
        excluded.pop(kind, None)
    if excluded or "event_camera_exclusions" in prefs:
        prefs["event_camera_exclusions"] = excluded


def _set_attachments(prefs, kind, cameras, data):
    """Only store a difference from the camera-wide defaults, under the same binding."""
    individual = any(name in data for name in _BUTTON_FIELDS)
    if not individual and "actions" not in data and "snapshots" not in data:
        return
    options = dict(prefs.get("monitor", {}))
    for slot, binding in cameras.items():
        page = _camera_page(prefs, slot, binding)
        status = dict(page.get("status", {}))
        extra = dict(status.get("event_attachments", {}))
        choices = dict(extra.get(kind, {}))
        if "snapshots" in data:
            enabled = slot in data["snapshots"]
            if enabled != status.get("snapshots", False):
                choices["snapshots"] = enabled
            else:
                choices.pop("snapshots", None)
        if individual or ("buttons" not in status and "buttons" not in choices):
            if individual:
                buttons = [button for field, button in _BUTTON_FIELDS.items() if slot in data.get(field, ())]
            else:
                # Older editors can only describe all or none. Leave partial sets untouched.
                buttons = list(recipients.NOTIFICATION_BUTTONS) if slot in data.get("actions", ()) else []
            choices.pop("buttons", None)
            choices.pop("actions", None)
            if buttons != recipients.notification_buttons(status):
                choices.update(recipients.button_settings(buttons))
        if not choices and kind not in extra:
            continue
        if choices:
            extra[kind] = choices
        else:
            del extra[kind]
        if extra:
            status["event_attachments"] = extra
        else:
            status.pop("event_attachments", None)
        options[slot] = {**page, "status": status}
    if options:
        prefs["monitor"] = options


class EventOptionsMixin:
    """The form and the dashboard use the same options flow and commit guard."""

    async_step_event_ring = _event_step("ring")
    async_step_event_cry = _event_step("cry")
    async_step_event_motion = _event_step("motion")
    async_step_event_sound = _event_step("sound")
    async_step_event_battery = _event_step("battery")
    async_step_event_critical = _event_step("critical")
    async_step_event_connectivity = _event_step("connectivity")
    async_step_event_climate = _event_step("climate")

    def _alert_kinds(self):
        cameras = self.config_entry.data["cameras"]
        portable = any(model_for(slot) == "VRC400" for slot in cameras)
        return (*recipients.MEDIA_KINDS, *(recipients.BATTERY_KINDS if portable else ()),
                *recipients.MONITOR_KINDS)

    async def async_step_by_event(self, user_input=None):
        if blocked := self._guard():
            return blocked
        return self._event_menu()

    def _event_menu(self, status=""):
        summary = {"status": status}
        kinds = self._alert_kinds()
        streams = {"off": "Без голоса" if self._ru else "No speech", **self._streams()}
        for kind in kinds:
            prefs = recipients.event_preferences(self.config_entry.options, kind)
            if not recipients.alert_enabled(prefs, kind):
                label = "Отключено" if self._ru else "Disabled"
            elif not prefs.get("phones"):
                label = "Выберите телефоны" if self._ru else "Select phones"
            elif kind in recipients.MEDIA_KINDS and not any(
                recipients.event_camera_enabled(prefs, kind, slot, binding)
                for slot, binding in self.config_entry.data["cameras"].items()
            ):
                label = "Камеры не выбраны" if self._ru else "No cameras selected"
            elif kind in recipients.MONITOR_KINDS and not any(
                self._monitor_alerts(slot, binding, kind)
                for slot, binding in self.config_entry.data["cameras"].items()
            ):
                label = "Нет активных проверок" if self._ru else "No checks enabled"
            else:
                selected = len(_selected_phones(prefs, kind))
                label = ("Телефонов" if self._ru else "Phones") + f" · {selected} · "
                label += streams[recipients.voice_mode(prefs, kind)]
            summary["summary_" + kind] = label
        return self.async_show_menu(
            step_id="by_event", description_placeholders=summary,
            menu_options=[*("event_" + key for key in kinds), "notifications", "init"],
        )

    async def _event_page(self, kind, user_input):
        if kind not in self._alert_kinds():
            return self.async_abort(reason="changed")
        prev = recipients.event_preferences(self.config_entry.options, kind)
        if not prev.get("phones"):
            return self.async_abort(reason="choose_phones")
        phones = {p["phone"]: p["label"] for p in prev["phones"]}
        voice = {"off": "Выкл." if self._ru else "Off", **self._streams()}
        channels = prev.get("android_channels", {})
        default = recipients.default_channel(self.hass, prev)
        choices = ["alarm_stream", default, *channels.values(),
                   "Ramili · " + recipients.ALERTS[kind][not self._ru]]
        fields = {
            vol.Required("enabled", default=recipients.alert_enabled(prev, kind)): bool,
            vol.Optional("phones"): _select(phones, multiple=True),
            vol.Optional("channel"): _custom(choices),
            vol.Required("importance", default=prev.get("android_importance", {}).get(kind, "auto")):
                _select(self._levels(True)),
            vol.Required("voice", default=recipients.voice_mode(prev, kind)): _select(voice),
            vol.Required("ios_level", default=prev.get("ios_levels", {}).get(kind, "auto")):
                _select(self._levels(False)),
            vol.Optional("ios_sound"): _custom(["default", "none", *prev.get("ios_sounds", {}).values()]),
        }
        values = {
            "phones": _selected_phones(prev, kind),
            "channel": channels.get(kind, "alarm_stream" if kind == "ring" else default),
        }
        if kind in prev.get("ios_sounds", {}):
            values["ios_sound"] = prev["ios_sounds"][kind]
        if kind in recipients.QUIET_KINDS:
            fields[vol.Required("night", default=kind not in prev.get("ignore_quiet_hours", ()))] = bool
            fields[vol.Required("repeat", default=prev.get("repeat_seconds", {}).get(kind, 0))] = (
                NumberSelector(NumberSelectorConfig(min=0, max=3600, step=1, mode="box", unit_of_measurement="s"))
            )
        cameras = self.config_entry.data["cameras"]
        if kind in recipients.MEDIA_KINDS:
            labels = {}
            for slot in cameras:
                if valid_slot(slot):
                    label = recipients.camera_name(prev, slot)
                    name = slot_label(slot)
                    labels[slot] = name if label == name else f"{label} · {name}"
            fields[vol.Optional("event_cameras")] = _select(labels, multiple=True)
            values["event_cameras"] = [
                slot for slot in labels if recipients.event_camera_enabled(prev, kind, slot, cameras[slot])
            ]
            for field in ("snapshots", *_BUTTON_FIELDS):
                fields[vol.Optional(field)] = _select(labels, multiple=True)
                values[field] = []
            for slot in labels:
                status = _camera_page(prev, slot, cameras[slot]).get("status", {})
                if recipients.attachment_enabled(status, kind, "snapshots"):
                    values["snapshots"].append(slot)
                for button in recipients.notification_buttons(status, kind):
                    values["button_" + button].append(slot)
        errors = {}
        if user_input is not None:
            result = await self._save_event(kind, prev, user_input, errors)
            if result is not None:
                return result
            values = user_input
        return self.async_show_form(
            step_id="event_" + kind, errors=errors, last_step=True,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), values),
        )

    async def _save_event(self, kind, prev, data, errors):
        selected = set(data.get("phones", ()))
        enabled = data.get("enabled")
        voice = data.get("voice")
        importance = data.get("importance")
        level = data.get("ios_level")
        channel, sound = data.get("channel", ""), data.get("ios_sound", "")
        phones = {p["phone"]: p for p in prev["phones"]}
        registry = er.async_get(self.hass)
        cameras = self.config_entry.data["cameras"]
        if (type(enabled) is not bool or not selected.issubset(phones)
                or voice not in ("off", "music_stream", "alarm_stream")
                or importance not in self._levels(True) or level not in self._levels(False)
                or any(not isinstance(data[name], (list, tuple))
                       or any(not isinstance(slot, str) or slot not in cameras for slot in data[name])
                       for name in ("event_cameras", "snapshots", "actions", *_BUTTON_FIELDS) if name in data)
                or any(name.startswith("button_") and name not in _BUTTON_FIELDS for name in data)
                or (any(name in data for name in _BUTTON_FIELDS)
                    and ("actions" in data or kind not in recipients.MEDIA_KINDS))
                or any(not recipients.mobile(registry, ref, phones[ref]["entry"])
                       for ref in selected - set(_selected_phones(prev, kind)))):
            return self.async_abort(reason="changed")
        if enabled and not selected:
            errors["phones"] = "missing_recipient"
        if channel != "" and not recipients.valid_channel(channel):
            errors["channel"] = "invalid_channel"
        if sound != "" and not recipients.valid_sound(sound):
            errors["ios_sound"] = "invalid_sound"
        if level == "critical" and sound == "none":
            errors["ios_sound"] = "critical_sound"
        if kind in recipients.QUIET_KINDS:
            delay = data.get("repeat")
            if type(delay) not in (int, float) or delay not in range(3601):
                errors["repeat"] = "invalid_interval"
            if type(data.get("night")) is not bool:
                return self.async_abort(reason="changed")
        if errors:
            return None
        options = dict(prev)
        if kind in recipients.MONITOR_KINDS:
            options["disabled_monitors"] = _toggle(prev.get("disabled_monitors", ()), kind, not enabled)
        else:
            options["kinds"] = _toggle(prev.get("kinds", ()), kind, enabled)
        _set_audience(options, kind, selected)
        options["voice_kinds"] = _toggle(prev.get("voice_kinds", ()), kind, voice != "off")
        for key, value, unset in (
            ("android_channels", channel, ""), ("android_importance", importance, "auto"),
            ("ios_sounds", sound, ""), ("ios_levels", level, "auto"),
            ("voice_streams", voice, "off"),
        ):
            mapping = dict(prev.get(key, {}))
            if value == unset:
                mapping.pop(kind, None)
            else:
                mapping[kind] = value
            if mapping or key in prev:
                options[key] = mapping
        if kind in recipients.QUIET_KINDS:
            options["repeat_seconds"] = {**prev.get("repeat_seconds", {}), kind: int(delay)}
            options["ignore_quiet_hours"] = _toggle(prev.get("ignore_quiet_hours", ()), kind, not data["night"])
        if kind in recipients.MEDIA_KINDS:
            # Older forms do not carry this field and must leave any opt-outs intact.
            if "event_cameras" in data:
                _set_event_cameras(options, kind, cameras, data["event_cameras"])
            _set_attachments(options, kind, cameras, data)
        options["ios_critical"] = _toggle(prev.get("ios_critical", ()), kind, level == "critical")
        if level == "critical":
            self._critical_event = (kind, options, data)
            return await self.async_step_confirm_event_critical()
        return self._update(**options)

    async def async_step_previous_event(self, user_input=None):
        kind, _, data = self._critical_event
        result = await getattr(self, "async_step_event_" + kind)()
        if "data_schema" in result:
            result["data_schema"] = self.add_suggested_values_to_schema(result["data_schema"], data)
        return result

    @_navigable(back="previous_event", saved="by_event")
    async def async_step_confirm_event_critical(self, user_input=None):
        if not getattr(self, "_critical_event", None):
            return self.async_abort(reason="changed")
        kind, options, _ = self._critical_event
        if user_input is not None and user_input.get("confirm") is True:
            self._critical_event = None
            return self._update(**options)
        return self.async_show_form(
            step_id="confirm_event_critical", last_step=True,
            description_placeholders={"events": recipients.ALERTS[kind][not self._ru]},
            errors={} if user_input is None else {"confirm": "confirm_critical"},
            data_schema=vol.Schema({vol.Required("confirm", default=False): bool}),
        )
