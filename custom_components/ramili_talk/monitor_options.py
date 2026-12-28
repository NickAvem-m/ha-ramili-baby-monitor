"""Per-camera settings for opt-in health checks and sleep timers."""

import voluptuous as vol

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector, EntitySelectorConfig, NumberSelector, NumberSelectorConfig,
    SelectSelector, SelectSelectorConfig, SelectSelectorMode,
)

from .camera_slots import SLOTS, model_for


# The defaults below are suggestions only. Every new feature starts disabled.
_STATUS = {
    "onvif": False, "tuya": False, "seconds": (15, 1800, 120, "s"),
}
_CLIMATE = {
    "temperature": False, "temperature_source": "temperature",
    "temperature_min": (-40, 60, 18, "°C"), "temperature_max": (-40, 60, 26, "°C"),
    "humidity": False, "humidity_source": "humidity",
    "humidity_min": (0, 100, 35, "%"), "humidity_max": (0, 100, 65, "%"),
    "minutes": (1, 120, 5, "min"),
}
_TIMERS = {
    "nightlight": (0, 720, 0, "min"), "fade": (0, 60, 0, "min"),
    "lullaby": (0, 720, 0, "min"),
}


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
    if not errors and result.get("fade", 0) > result.get("nightlight", 0):
        errors["fade"] = "monitor_fade"
    return result, errors


class MonitorOptionsMixin:
    """Merge a single page for one camera without replacing phone settings."""

    _monitor_slot = None

    async def async_step_monitor(self, user_input=None):
        if blocked := self._guard():
            return blocked
        cameras = self.config_entry.data["cameras"]
        names = self.config_entry.options.get("camera_names", {})
        choices = []
        for slot in SLOTS:
            if slot in cameras:
                name = names.get(slot)
                label = f"{name} · {slot}" if name and name != slot else slot
                choices.append({"value": slot, "label": label})
        if not choices:
            return self.async_abort(reason="no_cameras")
        if user_input is not None:
            slot = user_input.get("slot")
            if slot not in SLOTS or slot not in cameras:
                return self.async_abort(reason="changed")
            self._monitor_slot = slot
            return await self.async_step_monitor_setup()
        return self.async_show_form(
            step_id="monitor", data_schema=vol.Schema({
                vol.Required("slot", default=choices[0]["value"]):
                    SelectSelector(SelectSelectorConfig(options=choices, mode=SelectSelectorMode.DROPDOWN))
            }),
        )

    def _monitor_label(self):
        slot = self._monitor_slot
        return {"camera": self.config_entry.options.get("camera_names", {}).get(slot) or slot}

    async def async_step_monitor_setup(self, user_input=None):
        if blocked := self._guard():
            return blocked
        if self._monitor_slot not in self.config_entry.data["cameras"]:
            return self.async_abort(reason="changed")
        return self.async_show_menu(
            step_id="monitor_setup", description_placeholders=self._monitor_label(),
            menu_options=["monitor_status", "monitor_climate", "monitor_timers", "monitor", "init"],
        )

    async def async_step_monitor_status(self, user_input=None):
        fields = dict(_STATUS)
        if self._monitor_slot in SLOTS and model_for(self._monitor_slot) == "VRC400":
            fields["power"] = False
            fields["battery"] = (10, 50, None, "%")
        return self._monitor_page("status", fields, user_input)

    async def async_step_monitor_climate(self, user_input=None):
        return self._monitor_page("climate", _CLIMATE, user_input)

    async def async_step_monitor_timers(self, user_input=None):
        return self._monitor_page("timers", _TIMERS, user_input)

    def _monitor_page(self, group, fields, user_input):
        if blocked := self._guard():
            return blocked
        slot = self._monitor_slot
        record = self.config_entry.data["cameras"].get(slot)
        if slot not in SLOTS or record is None:
            return self.async_abort(reason="changed")
        registry = er.async_get(self.hass)
        options = dict(self.config_entry.options.get("monitor", {}))
        previous = dict(options.get(slot, {}))
        if previous.get("binding") != record:
            previous = {"binding": dict(record)}
        errors = {}
        if user_input is not None:
            page, errors = _validate(fields, user_input, registry, self.hass.states)
            if not errors:
                previous[group] = page
                options[slot] = previous
                return self._update(monitor=options)
        schema, values = _schema(fields, previous.get(group, {}), registry)
        return self.async_show_form(
            step_id="monitor_" + group, errors=errors, last_step=True,
            description_placeholders=self._monitor_label(),
            data_schema=self.add_suggested_values_to_schema(schema, user_input or values),
        )
