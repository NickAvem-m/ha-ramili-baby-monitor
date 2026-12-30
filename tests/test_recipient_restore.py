"""Verify select restoration across cosmetic edits with no live HA or devices."""

from importlib.util import module_from_spec, spec_from_file_location
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import AsyncMock, Mock, patch

if __package__:
    from . import test_options_ui as options
else:
    import test_options_ui as options


class Select:
    @property
    def options(self):
        return self._attr_options

    @property
    def current_option(self):
        return self._attr_current_option

    async def async_added_to_hass(self):
        pass

    def async_write_ha_state(self):
        self.written = Stub(state=self.current_option, attributes=dict(self._attr_extra_state_attributes))


class Restore:
    pass


class RecipientRestore(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        package = options.load_options()
        self.flow = package.config_flow.MonitorOptions()
        self.phones = [dict(phone="ref_" + k, entry="app_" + k, label=k, owner=None) for k in ("A", "B")]
        rows = {p["phone"]: Stub(id=p["phone"], entity_id="notify." + p["label"],
                                config_entry_id=p["entry"], platform="mobile_app",
                                disabled_by=None) for p in self.phones}
        self.hass = self.flow.hass = Stub(data={"ramili_talk": Stub(available=True)},
                                         registry=Stub(async_get=rows.get))
        self.flow._kinds = ["cry"]
        self.entry = self.flow.config_entry = Stub(entry_id="local")
        name = "_ramili_options_test"
        self.enterContext(patch.dict(sys.modules, {
            name: package, name + ".events": Stub(setup_events=Mock()),
            name + ".recipients": package.recipients, name + ".settings": Stub(DOMAIN="ramili_talk"),
            "homeassistant.components.select": Stub(SelectEntity=Select),
            "homeassistant.helpers": Stub(entity_registry=None),
            "homeassistant.exceptions": Stub(HomeAssistantError=RuntimeError),
            "homeassistant.helpers.restore_state": Stub(RestoreEntity=Restore),
        }))
        spec = spec_from_file_location(f"{name}.select", options.ROOT / "select.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        self.mode = module.RecipientMode

    def initial(self, language):
        self.entry.options = dict(phones=self.phones, kinds=["cry"], voice_kinds=["cry"],
                                  recipient_language=language, revision="original")

    def rename(self, first, second):
        self.flow._rows = [dict(self.phones[1], label=second), dict(self.phones[0], label=first)]
        self.entry.options = self.flow._save()["data"]

    async def load(self, previous=None):
        mode = self.mode(self.entry)
        mode.hass = self.hass
        mode.async_get_last_state = AsyncMock(return_value=previous)
        mode.async_on_remove = Mock()
        await mode.async_added_to_hass()
        return mode

    async def test_only_follows_registration_through_reorder_rename_and_reuse(self):
        for language, prefix in (("ru", "Только "), ("en", "Only ")):
            self.initial(language)
            mode = await self.load()
            await mode.async_select_option(prefix + "A")
            saved = mode.written
            self.assertNotIn("ref_A", str(saved.attributes))
            self.assertNotIn("app_A", str(saved.attributes))
            self.rename("B", "A")
            restored = await self.load(saved)
            self.assertEqual(restored.current_option, prefix + "B")
            self.assertEqual(restored._active(), "Только B")
            await restored.async_select_option(prefix + "A")
            self.rename("A", "new")
            renamed = await self.load(restored.written)
            self.assertEqual(renamed.current_option, prefix + "new")
            await renamed.async_select_option(renamed.options[1])
            self.assertNotIn("recipient_key", renamed.written.attributes)
            self.assertEqual((await self.load(renamed.written))._active(), "Только дома")

    async def test_pre_upgrade_only_and_common_modes(self):
        for language, prefix in (("ru", "Только "), ("en", "Only ")):
            self.initial(language)
            previous = Stub(state=prefix + "A", attributes={"settings_revision": "original"})
            self.assertEqual((await self.load(previous)).current_option, prefix + "A")
            self.rename("B", "A")
            self.assertEqual((await self.load(previous)).current_option, prefix + "B")
            self.rename("renamed", "A")
            mode = await self.load(previous)
            self.assertEqual(mode.current_option, prefix + "renamed")
            for option in mode.options[:3]:
                previous.state = option
                self.assertEqual((await self.load(previous)).current_option, option)

    async def test_sync_and_service_modes_share_validation_and_state(self):
        self.initial("en")
        mode = await self.load()
        mode.select_option("Only A")
        before = mode.written
        self.assertEqual(mode._active(), "Только A")
        with self.assertRaisesRegex(RuntimeError, "Unknown Ramili recipient"):
            mode.select_option("Only unknown")
        self.assertIs(mode.written, before)
        await mode.async_select_option("All")
        self.assertEqual(mode._active(), "Все")
        self.assertEqual(mode.written.attributes, {"settings_revision": "original"})

    async def test_stale_and_ambiguous_identity_never_fall_back_to_a_reused_name(self):
        self.initial("ru")
        self.rename("B", "A")
        for attrs in ({"settings_revision": "original", "recipient_key": "wrong"},
                      {"settings_revision": "another"}, {}):
            restored = await self.load(Stub(state="Только A", attributes=attrs))
            self.assertEqual(restored._active(), "Выключено")
        self.entry.options["legacy_recipient_labels"] = {"ref_A": "missing"}
        restored = await self.load(Stub(state="Только A", attributes={"settings_revision": "original"}))
        self.assertEqual(restored._active(), "Выключено")
