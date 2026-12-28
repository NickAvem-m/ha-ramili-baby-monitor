"""HA options for mobile alert routing, schedules and per-platform settings."""

from datetime import time
import re

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    NumberSelector, NumberSelectorConfig, SelectSelector, SelectSelectorConfig,
    SelectSelectorMode, TimeSelector,
)
import voluptuous as vol

from . import recipients
from .camera_slots import SLOTS, model_for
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


class AlertOptionsMixin:
    """Only save explicit user edits. Opening these screens never sends anything."""

    @property
    def _ru(self):
        return self.hass.config.language == "ru"

    async def async_step_android(self, user_input=None):
        return self._platform_form("android", user_input)

    async def async_step_ios(self, user_input=None):
        return self._platform_form("ios", user_input)

    def _platform_form(self, platform, user_input):
        if blocked := self._guard():
            return blocked
        prefs = self.config_entry.options
        android = platform == "android"
        if android:
            text_key, level_key = "android_channels", "android_importance"
            choices = ["alarm_stream", "Видеоняни" if self._ru else "Baby monitors"]
            validate = recipients.valid_channel
            levels = {"low": "Низкая", "default": "Обычная", "high": "Высокая", "max": "Максимальная"} if self._ru else {
                "low": "Low", "default": "Normal", "high": "High", "max": "Maximum",
            }
        else:
            text_key, level_key = "ios_sounds", "ios_levels"
            choices = ["default", "none"]
            validate = recipients.valid_sound
            levels = {"passive": "Тихое", "active": "Обычное", "time-sensitive": "Срочное",
                      "critical": "Критическое"} if self._ru else {
                "passive": "Passive", "active": "Active", "time-sensitive": "Time sensitive",
                "critical": "Critical",
            }
        texts = dict(prefs.get(text_key, {}))
        priorities = dict(prefs.get(level_key, {}))
        levels = {"auto": "Автоматически" if self._ru else "Automatic", **levels}
        fields, values, errors = {}, {}, {}
        for kind, label in self._events().items():
            options = [*choices, *prefs.get(text_key, {}).values()]
            if android:
                options.append(f"Ramili · {label}")
            key = f"{kind}_level"
            fields[vol.Optional(kind)] = _custom(options)
            fields[vol.Required(key, default=priorities.get(kind, "auto"))] = _select(levels)
            if kind in texts:
                values[kind] = texts[kind]
            if user_input is None:
                continue
            text = user_input.get(kind, "")
            level = user_input.get(key, "auto")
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
                changes["ios_critical"] = critical
                if critical:
                    self._pending_ios = changes
                    return self._critical_form({})
            return self._update(**changes)
        return self.async_show_form(
            step_id=platform, errors=errors,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), user_input or values),
        )

    def _critical_form(self, errors):
        labels = [recipients.EVENTS[k][not self._ru] for k in self._pending_ios["ios_critical"]]
        return self.async_show_form(
            step_id="confirm_critical", errors=errors, last_step=True,
            description_placeholders={"events": ", ".join(labels)},
            data_schema=vol.Schema({vol.Required("confirm", default=False): bool}),
        )

    async def async_step_confirm_critical(self, user_input=None):
        if blocked := self._guard():
            return blocked
        if not getattr(self, "_pending_ios", None):
            return self.async_abort(reason="changed")
        if user_input is None or user_input.get("confirm") is not True:
            return self._critical_form({"confirm": "confirm_critical"})
        return self._update(**self._pending_ios)

    async def async_step_phone(self, user_input=None):
        if blocked := self._guard():
            return blocked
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

    async def async_step_phone_rules(self, user_input=None):
        if blocked := self._guard():
            return blocked
        ref = getattr(self, "_phone_id", None)
        targets = self._targets("notification")
        if ref not in targets:
            return self.async_abort(reason="changed")
        phone, _ = targets[ref]
        prefs = self.config_entry.options
        rules = dict(recipients.phone_settings(prefs, phone))
        events = {k: v for k, v in self._events().items() if k in prefs.get("kinds", ())}
        speech = {}
        if ref in self._targets("voice"):
            speech = {k: v for k, v in events.items() if k in prefs.get("voice_kinds", ())}
        now = recipients.local_now()
        remaining = rules.get("pause_until", 0) - now.timestamp()
        pauses = {"keep": "Без изменений" if self._ru else "Keep current setting",
                  "0": "Завершить паузу" if self._ru else "End pause"}
        pauses.update({str(n): f"{n} мин" if self._ru else f"{n} min" for n in (15, 30, 60)})
        fields = {vol.Required("pause", default="keep"): _select(pauses)}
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

    async def async_step_quiet(self, user_input=None):
        if blocked := self._guard():
            return blocked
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
        for model in SLOTS:
            if model not in self.config_entry.data.get("cameras", {}):
                continue
            name = recipients.camera_name(prefs, model)
            slot = model.replace("_2", " 2")
            prefix = slot if name == slot else f"{name} ({slot})"
            for kind, label in self._events().items():
                if kind != "battery" or model_for(model) == "VRC400":
                    choices[f"{model}:{kind}"] = f"{prefix} · {label}"
        return choices

    def _monitor_alerts(self, model, binding):
        """Show opt-in monitor alerts only for their original camera pair."""
        monitor = self.config_entry.options.get("monitor", {}).get(model, {})
        if model not in SLOTS or binding is None or monitor.get("binding") != binding:
            return []
        checks = (
            ("status", "onvif", "Связь ONVIF" if self._ru else "ONVIF connection"),
            ("status", "tuya", "Связь Tuya Local" if self._ru else "Tuya Local connection"),
            ("status", "power", "Внешнее питание" if self._ru else "External power"),
            ("climate", "temperature", "Температура" if self._ru else "Temperature"),
            ("climate", "humidity", "Влажность" if self._ru else "Humidity"),
        )
        return [label for group, key, label in checks if monitor.get(group, {}).get(key)]

    async def async_step_routing(self, user_input=None):
        if blocked := self._guard():
            return blocked
        prefs = self.config_entry.options
        if not prefs.get("phones"):
            return self.async_abort(reason="choose_phones")
        registry = er.async_get(self.hass)
        manager = self.hass.data.get(DOMAIN)
        mode = getattr(manager, "notification_mode", None)
        selected = mode._active() if mode else recipients.OFF
        sent = getattr(mode, "last_sent", {})
        now = recipients.local_now()
        lines = []
        available = self._targets("notification")
        speakers = self._targets("voice")
        events = self._events()
        causes = {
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
                for key, event in events.items():
                    if key not in prefs.get("kinds", ()):
                        continue
                    if key == "battery" and model_for(model) != "VRC400":
                        continue
                    why = recipients.suppressed(prefs, phone, key, model, sent, now=now)
                    if why:
                        skipped.append(f"{event} ({causes[why]})")
                    else:
                        voice = ref in speakers and recipients.has_voice(prefs, phone, key)
                        allowed.append(event + (" 🔊" if voice else ""))
                # Health alerts follow the recipient mode without voice or quiet hours.
                allowed.extend(self._monitor_alerts(model, cameras[model]))
                summary = ", ".join(allowed) or "—"
                if skipped:
                    summary += "  \n" + ("Пропуск · " if self._ru else "Skipped · ") + ", ".join(skipped)
                lines.append(f"**{label} · {recipients.camera_name(prefs, model)}**  \n{summary}")
        return self.async_show_menu(
            step_id="routing", menu_options=["init"],
            description_placeholders={"report": "\n\n".join(lines)},
        )
