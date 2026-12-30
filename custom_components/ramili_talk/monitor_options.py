"""Per-camera settings for opt-in health checks and sleep timers."""

import voluptuous as vol

from homeassistant import data_entry_flow as flow
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector, EntitySelectorConfig, NumberSelector, NumberSelectorConfig,
    SelectSelector, SelectSelectorConfig, SelectSelectorMode,
)

from . import recipients
from .alert_options import _navigable
from .camera_slots import model_for, slot_label, valid_slot


# The defaults below are suggestions only. Every new feature starts disabled.
_STATUS = {
    "onvif": False, "tuya": False, "seconds": (15, 1800, 120, "s"),
    "frozen": False,
}
_BUTTON_FIELDS = {"button_" + name: name for name in recipients.NOTIFICATION_BUTTONS}
_ATTACHMENTS = {"snapshots": False, **dict.fromkeys(_BUTTON_FIELDS, False)}
_CLIMATE = {
    "temperature": False, "temperature_source": "temperature",
    "temperature_min": (-40, 60, 18, "°C"), "temperature_max": (-40, 60, 26, "°C"),
    "humidity": False, "humidity_source": "humidity",
    "humidity_min": (0, 100, 35, "%"), "humidity_max": (0, 100, 65, "%"),
    "minutes": (1, 120, 5, "min"),
}
_TIMERS = {
    "nightlight": (0, 720, 0, "min"),
    "lullaby": (0, 720, 0, "min"),
}


def _attachment_values(status, supplied):
    """Read old switches without migrating the entry merely by opening a form."""
    selected = recipients.notification_buttons(status)
    if "actions" in supplied:
        # An old form cannot represent a partial set. Do not silently expand it.
        if "buttons" in status or any(field in supplied for field in _BUTTON_FIELDS):
            return None
        selected = recipients.NOTIFICATION_BUTTONS if supplied["actions"] is True else ()
    values = {"snapshots": status.get("snapshots", False),
              **{field: name in selected for field, name in _BUTTON_FIELDS.items()}}
    for field, value in supplied.items():
        if field == "actions":
            if type(value) is not bool:
                return None
            continue
        if (field not in values and field != "reset") or type(value) is not bool:
            return None
        values[field] = value
    return values


def _schema(fields, previous, registry):
    schema, suggested = {}, {}
    for key, spec in fields.items():
        value = previous.get(key)
        if isinstance(spec, bool):
            schema[vol.Required(key, default=bool(value))] = bool
        elif isinstance(spec, str):
            schema[vol.Optional(key)] = EntitySelector(
                EntitySelectorConfig(filter={"domain": "sensor", "device_class": spec})
            )
            if value and (row := registry.async_get(value)):
                suggested[key] = row.entity_id
        else:
            low, high, default, unit = spec
            if default is None:
                marker = vol.Optional(key)
                if value is not None:
                    suggested[key] = value
            else:
                marker = vol.Required(key, default=previous.get(key, default))
            schema[marker] = NumberSelector(NumberSelectorConfig(
                min=low, max=high, step=1, mode="box", unit_of_measurement=unit,
            ))
    return vol.Schema(schema), suggested


def _validate(fields, supplied, registry, states):
    """Persist registry identities so a replacement sensor cannot inherit an alert."""
    result, errors = {}, {}
    for key, spec in fields.items():
        value = supplied.get(key)
        if isinstance(spec, bool):
            result[key] = value is True
        elif isinstance(spec, str):
            if not value:
                continue
            row = registry.async_get(value) if isinstance(value, str) else None
            state = states.get(row.entity_id) if row else None
            if (not row or row.entity_id != value or not value.startswith("sensor.")
                    or row.disabled_by or not state or state.state in ("unknown", "unavailable")
                    or state.attributes.get("device_class") != spec):
                errors[key] = "monitor_sensor"
            else:
                result[key] = row.id
        else:
            low, high, default, _ = spec
            if default is None and value is None:
                continue
            if type(value) not in (int, float) or value not in range(low, high + 1):
                errors[key] = "monitor_value"
            else:
                result[key] = int(value)
    for key, gap in (("temperature", 2), ("humidity", 6)):
        if key in result and not errors and result[key + "_max"] - result[key + "_min"] < gap:
            errors[key + "_max"] = "monitor_range"
    return result, errors


