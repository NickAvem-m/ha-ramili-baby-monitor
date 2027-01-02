"""Offline HA Repairs flow tests, including stale confirmations and scoped writes."""

from contextlib import contextmanager
from importlib import import_module
import sys
from types import SimpleNamespace as Stub
from unittest.mock import Mock, patch

if __package__:
    from . import test_camera_slots as slots
else:
    import test_camera_slots as slots


class Flow:
    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    def async_abort(self, **kwargs):
        return {"type": "abort", **kwargs}

    def async_create_entry(self, **kwargs):
        return {"type": "create_entry", **kwargs}


class VideoRepairs(slots.CameraRegistry):
    def setUp(self):
        super().setUp()
        self.slot = "RV100"
        self.manager = self.configured()
        self.hass.data = {"ramili_talk": self.manager}
        self.hass.is_stopping = False
        self.module.ConfigEntryState = Stub(LOADED="loaded")
        self.entry = Stub(entry_id="monitor", state="loaded", disabled_by=None,
                          data={"cameras": self.manager.cameras})
        self.entries["monitor"] = self.manager.entry = self.entry
        self.register(self.entries["video1"], "camera.new", "alternate#demo-profile")
        self.row = self.rows["camera.new"]
        self.row.device_id = "new-device"
        self.row.disabled_by = "device"
        self.device = Stub(id=self.row.device_id, config_entry_id="video1", disabled_by="user")
        self.devices = Stub(
            async_get=lambda key, **kw: self.device if key == self.device.id else None,
            async_update_device=Mock(side_effect=lambda key, **kw: vars(self.device).update(kw)),
        )
        self.hass.registry.async_update_entity = Mock(
            side_effect=lambda key, **kw: vars(self.rows[key]).update(kw))
        self.children = []
        self.issues = {}
        self.resolve_disabled = self.module.video_binding.disabled_video_row
        self.candidate = Mock(return_value=self.row)
        self.module.video_binding.disabled_video_row = self.candidate
        self.enterContext(patch.dict(sys.modules, {
            "homeassistant.components.repairs": Stub(RepairsFlow=Flow),
            "homeassistant.exceptions": Stub(HomeAssistantError=RuntimeError),
            "voluptuous": Stub(Schema=lambda fields: fields),
        }))
        helpers = sys.modules["homeassistant.helpers"]
        helpers.device_registry = Stub(
            async_get=lambda hass: self.devices, DeviceEntryDisabler=Stub(USER="user"),
            async_entries_for_parent_device=lambda registry, parent: self.children,
        )
        helpers.entity_registry.RegistryEntryDisabler = Stub(USER="user", DEVICE="device")
        helpers.entity_registry.async_entries_for_device = lambda reg, device, **kw: [
            item for item in self.rows.values() if item.device_id == device]
        helpers.issue_registry = Stub(
            IssueSeverity=Stub(WARNING="warning"),
            async_get=lambda hass: Stub(async_get_issue=lambda domain, key: self.issues.get(key)),
            async_refresh_issues=self.refresh, async_create_issue=self.create,
        )
        self.repairs = import_module(self.module.__name__ + ".repairs")

    @contextmanager
    def refresh(self, hass, domain, *, issue_id_pattern, config_entry_id):
        self.unseen = {key for key, issue in self.issues.items()
                       if issue.config_entry_id == config_entry_id and key.startswith(issue_id_pattern)}
        yield
        for key in self.unseen:
            del self.issues[key]

    def create(self, hass, domain, key, **kwargs):
        self.unseen.discard(key)
        issue = Stub(active=True, **kwargs)
        if self.issues.get(key) != issue:
            self.issues[key] = issue

    def sync(self):
        self.repairs.sync_video_repairs(self.hass, self.entry, {self.slot: self.row})
        self.assertEqual(len(self.issues), 1)
        return next(iter(self.issues.values()))

    async def flow(self):
        issue = self.sync()
        key = next(iter(self.issues))
        flow = await self.repairs.async_create_fix_flow(self.hass, key, issue.data)
        flow.hass, flow.issue_id, flow.data = self.hass, key, issue.data
        return flow

    def unchanged(self):
        self.devices.async_update_device.assert_not_called()
        self.hass.registry.async_update_entity.assert_not_called()

    async def test_device_requires_confirmation_and_no_direct_entity_edits(self):
        flow = await self.flow()
        self.assertEqual(self.sync().translation_key, "video_disabled_device")
        self.assertNotIn("demo-profile", repr(self.issues))
        self.assertNotIn(self.device.id, repr(self.issues))
        self.assertNotIn(self.row.id, repr(self.issues))
        form = await flow.async_step_init({"issue_id": flow.issue_id})
        self.assertEqual(form["step_id"], "confirm")
        self.assertEqual(form["description_placeholders"], {"camera": self.slot})
        self.unchanged()
        self.sync()
        self.candidate.reset_mock()
        self.assertEqual((await flow.async_step_confirm({}))["type"], "create_entry")
        self.candidate.assert_called_once_with(self.hass, self.slot, self.manager.cameras[self.slot])
        self.devices.async_update_device.assert_called_once_with("new-device", disabled_by=None)
        self.hass.registry.async_update_entity.assert_not_called()
        self.assertEqual((await flow.async_step_confirm({}))["type"], "abort")

    async def test_repair_with_real_binding_after_reconnect(self):
        binding = self.module.video_binding
        self.repairs.disabled_video_row = binding.disabled_video_row = self.resolve_disabled
        onvif = self.entries["video1"]
        info = onvif.runtime_data.info
        info.serial_number = onvif.unique_id = "example-unit"
        pair = self.manager.cameras[self.slot]
        pin = binding.bind_record(self.hass, pair)["video_binding"]
        self.manager.video_bindings[pair["camera"]] = pin
        self.row.unique_id = "alternate#stream"
        info.mac = "alternate"
        self.hass.states.get = lambda name: Stub(state="idle", attributes={})
        self.assertIsNone(binding.video_row(self.hass, pair))
        self.assertIs(binding.disabled_video_row(self.hass, self.slot, pair), self.row)
        flow = await self.flow()
        self.assertEqual((await flow.async_step_init())["type"], "form")
        with patch.object(info, "serial_number", "another-unit"):
            self.assertEqual((await flow.async_step_confirm({}))["reason"], "changed")
        self.unchanged()
        flow = await self.flow()
        await flow.async_step_init()
        self.assertEqual((await flow.async_step_confirm({}))["type"], "create_entry")
        self.assertIsNone(binding.video_row(self.hass, pair))
        self.row.disabled_by = None  # HA then enables this device's eligible entities.
        self.assertIs(binding.video_row(self.hass, pair), self.row)
        self.assertEqual(self.manager.targets(self.slot)["camera"], "camera.new")
        self.assertEqual(self.manager.targets("RV100_2")["camera"], "camera.cam3")

    async def test_individual_entity_does_not_enable_entire_device(self):
        self.row.disabled_by, self.device.disabled_by = "user", None
        flow = await self.flow()
        self.assertEqual(self.sync().translation_key, "video_disabled_entity")
        self.assertEqual((await flow.async_step_confirm({}))["type"], "abort")
        self.unchanged()
        await flow.async_step_init()
        self.assertEqual((await flow.async_step_confirm({}))["type"], "create_entry")
        self.hass.registry.async_update_entity.assert_called_once_with("camera.new", disabled_by=None)
        self.devices.async_update_device.assert_not_called()

    async def test_stale_or_unverified_target_never_writes(self):
        flow = await self.flow()
        for obj, field, replacement in (
                (self.manager, "available", False), (self.entry, "state", "unload_in_progress"),
                (self.entry, "disabled_by", "user"), (self.row, "id", "new-uuid"),
                (self.row, "entity_id", "camera.renamed"), (self.row, "device_id", "other"),
                (self.row, "disabled_by", "integration"),
                (self.device, "disabled_by", "config_entry"), (self.device, "config_entry_id", "other"),
                (self.candidate, "return_value", None)):
            with self.subTest(field=field, value=replacement):
                self.assertEqual((await flow.async_step_init())["type"], "form")
                with patch.object(obj, field, replacement):
                    self.assertEqual((await flow.async_step_confirm({}))["reason"], "changed")
        await flow.async_step_init()
        self.manager.cameras[self.slot]["volume"] = "different-pair"
        self.assertEqual((await flow.async_step_confirm({}))["reason"], "changed")
        self.sync()
        self.assertNotIn(flow.issue_id, self.issues)
        self.unchanged()

    async def test_manual_warning_for_unsafe_scope(self):
        self.candidate.return_value = None
        self.assertFalse(self.sync().is_fixable)
        self.candidate.return_value = self.row
        self.children.append(Stub())
        self.assertFalse(self.sync().is_fixable)
        self.children.clear()
        self.register(self.entries["video1"], "camera.secondary", "other#video")
        secondary = self.rows["camera.secondary"]
        secondary.device_id = self.device.id
        secondary.disabled_by = "device"
        flow = await self.flow()
        self.assertFalse(self.sync().is_fixable)
        self.assertEqual((await flow.async_step_init())["type"], "abort")
        self.unchanged()
        secondary.disabled_by = "integration"
        self.assertTrue(self.sync().is_fixable)

    async def test_failed_write_and_disappearing_issue(self):
        flow = await self.flow()
        await flow.async_step_init()
        self.devices.async_update_device.side_effect = ValueError
        self.assertEqual((await flow.async_step_confirm({}))["reason"], "failed")
        await flow.async_step_init()
        self.issues["unrelated"] = Stub(config_entry_id=self.entry.entry_id)
        self.repairs.sync_video_repairs(self.hass, self.entry, {})
        self.assertEqual(list(self.issues), ["unrelated"])
        self.assertEqual((await flow.async_step_confirm({}))["reason"], "changed")
        self.devices.async_update_device.assert_called_once()
