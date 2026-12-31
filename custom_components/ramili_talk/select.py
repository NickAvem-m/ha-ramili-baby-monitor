"""One shared recipient switch for all configured Ramili cameras."""

from hashlib import sha256

from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.restore_state import RestoreEntity

from .events import setup_events
from .recipients import OFF, choices, push, push_monitor
from .settings import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([RecipientMode(entry, hass.config.language)])


class RecipientMode(SelectEntity, RestoreEntity):
    _attr_icon = "mdi:bell-outline"
    _attr_should_poll = False

    def __init__(self, entry, language="ru"):
        ru = (language or "en").lower().split("-")[0] == "ru"
        self._attr_name = "Ramili · Уведомления и вызов" if ru else "Ramili · Alerts and calls"
        self._entry = entry
        self.last_sent = {}
        self._prefs = entry.options
        self._attr_unique_id = entry.entry_id + "_recipients"
        phones = self._prefs["phones"]
        routing = choices(phones)
        self._attr_options = routing
        self._prefix = "Только "
        if self._prefs.get("recipient_language") == "en":
            self._prefix = "Only "
            self._attr_options = ["Off", "Home only", "All", *("Only " + phone["label"] for phone in phones)]
        self._routing = dict(zip(self._attr_options, routing, strict=True))
        # Only an opaque, revision-scoped token belongs in HA state. Display
        # names can be reused, while a registration must never be retargeted.
        self._phone_keys = {
            self._prefix + p["label"]: sha256(
                "\0".join((self._prefs["revision"], p["phone"], p["entry"])).encode()
            ).hexdigest()
            for p in phones
        }
        self._set_mode(self._attr_options[0])

    def _set_mode(self, option):
        attributes = {"settings_revision": self._prefs["revision"]}
        if option in self._phone_keys:
            attributes["recipient_key"] = self._phone_keys[option]
        self._attr_extra_state_attributes = attributes
        self._attr_current_option = option

    def _restore_mode(self, previous):
        if not previous or previous.attributes.get("settings_revision") != self._prefs["revision"]:
            return
        if "recipient_key" in previous.attributes:
            matches = [option for option, token in self._phone_keys.items()
                       if token == previous.attributes["recipient_key"]]
            if len(matches) == 1:
                self._set_mode(matches[0])
            return
        # The Russian shared mode "Только дома" starts with the same prefix.
        if previous.state in self.options[:3]:
            self._set_mode(previous.state)
            return
        # Old releases stored only the rendered string. Never match it to
        # today's labels once any label has changed under this revision.
        original = self._prefs.get("legacy_recipient_labels")
        if original and previous.state.startswith(self._prefix):
            digest = sha256(previous.state.removeprefix(self._prefix).encode()).hexdigest()
            matches = [p for p in self._prefs["phones"] if original.get(p["phone"]) == digest]
            if len(matches) == 1:
                self._set_mode(self._prefix + matches[0]["label"])
            return
        if previous.state in self.options:
            self._set_mode(previous.state)

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._restore_mode(await self.async_get_last_state())
        manager = self.hass.data[DOMAIN]
        manager.notification_mode = self

        def clear():
            if manager.notification_mode is self:
                manager.notification_mode = None

        self.async_on_remove(clear)
        self.async_on_remove(setup_events(self.hass, self._entry, self._deliver))

    async def async_select_option(self, option):
        self.select_option(option)

    def select_option(self, option):
        """Set the mode in one HA event-loop turn for service and matrix writes."""
        if option not in self.options:
            raise HomeAssistantError("Unknown Ramili recipient")
        self._set_mode(option)
        self.async_write_ha_state()

    def _active(self):
        manager = self.hass.data.get(DOMAIN)
        if (manager is None or not manager.available or manager.notification_mode is not self
                or self._prefs != self._entry.options):
            return OFF
        return self._routing.get(self.current_option, OFF)

    async def _deliver(self, model, kind, title, message, tag):
        if model in self._entry.data["cameras"]:
            manager = self.hass.data[DOMAIN]
            manager.record_event(model, kind)
            await push(self.hass, er.async_get(self.hass), self._prefs, self._active,
                       kind, title, message, model=model, tag=tag, sent=self.last_sent,
                       extras=manager.mobile_actions, binding=self._entry.data["cameras"][model])

    async def async_deliver_monitor(self, model, kind, title, message, tag, *, phrases=None):
        if model in self._entry.data["cameras"]:
            return await push_monitor(self.hass, er.async_get(self.hass), self._prefs, self._active,
                                      kind, title, message, model=model, tag=tag, phrases=phrases)
        return set()