class MonitorOptionsMixin:
    """Merge a single page for one camera without replacing phone settings."""

    _monitor_slot = None

    @_navigable(action="next", back=None)
    async def async_step_monitor(self, user_input=None):
        return await self._choose_camera("monitor", user_input)

    @_navigable(action="next")
    async def async_step_attachments(self, user_input=None):
        return await self._choose_camera("attachments", user_input)

    async def _choose_camera(self, step_id, user_input):
        cameras = self.config_entry.data["cameras"]
        names = self.config_entry.options.get("camera_names", {})
        choices = []
        for slot in cameras:
            if valid_slot(slot):
                name = names.get(slot)
                label = slot_label(slot)
                if name and name not in (label, slot):
                    label = f"{name} · {label}"
                choices.append({"value": slot, "label": label})
        if not choices:
            return self.async_abort(reason="no_cameras")
        if user_input is not None or len(choices) == 1:
            slot = choices[0]["value"] if user_input is None else user_input.get("slot")
            if not valid_slot(slot) or slot not in cameras:
                return self.async_abort(reason="changed")
            self._monitor_slot = slot
            if step_id == "attachments":
                return await self.async_step_monitor_attachments()
            return await self.async_step_monitor_setup()
        return self.async_show_form(
            step_id=step_id, data_schema=vol.Schema({
                vol.Required("slot", default=self._monitor_slot or choices[0]["value"]):
                    SelectSelector(SelectSelectorConfig(options=choices, mode=SelectSelectorMode.DROPDOWN))
            }),
        )

    def _monitor_label(self):
        slot = self._monitor_slot
        name = self.config_entry.options.get("camera_names", {}).get(slot)
        return {"camera": name if name and name != slot else slot_label(slot)}

    async def async_step_monitor_setup(self, user_input=None):
        if blocked := self._guard():
            return blocked
        if (not valid_slot(self._monitor_slot)
                or self._monitor_slot not in self.config_entry.data["cameras"]):
            return self.async_abort(reason="changed")
        return self._monitor_menu()

    def _monitor_menu(self, status=""):
        options = ["monitor_status", "monitor_climate", "monitor_timers"]
        if len(self.config_entry.data["cameras"]) > 1:
            options.append("monitor")
        return self.async_show_menu(
            step_id="monitor_setup", description_placeholders={**self._monitor_label(), "status": status},
            menu_options=[*options, "init"],
        )

    async def async_step_previous_attachment(self, user_input=None):
        if len(self.config_entry.data["cameras"]) == 1:
            return await self.async_step_notifications()
        return await self.async_step_attachments()

    @_navigable(back="previous_attachment")
    async def async_step_monitor_attachments(self, user_input=None):
        return self._monitor_page("attachments", _ATTACHMENTS, user_input)

    @_navigable(back="monitor_setup", saved="monitor_setup")
    async def async_step_monitor_status(self, user_input=None):
        fields = dict(_STATUS)
        if valid_slot(self._monitor_slot) and model_for(self._monitor_slot) == "VRC400":
            fields["power"] = False
            fields["battery"] = (10, 50, None, "%")
        return self._monitor_page("status", fields, user_input)

    @_navigable(back="monitor_setup", saved="monitor_setup")
    async def async_step_monitor_climate(self, user_input=None):
        if user_input is not None and "air_temperature" in user_input:
            user_input = {
                **user_input.get("air_temperature", {}),
                **user_input.get("air_humidity", {}),
                "minutes": user_input.get("minutes"),
            }
        return self._monitor_page("climate", _CLIMATE, user_input)

    @_navigable(back="monitor_setup", saved="monitor_setup")
    async def async_step_monitor_timers(self, user_input=None):
        return self._monitor_page("timers", _TIMERS, user_input)

    def _monitor_page(self, group, fields, user_input):
        slot = self._monitor_slot
        record = self.config_entry.data["cameras"].get(slot)
        if not valid_slot(slot) or record is None:
            return self.async_abort(reason="changed")
        registry = er.async_get(self.hass)
        options = dict(self.config_entry.options.get("monitor", {}))
        previous = dict(options.get(slot, {}))
        if previous.get("binding") != record:
            previous = {"binding": dict(record)}
        # Delivery options and health checks share the same stored status map.
        # Save only the displayed fields so either page can be edited independently.
        stored = "status" if group == "attachments" else group
        current = previous.get(stored, {})
        placeholders = self._monitor_label()
        if group == "attachments":
            exceptions = current.get("event_attachments", {})
            placeholders["overrides"] = ""
            if exceptions:
                fields = {**fields, "reset": False}
                ru = self._ru
                names = [recipients.EVENTS[kind][not ru] for kind in recipients.MEDIA_KINDS
                         if kind in exceptions]
                if names:
                    placeholders["overrides"] = (
                        ("Отдельные настройки · " if ru else "Custom settings for ") + ", ".join(names) + "."
                    )
            values = _attachment_values(current, user_input or {})
            if values is None:
                return self.async_abort(reason="changed")
            if user_input is None:
                current = values
            else:
                user_input = values
        errors = {}
        if user_input is not None:
            page, errors = _validate(fields, user_input, registry, self.hass.states)
            if not errors:
                previous[stored] = {k: v for k, v in current.items() if k not in fields} | page
                if group == "attachments":
                    status = previous[stored]
                    selected = [name for field, name in _BUTTON_FIELDS.items() if status.pop(field)]
                    status.pop("actions", None)
                    status.pop("buttons", None)
                    status.update(recipients.button_settings(selected))
                    if status.pop("reset", False) is True:
                        status.pop("event_attachments", None)
                options[slot] = previous
                return self._update(monitor=options)
        schema, values = _schema(fields, current, registry)
        values = user_input if user_input is not None else values
        if group == "climate":
            groups, suggested = {}, {}
            for kind in ("temperature", "humidity"):
                key = "air_" + kind
                members = {k: v for k, v in schema.schema.items() if str(k).startswith(kind)}
                groups[vol.Required(key)] = flow.section(
                    vol.Schema(members), {"collapsed": not any(k in errors for k in members)},
                )
                suggested[key] = {k: v for k, v in values.items() if k.startswith(kind)}
            groups.update({k: v for k, v in schema.schema.items() if k == "minutes"})
            if "minutes" in values:
                suggested["minutes"] = values["minutes"]
            schema, values = vol.Schema(groups), suggested
        return self.async_show_form(
            step_id="monitor_" + group, errors=errors, last_step=True,
            description_placeholders=placeholders,
            data_schema=self.add_suggested_values_to_schema(schema, values),
        )
