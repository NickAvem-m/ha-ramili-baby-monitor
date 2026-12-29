"""Optional Companion actions. Keep phone identities and one-use handles local."""

import asyncio
from collections import deque
import logging
from time import monotonic, time
from uuid import uuid4

from .recipients import MEDIA_KINDS, _destination, _mobile_route, attachment_enabled, phone_settings, russian
from .settings import DOMAIN
from .transport import LanError

_LOGGER = logging.getLogger(__name__)


def journal(hass, entry):
    """Retain only a small, local, non-persistent ring per integration."""
    return hass.data.setdefault(f"{DOMAIN}.events.{entry.entry_id}", deque(maxlen=50))


def record(hass, entry, slot, kind):
    binding = entry.data["cameras"].get(slot)
    if binding:
        journal(hass, entry).appendleft((time(), slot, binding["entry"], kind))


def _settings(entry, slot):
    prefs = entry.options.get("monitor", {}).get(slot, {})
    if prefs.get("binding") != entry.data["cameras"].get(slot):
        return {}
    return prefs.get("status", {})


class MobileActions:
    """Issue actions only to a currently authorised Companion registration."""

    def __init__(self, hass, entry, manager):
        from homeassistant.helpers import entity_registry as er

        self.hass = hass
        self.entry = entry
        self.manager = manager
        self.registry = er.async_get(hass)
        self.handles = {}
        self.unsubscribe = hass.bus.async_listen("mobile_app_notification_action", self._receive)

    def close(self):
        self.unsubscribe()
        self.handles.clear()

    def _active(self, phone, owner):
        app = self.hass.config_entries.async_get_entry(phone["entry"])
        mode = self.manager.notification_mode
        return (self.manager.available and not self.hass.is_stopping
                and mode and app and app.data.get("user_id") == owner
                and phone in self.entry.options.get("phones", ())
                and _destination(phone, mode._active(), self.registry, self.hass.states)
                and _mobile_route(self.hass, self.registry, phone)[1])

    def _confirmed_off(self, entity_id):
        state = self.hass.states.get(entity_id)
        return bool(state and state.state == "off" and not state.attributes.get("restored"))

    async def _entities(self, slot, owner):
        from homeassistant.auth.permissions.const import POLICY_READ, POLICY_CONTROL
        from .roles import dashboard_entities

        user = await self.hass.auth.async_get_user(owner)
        if not user or not user.is_active or not self.manager.available:
            return {}
        check = user.permissions.check_entity
        try:
            targets = self.manager.targets(slot)
        except (LanError, KeyError):
            return {}
        camera = targets["camera"]
        if not check(camera, POLICY_READ) or not check(camera, POLICY_CONTROL):
            return {}
        roles = dashboard_entities(self.hass, self.manager.cameras[slot], check)
        if (roles.get("camera") != camera or not roles.get("privacy")
                or not self._confirmed_off(roles["privacy"])):
            return {}
        return roles

    async def enrich(self, phone, slot, kind, data):
        """Add a relative authenticated image URL. Never take a snapshot on send."""
        if kind not in MEDIA_KINDS:
            return
        prefs = _settings(self.entry, slot)
        actions = attachment_enabled(prefs, kind, "actions")
        snapshots = attachment_enabled(prefs, kind, "snapshots")
        if not (actions or snapshots):
            return
        app = self.hass.config_entries.async_get_entry(phone["entry"])
        owner = app.data.get("user_id") if app else None
        if not owner:
            return
        roles = await self._entities(slot, owner)
        if not roles or not self._active(phone, owner) or prefs != _settings(self.entry, slot):
            return
        cam = roles["camera"]
        state = self.hass.states.get(cam)
        if (snapshots and state and state.state not in ("off", "unknown", "unavailable")
                and not state.attributes.get("restored")):
            data["image"] = f"/api/camera_proxy/{cam}"
        if not actions:
            return
        now = monotonic()
        while self.handles:
            oldest = next(iter(self.handles))
            if len(self.handles) <= 510 and self.handles[oldest][0] > now:
                break
            self.handles.pop(oldest)
        ru = russian(self.hass.config.language)
        def action(name, title):
            token = "RAMILI_" + uuid4().hex
            self.handles[token] = (now + 600, phone, owner, slot, name, cam, roles.get("nightlight"), kind)
            return {"action": token, "title": title, "authenticationRequired": True}

        actions = [{"action": "URI", "uri": data.get("clickAction") or data["url"],
                    "title": "Камера и рация" if ru else "Camera & talk"}]
        light = roles.get("nightlight")
        if light and self._confirmed_off(light):
            actions.append(action("light", "Включить ночник" if ru else "Night light on"))
        actions.append(action("pause", "Движение и звук · пауза 15 мин" if ru else "Mute motion & sound 15 min"))
        data["actions"] = actions

    async def _receive(self, event):
        token = event.data.get("action")
        if not isinstance(token, str) or token not in self.handles:
            return
        expires, phone, owner, slot, command, camera, light, kind = self.handles[token]
        if event.context.user_id != owner:
            return
        self.handles.pop(token, None)
        if (monotonic() >= expires or not self._active(phone, owner)
                or not attachment_enabled(_settings(self.entry, slot), kind, "actions")):
            return
        if command == "pause":
            # Use the same rule as the options screen. Do not reload or interrupt talkback.
            prefs = self.entry.options
            rules = dict(prefs.get("phone_rules", {}))
            saved = phone_settings(prefs, phone)
            until = max(saved.get("pause_until", 0), int(time()) + 900)
            rules[phone["phone"]] = {**saved, "entry": phone["entry"], "pause_until": until}
            self.hass.config_entries.async_update_entry(self.entry, options={**prefs, "phone_rules": rules})
            self.manager.notification_mode._prefs = self.entry.options
            return
        if command != "light" or not light:
            return
        roles = await self._entities(slot, owner)
        if (roles.get("camera") != camera or roles.get("nightlight") != light
                or self.manager.is_talking(slot) or not self._active(phone, owner)
                or not attachment_enabled(_settings(self.entry, slot), kind, "actions")
                or not self._confirmed_off(light)):
            return
        try:
            async with asyncio.timeout(10):
                await self.hass.services.async_call(
                    "light", "turn_on", target={"entity_id": light}, blocking=True, context=event.context
                )
        except Exception:
            _LOGGER.warning("Ramili night light action failed for %s", slot)
