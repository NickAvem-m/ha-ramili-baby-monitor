"""HA options for mobile alert routing, schedules and per-platform settings."""

from datetime import time
from functools import wraps
import re

from homeassistant import data_entry_flow as flow
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    NumberSelector, NumberSelectorConfig, SelectSelector, SelectSelectorConfig,
    SelectSelectorMode, TimeSelector,
)
import voluptuous as vol

from . import recipients
from .camera_slots import model_for, slot_label, valid_slot
from .settings import DOMAIN


def _select(labels, *, multiple=False):
    return SelectSelector(SelectSelectorConfig(
        options=[{"value": key, "label": label} for key, label in labels.items()],
        mode=SelectSelectorMode.LIST if multiple else SelectSelectorMode.DROPDOWN,
        multiple=multiple,
    ))


def _custom(choices):
    return SelectSelector(SelectSelectorConfig(
        options=list(dict.fromkeys(choices)), mode=SelectSelectorMode.DROPDOWN, custom_value=True,
    ))


def _clock(value):
    """TimeSelector accepts both minute and second precision."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}(:[0-9]{2})?", value):
        raise ValueError
    return time.fromisoformat(value).isoformat()


def _safe_label(label):
    """Phone labels are user-supplied. Keep links and HTML out of Markdown previews."""
    return re.sub(r"[^\w .+()\-]", " ", label).strip() or "—"


def _with_navigation(schema, action, back):
    """HA validates forms before the step runs. Hide required fields on return."""
    choices = [action, "back", "home"] if back else [action, "home"]
    fields = {}
    for key, selector in schema.schema.items():
        marker = flow.Required if isinstance(key, vol.Required) else flow.Optional
        fields[marker(
            key.schema, default=key.default, description=key.description,
            visible={"field": "navigation", "operator": "not_in", "value": ["back", "home"]},
        )] = selector
    # Keep actions after the settings. Existing API submissions without an
    # action still complete the flow via OptionsFlowWithReload.
    fields[vol.Optional("navigation", description={"suggested_value": action})] = SelectSelector(
        SelectSelectorConfig(
            options=choices, mode=SelectSelectorMode.DROPDOWN, translation_key="navigation"
        )
    )
    return vol.Schema(fields)


def _navigable(*, back="notifications", action="save", saved="notifications"):
    """Handle movement before validation or any one-shot action."""
    def decorate(method):
        step_id = method.__name__.removeprefix("async_step_")

        @wraps(method)
        async def step(self, user_input=None):
            if blocked := self._guard():
                return blocked
            choice = None
            if user_input is not None:
                user_input = dict(user_input)
                choice = user_input.pop("navigation", None)
            if action == "send" and choice in ("home", "back"):
                self._offered = None
            if choice == "home":
                return await self.async_step_init()
            if choice == "back" and back:
                return await getattr(self, "async_step_" + back)()
            if choice is not None and choice != action:
                return self.async_abort(reason="changed")
            result = await method(self, user_input)
            if (result.get("step_id") == step_id and "data_schema" in result
                    and "navigation" not in result["data_schema"].schema):
                result["data_schema"] = _with_navigation(result["data_schema"], action, back)
            elif choice == action and "data" in result:
                return self._commit_page(result["data"], saved)
            elif (reason := result.get("reason")) in (
                "choose_phones", "no_target", "no_android", "no_phones", "no_cameras"
            ):
                options = [] if reason in ("no_phones", "no_cameras") else ["phones"]
                if back in ("notifications", "readiness", "by_event"):
                    options.append(back)
                return self.async_show_menu(step_id=reason, menu_options=[*options, "init"])
            elif choice == "send" and reason in ("test_accepted", "test_failed"):
                self._offered = None
                self._test_started = False
                return self.async_show_menu(
                    step_id=reason, menu_options=["readiness", "init"]
                )
            return result

        return step
    return decorate


class AlertOptionsMixin:
    """Only save explicit user edits. Opening these screens never sends anything."""

    _user_language = None

    @property
    def _ru(self):
        return recipients.russian(self._user_language or self.hass.config.language)

    @_navigable()
    async def async_step_android(self, user_input=None):
        return await self._platform_form("android", user_input)

    @_navigable()
    async def async_step_ios(self, user_input=None):
        return await self._platform_form("ios", user_input)

    def _levels(self, android):
        if android:
            levels = {"low": "Низкая", "default": "Обычная", "high": "Высокая", "max": "Максимальная"} if self._ru else {
                "low": "Low", "default": "Normal", "high": "High", "max": "Maximum",
            }
        else:
            levels = {"passive": "Тихое", "active": "Обычное", "time-sensitive": "Срочное",
                      "critical": "Критическое"} if self._ru else {
                "passive": "Passive", "active": "Active", "time-sensitive": "Time sensitive",
                "critical": "Critical",
            }
        return {"auto": "Автоматически" if self._ru else "Automatic", **levels}

    async def _platform_form(self, platform, user_input):
        prefs = self.config_entry.options
        android = platform == "android"
        if android:
            text_key, level_key = "android_channels", "android_importance"
            # A channel name is an Android identifier, independent of the admin's UI locale.
            choices = ["alarm_stream", recipients.default_channel(self.hass, prefs)]
            validate = recipients.valid_channel
        else:
            text_key, level_key = "ios_sounds", "ios_levels"
            choices = ["default", "none"]
            validate = recipients.valid_sound
        texts = dict(prefs.get(text_key, {}))
        priorities = dict(prefs.get(level_key, {}))
        levels = self._levels(android)
        fields, values, errors = {}, {}, {}
        for kind, label in self._events().items():
            options = [*choices, *prefs.get(text_key, {}).values()]
            if android:
                options.append(f"Ramili · {label}")
            key = f"{kind}_level"
            group = "event_" + kind
            fields[vol.Required(group)] = flow.section(
                vol.Schema({
                    vol.Optional(kind): _custom(options),
                    vol.Required(key, default=priorities.get(kind, "auto")): _select(levels),
                }), {"collapsed": True},
            )
            if kind in texts:
                values[kind] = texts[kind]
            if user_input is None:
                continue
            section = user_input.get(group, user_input)
            text = section.get(kind, "")
            level = section.get(key, "auto")
            if text == "":
                texts.pop(kind, None)
            elif validate(text):
                texts[kind] = text
            else:
                errors[kind] = "invalid_channel" if android else "invalid_sound"
            if level not in levels:
                return self.async_abort(reason="changed")
            if level == "auto":
                priorities.pop(kind, None)
            else:
                priorities[kind] = level
            if level == "critical" and text == "none":
                errors[kind] = "critical_sound"
        if user_input is not None and not errors:
            changes = {text_key: texts, level_key: priorities}
            if not android:
                critical = [k for k in recipients.EVENTS if priorities.get(k) == "critical"]
                changes["ios_critical"] = critical + [
                    k for k in prefs.get("ios_critical", ()) if k in recipients.MONITOR_KINDS
                ]
                if critical:
                    self._pending_ios = changes
                    return await self.async_step_confirm_critical()
            return self._update(**changes)
        if user_input:
            for name in fields:
                if user_input.get(str(name)):
                    values.update(user_input[str(name)])
        suggested = {}
        for marker, section in fields.items():
            section.options["collapsed"] = not any(k in errors for k in section.schema.schema)
            suggested[str(marker)] = {
                str(key): values[str(key)] for key in section.schema.schema if str(key) in values
            }
        return self.async_show_form(
            step_id=platform, errors=errors,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), suggested),
        )

    def _critical_form(self, errors):
        labels = [recipients.EVENTS[k][not self._ru] for k in self._pending_ios["ios_critical"]
                  if k in recipients.EVENTS]
        return self.async_show_form(
            step_id="confirm_critical", errors=errors, last_step=True,
            description_placeholders={"events": ", ".join(labels)},
            data_schema=vol.Schema({vol.Required("confirm", default=False): bool}),
        )

    @_navigable(back="ios")
    async def async_step_confirm_critical(self, user_input=None):
        if not getattr(self, "_pending_ios", None):
            return self.async_abort(reason="changed")
        if user_input is None:
            return self._critical_form({})
        if user_input.get("confirm") is not True:
            return self._critical_form({"confirm": "confirm_critical"})
        return self._update(**self._pending_ios)

    @_navigable(action="next")
    async def async_step_phone(self, user_input=None):
        targets = self._targets("notification")
        if not targets:
            return self.async_abort(reason="no_target")
        if user_input is not None:
            self._phone_id = user_input.get("phone")
            if self._phone_id not in targets:
                return self.async_abort(reason="changed")
            return await self.async_step_phone_rules()
        labels = {ref: f"{p['label']} · {eid}" for ref, (p, eid) in targets.items()}
        return self.async_show_form(
            step_id="phone", data_schema=vol.Schema({vol.Required("phone"): _select(labels)}),
        )

    @_navigable(back="phone")
    async def async_step_phone_rules(self, user_input=None):
        ref = getattr(self, "_phone_id", None)
        targets = self._targets("notification")
        if ref not in targets:
            return self.async_abort(reason="changed")
        phone, _ = targets[ref]
        prefs = self.config_entry.options
        rules = dict(recipients.phone_settings(prefs, phone))
        events = {k: v for k, v in self._events().items() if k in prefs.get("kinds", ())}
        events.update({k: recipients.ALERTS[k][not self._ru] for k in recipients.MONITOR_KINDS
                       if recipients.alert_enabled(prefs, k)})
        speech = {}
        can_speak = ref in self._targets("voice")
        if can_speak:
            speech = {k: v for k, v in events.items() if k in prefs.get("voice_kinds", ())}
        now = recipients.local_now()
        remaining = rules.get("pause_until", 0) - now.timestamp()
        pauses = {"keep": "Без изменений" if self._ru else "Keep current setting",
                  "0": "Завершить паузу" if self._ru else "End pause"}
        pauses.update({str(n): f"{n} мин" if self._ru else f"{n} min" for n in (15, 30, 60)})
        fields = {vol.Required("pause", default="keep"): _select(pauses)}
        languages = ["auto", "en", "ru"]
        if can_speak:
            fields[vol.Required("voice_language", default=rules.get("voice_language", "auto"))] = (
                SelectSelector(SelectSelectorConfig(
                    options=languages, mode=SelectSelectorMode.DROPDOWN, translation_key="voice_language",
                ))
            )
        if user_input is not None and "voice_language" in user_input:
            language = user_input["voice_language"]
            if not can_speak or language not in languages:
                return self.async_abort(reason="changed")
            if language == "auto":
                rules.pop("voice_language", None)
            else:
                rules["voice_language"] = language
        values = {}
        for key, kinds in (("muted", events), ("silent", speech)):
            if not kinds:
                continue
            fields[vol.Optional(key)] = _select(kinds, multiple=True)
            values[key] = [k for k in rules.get(key, ()) if k in kinds]
            if user_input is not None:
                selected = set(user_input.get(key, ()))
                if not selected.issubset(kinds):
                    return self.async_abort(reason="changed")
                # Preserve exclusions for currently disabled events.
                selected.update(set(rules.get(key, ())) - kinds.keys())
                rules[key] = sorted(selected)
        if user_input is not None:
            pause = user_input.get("pause", "keep")
            if pause not in pauses:
                return self.async_abort(reason="changed")
            if pause != "keep":
                rules["pause_until"] = int(now.timestamp()) + int(pause) * 60 if pause != "0" else 0
            elif remaining <= 0:
                rules.pop("pause_until", None)
            saved = dict(prefs.get("phone_rules", {}))
            saved[ref] = {**rules, "entry": phone["entry"]}
            return self._update(phone_rules=saved)
        state = "нет" if self._ru else "off"
        if remaining > 0:
            state = f"{max(1, round(remaining / 60))} " + ("мин" if self._ru else "min")
        return self.async_show_form(
            step_id="phone_rules", last_step=True,
            description_placeholders={"phone": _safe_label(phone["label"]), "pause": state},
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), values),
        )

    @_navigable()
    async def async_step_quiet(self, user_input=None):
        prefs = self.config_entry.options
        schedule = prefs.get("quiet_hours", {})
        intervals = prefs.get("repeat_seconds", {})
        errors = {}
        if user_input is not None:
            hours, seconds = {}, {}
            if user_input.get("enabled") is True:
                for key in ("start", "end"):
                    try:
                        hours[key] = _clock(user_input.get(key))
                    except ValueError:
                        errors[key] = "invalid_time"
                if not errors and hours["start"] == hours["end"]:
                    errors["end"] = "same_time"
            for kind in recipients.QUIET_KINDS:
                value = user_input.get(kind, 0)
                if type(value) not in (int, float) or value not in range(3601):
                    errors[kind] = "invalid_interval"
                else:
                    seconds[kind] = int(value)
            if not errors:
                return self._update(quiet_hours=hours, repeat_seconds=seconds)
        schema = vol.Schema({
            vol.Required("enabled", default=bool(schedule)): bool,
            vol.Required("start", default=schedule.get("start", "22:00:00")): TimeSelector(),
            vol.Required("end", default=schedule.get("end", "07:00:00")): TimeSelector(),
            **{vol.Required(k, default=intervals.get(k, 0)):
               NumberSelector(NumberSelectorConfig(min=0, max=3600, step=1, mode="box"))
               for k in recipients.QUIET_KINDS},
        })
        return self.async_show_form(
            step_id="quiet", errors=errors, last_step=True,
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
        )

    def _test_events(self):
        prefs = self.config_entry.options
        choices = {"plain": "Обычный текст" if self._ru else "Plain text"}
        for model in self.config_entry.data.get("cameras", {}):
            if not valid_slot(model):
                continue
            name = recipients.camera_name(prefs, model)
            slot = slot_label(model)
            prefix = slot if name == slot else f"{name} ({slot})"
            for kind in self._alert_kinds():
                if kind not in recipients.BATTERY_KINDS or model_for(model) == "VRC400":
                    choices[f"{model}:{kind}"] = f"{prefix} · {recipients.ALERTS[kind][not self._ru]}"
        return choices

    def _monitor_alerts(self, model, binding, kind):
        """Show opt-in monitor alerts only for their original camera pair."""
        monitor = self.config_entry.options.get("monitor", {}).get(model, {})
        if not valid_slot(model) or binding is None or monitor.get("binding") != binding:
            return []
        checks = (
            ("status", "onvif", "Связь ONVIF" if self._ru else "ONVIF connection"),
            ("status", "tuya", "Связь Tuya Local" if self._ru else "Tuya Local connection"),
            ("status", "power", "Внешнее питание" if self._ru else "External power"),
            ("status", "frozen", "Проверка видео" if self._ru else "Video checks"),
            ("climate", "temperature", "Температура" if self._ru else "Temperature"),
            ("climate", "humidity", "Влажность" if self._ru else "Humidity"),
        )
        wanted = "status" if kind == "connectivity" else "climate"
        return [label for group, key, label in checks if group == wanted and monitor.get(group, {}).get(key)]

    async def async_step_routing(self, user_input=None):
        if blocked := self._guard():
            return blocked
        prefs = self.config_entry.options
        if not prefs.get("phones"):
            return self.async_show_menu(step_id="choose_phones", menu_options=["phones", "readiness", "init"])
        registry = er.async_get(self.hass)
        manager = self.hass.data.get(DOMAIN)
        mode = getattr(manager, "notification_mode", None)
        selected = mode._active() if mode else recipients.OFF
        sent = getattr(mode, "last_sent", {})
        now = recipients.local_now()
        lines = []
        available = self._targets("notification")
        speakers = self._targets("voice")
        prefs = recipients.event_preferences(prefs, "critical")
        causes = {
            "camera": "камера не выбрана" if self._ru else "camera not selected",
            "pause": "пауза" if self._ru else "paused",
            "night": "по расписанию" if self._ru else "quiet hours",
            "disabled": "отключено" if self._ru else "disabled",
            "interval": "интервал" if self._ru else "cooldown",
        }
        cameras = self.config_entry.data.get("cameras", {})
        for phone in prefs["phones"]:
            label = _safe_label(phone["label"])
            ref = phone["phone"]
            if ref not in available:
                reason = "недоступен" if self._ru else "unavailable"
            elif not recipients._destination(phone, selected, registry, self.hass.states):
                if selected == recipients.HOME:
                    reason = "нет подтверждения присутствия дома" if self._ru else "home presence unconfirmed"
                else:
                    reason = "получатель не выбран" if self._ru else "not selected"
            else:
                reason = ""
            if reason:
                lines.append(f"**{label}** · {reason}")
                continue
            for model in cameras:
                allowed, skipped = [], []
                for key in self._alert_kinds():
                    if not recipients.alert_enabled(prefs, key):
                        continue
                    if key in recipients.BATTERY_KINDS and model_for(model) != "VRC400":
                        continue
                    labels = (self._monitor_alerts(model, cameras[model], key)
                              if key in recipients.MONITOR_KINDS else [recipients.ALERTS[key][not self._ru]])
                    why = recipients.suppressed(prefs, phone, key, model, sent, now=now, binding=cameras[model])
                    if why:
                        skipped.extend(f"{label} ({causes[why]})" for label in labels)
                    else:
                        voice = ref in speakers and recipients.has_voice(prefs, phone, key)
                        allowed.extend(label + (" 🔊" if voice else "") for label in labels)
                summary = ", ".join(allowed) or "—"
                if skipped:
                    summary += "  \n" + ("Пропуск · " if self._ru else "Skipped · ") + ", ".join(skipped)
                lines.append(f"**{label} · {recipients.camera_name(prefs, model)}**  \n{summary}")
        return self.async_show_menu(
            step_id="routing", menu_options=["readiness", "init"],
            description_placeholders={"report": "\n\n".join(lines)},
        )
