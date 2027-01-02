"""Offer a confirmed repair for the disabled, verified ONVIF video source."""

from hashlib import sha256
import json

import voluptuous as vol

from homeassistant.components.repairs import RepairsFlow
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir

from .camera_slots import slot_label, valid_slot
from .settings import DOMAIN
from .video_binding import binding_for, disabled_video_row

_PREFIX = "video_disabled_"


def _scope(hass, row):
    """Do not extend consent to another video profile, child device or integration."""
    devices = dr.async_get(hass)
    if not row.device_id:
        return "manual"
    device = devices.async_get(row.device_id, include_child_devices=False, include_composite_devices=False)
    if not device or device.config_entry_id != row.config_entry_id:
        return "manual"
    if row.disabled_by == er.RegistryEntryDisabler.USER and not device.disabled_by:
        return "entity"
    if (row.disabled_by != er.RegistryEntryDisabler.DEVICE
            or device.disabled_by != dr.DeviceEntryDisabler.USER
            or dr.async_entries_for_parent_device(devices, device.id)):
        return "manual"
    for sibling in er.async_entries_for_device(er.async_get(hass), device.id, include_disabled_entities=True):
        if sibling.disabled_by == er.RegistryEntryDisabler.DEVICE and (
                sibling.platform != "onvif" or sibling.config_entry_id != row.config_entry_id
                or (sibling.id != row.id and sibling.entity_id.startswith("camera."))):
            return "manual"
    return "device"


def _issue_id(hass, entry, slot, row, scope):
    """Bind consent to one assignment without exposing hardware or registry IDs."""
    pair = entry.data["cameras"][slot]
    target = (entry.entry_id, slot, dict(pair), binding_for(hass, pair), row.id, row.entity_id,
              row.config_entry_id, row.unique_id, row.device_id, row.disabled_by, scope)
    return _PREFIX + sha256(json.dumps(target, sort_keys=True).encode()).hexdigest()


def sync_video_repairs(hass, entry, blocked):
    """Reconcile only this entry's video issues, retaining dismissed warnings."""
    with ir.async_refresh_issues(hass, DOMAIN, issue_id_pattern=_PREFIX, config_entry_id=entry.entry_id):
        for slot, row in blocked.items():
            if not valid_slot(slot) or slot not in entry.data["cameras"]:
                continue
            current = disabled_video_row(hass, slot, entry.data["cameras"][slot])
            scope = _scope(hass, row) if current is row else "manual"
            ir.async_create_issue(
                hass, DOMAIN, _issue_id(hass, entry, slot, row, scope),
                config_entry_id=entry.entry_id,
                data={"slot": slot},
                is_fixable=scope != "manual",
                severity=ir.IssueSeverity.WARNING,
                translation_key=_PREFIX + scope,
                translation_placeholders={"camera": slot_label(slot)},
            )


class VideoRepairFlow(RepairsFlow):
    """Confirm once, then resolve the exact same blocked source before writing."""

    _shown = None

    def _target(self):
        manager = self.hass.data.get(DOMAIN)
        issue = ir.async_get(self.hass).async_get_issue(DOMAIN, self.issue_id)
        slot = (self.data or {}).get("slot")
        if (not manager or not manager.available or not issue or not issue.active
                or not issue.is_fixable or issue.data != self.data or not valid_slot(slot)):
            return None
        entry = manager._current_entry()
        if (not entry or entry.entry_id != issue.config_entry_id
                or slot not in manager.cameras):
            return None
        row = disabled_video_row(self.hass, slot, manager.cameras[slot])
        if row is None:
            return None
        scope = _scope(self.hass, row)
        if (scope == "manual" or issue.translation_key != _PREFIX + scope
                or _issue_id(self.hass, entry, slot, row, scope) != self.issue_id):
            return None
        return issue, row, scope

    async def async_step_init(self, user_input=None):
        # HA may pass issue metadata as initial input. It is never consent.
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        if not (target := self._target()):
            return self.async_abort(reason="changed")
        issue, row, scope = target
        if user_input is None:
            self._shown = issue
            return self.async_show_form(
                step_id="confirm", data_schema=vol.Schema({}),
                description_placeholders=issue.translation_placeholders,
            )
        if self._shown is not issue:
            return self.async_abort(reason="changed")
        self._shown = None
        # No yield between the registry checks and this single HA registry write.
        try:
            if scope == "device":
                devices = dr.async_get(self.hass)
                devices.async_update_device(row.device_id, disabled_by=None)
                updated = devices.async_get(row.device_id)
            else:
                entities = er.async_get(self.hass)
                entities.async_update_entity(row.entity_id, disabled_by=None)
                updated = entities.async_get(row.entity_id)
        except (HomeAssistantError, KeyError, ValueError):
            return self.async_abort(reason="failed")
        expected_id = row.device_id if scope == "device" else row.id
        if not updated or updated.id != expected_id or updated.disabled_by:
            return self.async_abort(reason="failed")
        return self.async_create_entry(data={})


async def async_create_fix_flow(hass, issue_id, data):
    """HA supplies issue data and context before the first step."""
    return VideoRepairFlow()
