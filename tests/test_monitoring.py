"""Simulate local monitoring using a monotonic clock and no network or device."""

import asyncio
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import AsyncMock, Mock, patch

if __package__:
    from .test_options_ui import load_options
else:
    from test_options_ui import load_options


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk"
SLOT = "VRC400_2"
RECORD = {"camera": "video", "volume": "speaker", "entry": "local"}
CLIMATE = {
    "temperature": True, "temperature_min": 18, "temperature_max": 26,
    "humidity": True, "humidity_min": 35, "humidity_max": 65, "minutes": 1,
}


def load(name):
    spec = spec_from_file_location("_watch_test." + name, ROOT / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


monitoring = load("monitoring")


def state(value, **attrs):
    return Stub(state=str(value), attributes=attrs)


def temperature(value, unit="°C"):
    return state(value, device_class="temperature", unit_of_measurement=unit)


def humidity(value):
    return state(value, device_class="humidity", unit_of_measurement="%")


class NightLight(unittest.TestCase):
    def test_fade_only_for_steady_light_on_either_camera_profile(self):
        for effect in (None, "Steady", "Постоянный свет", "Candle"):
            timer = monitoring._Timer(0, 1, 1, entity="light.demo")
            self.assertEqual(timer.brightness(state("on", brightness=200, effect=effect), 30),
                             None if effect == "Candle" else 100)


class Battery(unittest.TestCase):
    def test_local_threshold_does_not_follow_replaced_camera(self):
        events = load("events")
        options = {"monitor": {SLOT: {"binding": RECORD, "status": {"battery": 35}}}}
        level = events._threshold(options, SLOT, RECORD, 20)
        self.assertEqual(events._low_battery(40, 35, "off", level), 35)
        self.assertEqual(events._low_battery(11, 10, "off", level), 10)
        self.assertIsNone(events._low_battery(40, 35, "on", level))
        self.assertEqual(events._threshold(options, SLOT, {"entry": "other"}, 20), 20)
        self.assertEqual(events._threshold(options, "VRC400", RECORD, 20), 20)
        self.assertEqual(events._threshold({}, SLOT, RECORD, 20), 20)


class Options(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        flow = load_options().config_flow.MonitorOptions()
        flow.config_entry = Stub(
            data={"cameras": {"RV100": {}, SLOT: RECORD}},
            options={"monitor": {"RV100": {"binding": {}}}, "phones": ["keep"]},
        )
        self.row = Stub(id="ref", entity_id="sensor.bed", disabled_by=None)
        registry = Stub(async_get=lambda eid: self.row if eid in ("sensor.bed", "ref") else None)
        flow.hass = Stub(data={}, registry=registry, states=Stub(get=lambda _: temperature(21)))
        self.flow = flow
        step = await flow.async_step_monitor({"slot": SLOT})
        self.assertIn("monitor_timers", step["menu_options"])

    async def test_external_sensor_keeps_identity_and_other_settings(self):
        save = self.flow.async_step_monitor_climate
        current = dict(CLIMATE, temperature_source="sensor.bed")
        saved = (await save(current))["data"]
        self.assertEqual(saved["phones"], ["keep"])
        self.assertIn("RV100", saved["monitor"])
        self.assertEqual(saved["monitor"][SLOT]["binding"], RECORD)
        self.assertEqual(saved["monitor"][SLOT]["climate"]["temperature_source"], "ref")
        self.assertNotIn(SLOT, self.flow.config_entry.options["monitor"])
        for bad in ({"humidity_source": "sensor.bed"}, {"temperature_source": "sensor.missing"},
                    {"humidity_max": 39}, {"temperature_min": 25}, {"minutes": 1.2}):
            self.assertTrue((await save({**current, **bad}))["errors"])

    async def test_only_battery_cameras_allow_threshold(self):
        status = self.flow.async_step_monitor_status
        self.assertIn("power", (await status())["data_schema"])
        self.assertIn("battery", (await status())["data_schema"])
        self.assertTrue((await status({"battery": 9, "seconds": 90}))["errors"])
        data = (await status({"battery": 35, "seconds": 90}))["data"]
        self.assertEqual(data["monitor"][SLOT]["status"]["battery"], 35)
        await self.flow.async_step_monitor({"slot": "RV100"})
        self.assertNotIn("battery", (await status())["data_schema"])
        self.assertNotIn("power", (await status())["data_schema"])

    async def test_timer_fields_and_saves_for_both_camera_models(self):
        timers = self.flow.async_step_monitor_timers
        prefs = self.flow.config_entry.options
        prefs["monitor"]["RV100"].update(
            timers={"nightlight": 30, "fade": 5, "lullaby": 15}, status={"onvif": True}
        )
        before = deepcopy(prefs)
        for slot in ("RV100", SLOT):
            await self.flow.async_step_monitor({"slot": slot})
            schema = (await timers())["data_schema"]
            self.assertEqual(set(schema), {"nightlight", "lullaby", "navigation"})
            for night, music in ((0, 0), (720, 1), (25, 720)):
                with self.subTest(slot=slot, nightlight=night, lullaby=music):
                    # An old form may still submit fade. It must neither create
                    # a new preference nor replace a value on an older camera.
                    payload = dict(nightlight=night, lullaby=music)
                    result = await timers(payload)
                    expected = deepcopy(before)
                    camera = expected["monitor"].setdefault(slot, {"binding": RECORD})
                    camera.setdefault("timers", {}).update(nightlight=night, lullaby=music)
                    self.assertEqual(result["data"], expected)
                    self.assertEqual((await timers({**payload, "fade": 61}))["data"], expected)
                    self.assertEqual(prefs, before)

    async def test_timer_validation_and_stale_flow(self):
        timers = self.flow.async_step_monitor_timers
        for key in ("nightlight", "lullaby"):
            for invalid in (-1, 721, 3.3, True, "10", None):
                with self.subTest(key=key, value=invalid):
                    result = await timers({"nightlight": 0, "lullaby": 0, key: invalid})
                    self.assertEqual(result["errors"], {key: "monitor_value"})
                    self.assertNotIn("fade", result["data_schema"])
        self.flow.config_entry.options = {"phones": ["changed"]}
        self.assertEqual((await timers())["reason"], "changed")


class Runtime(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = 0
        self.epoch = 1700000000
        self.clock = patch.object(monitoring, "time", Stub(time=lambda: self.epoch + self.now))
        self.clock.start()
        self.addCleanup(self.clock.stop)
        self.storage = {}

        async def save(data):
            self.storage = data

        self.store = Stub(async_load=AsyncMock(side_effect=lambda: self.storage),
                          async_save=AsyncMock(side_effect=save), async_delay_save=Mock())
        self.talking = False
        self.roles = dict(nightlight="light.n", lullaby="switch.l", privacy="switch.p",
                          onvif="binary_sensor.video", powered="binary_sensor.power",
                          temperature="sensor.t", humidity="sensor.h")
        self.states = {
            "camera.video": state("idle"), "number.speaker": state(2),
            "binary_sensor.video": state("on"), "switch.p": state("off"),
            "sensor.t": temperature(21), "sensor.h": humidity(55),
            "switch.l": state("off"), "light.n": state("off"),
        }
        self.rows = {key: Stub(id=key, entity_id=eid, disabled_by=None) for key, eid in
                     (("video", "camera.video"), ("speaker", "number.speaker"), ("external", "sensor.bed"))}
        for key in ("nightlight", "lullaby", "privacy"):
            self.rows[self.roles[key]] = Stub(id=key, entity_id=self.roles[key], disabled_by=None)
        with patch.dict(sys.modules, {"_watch_test.camera_slots": load("camera_slots")}):
            self.recipients = load("recipients")
        self.recipients.push_monitor = AsyncMock()
        self.selection = self.recipients.ALL
        self.phones = [{"phone": "a", "label": "A", "entry": "a", "owner": None}]
        for ref in ("a", "b"):
            eid = "notify." + ref
            self.rows[ref] = Stub(id=ref, entity_id=eid, platform="mobile_app",
                                  disabled_by=None, config_entry_id=ref)
            self.states[eid] = state("unknown")
        self.push = AsyncMock()
        self.command = AsyncMock()
        self.stop_listeners = [Mock() for _ in range(4)]
        self.hass = Stub(
            loop=Stub(time=lambda: self.now), bus=Stub(async_listen=self.listen),
            states=Stub(get=self.states.get), services=Stub(async_call=self.command),
            async_create_task=asyncio.create_task, is_stopping=False, config=Stub(language="en"),
        )
        self.manager = Stub(
            available=True, is_talking=lambda _slot: self.talking, targets=Mock(),
            notification_mode=Stub(async_deliver_monitor=self.push, _active=lambda: self.selection),
        )

    def listen(self, event, callback):
        self.refresh = callback
        return self.stop_listeners[0]

    def track(self, hass, ids, callback):
        self.change = callback
        self.ids = ids
        return self.stop_listeners[1]

    def track_tick(self, hass, callback, interval):
        self.tick = callback
        return self.stop_listeners[2]

    def start(self, hass, callback):
        callback(hass)
        return self.stop_listeners[3]

    async def setup(self, *, automatic=True, **prefs):
        self.entry = Stub(entry_id="monitor", data={"cameras": {SLOT: RECORD}}, options={"phones": self.phones, "monitor": {
            SLOT: {"binding": dict(RECORD), **prefs},
        }})
        if not automatic:
            self.entry.options.pop("monitor")
        if self.manager.notification_mode:
            self.manager.notification_mode._prefs = self.entry.options

        def update(entry, *, options):
            entry.options = options
            return True

        self.hass.config_entries = Stub(async_update_entry=Mock(side_effect=update))
        registry = Stub(async_get=lambda _: Stub(async_get=self.rows.get),
                        EVENT_ENTITY_REGISTRY_UPDATED="update")
        deps = {
            "homeassistant.core": Stub(callback=lambda fn: fn, async_noop=lambda: None),
            "homeassistant.helpers": Stub(entity_registry=registry),
            "homeassistant.helpers.start": Stub(async_at_started=self.start),
            "homeassistant.helpers.event": Stub(async_track_state_change_event=self.track,
                                                 async_track_time_interval=self.track_tick),
            "homeassistant.helpers.storage": Stub(Store=lambda *a, **k: self.store),
            "_watch_test.settings": Stub(DOMAIN="ramili_talk"),
            "_watch_test.camera_slots": load("camera_slots"),
            "_watch_test.recipients": self.recipients,
            "_watch_test.roles": Stub(dashboard_entities=lambda *args: self.roles),
            "_watch_test.transport": Stub(LanError=ValueError),
        }
        with patch.dict(sys.modules, deps):
            self.stop = await monitoring.setup_monitoring(self.hass, self.entry, self.manager)
        self.addCleanup(self.stop)

    def set(self, eid, new):
        old = self.states.get(eid)
        self.states[eid] = new
        if eid in self.ids:
            self.change(Stub(data=dict(entity_id=eid, old_state=old, new_state=new)))

    async def advance(self, now):
        self.now = now
        self.tick()
        await asyncio.sleep(0)

    async def restart(self, elapsed, **prefs):
        await self.manager.flush_timers()
        self.stop()
        self.epoch += self.now + elapsed
        self.now = 0  # HA restart resets the loop clock but not the wall clock.
        await self.setup(**prefs)
        await asyncio.sleep(0)

    async def test_menu_sets_duration_before_playback_without_turning_music_on(self):
        self.manager.notification_mode = None
        await self.setup(automatic=False)
        timer = self.manager.lullaby_timers[SLOT]
        self.assertEqual(timer(default_minutes=720), {"remaining": 0, "default_minutes": 720})
        self.assertEqual(self.entry.options["monitor"][SLOT],
                         {"binding": RECORD, "timers": {"lullaby": 720}})
        self.assertEqual(timer(default_minutes=1), {"remaining": 0, "default_minutes": 1})
        self.store.async_delay_save.assert_not_called()
        await self.advance(300)
        self.command.assert_not_awaited()
        self.set("switch.l", state("on"))
        with self.assertRaisesRegex(ValueError, "timer_unavailable"):
            timer(default_minutes=0)
        self.assertEqual(timer(), {"remaining": 60, "default_minutes": 1})
        await self.advance(359)
        self.command.assert_not_awaited()
        await self.advance(360)
        self.command.assert_awaited_once_with(
            "switch", "turn_off", {}, target={"entity_id": "switch.l"}, blocking=True)
        self.set("switch.l", state("off"))
        self.assertEqual(timer(default_minutes=0), {"remaining": 0, "default_minutes": 0})
        self.stop_listeners[2].assert_called_once()
        self.set("switch.l", state("on"))
        self.assertEqual(timer()["remaining"], 0)
        self.assertEqual(timer(2), {"remaining": 120, "default_minutes": 0})

    async def test_menu_preserves_other_options_running_night_light_and_delivery(self):
        await self.setup(timers={"nightlight": 1, "fade": 0, "lullaby": 10},
                         status={"actions": True}, climate=CLIMATE)
        before = self.entry.options
        before["monitor"]["RV100"] = {"timers": {"lullaby": 3}}
        before.update(revision="unchanged", phone_rules={"a": {"pause_until": 123}})
        snapshot = deepcopy(before)
        self.set("light.n", state("on", brightness=200))
        await self.advance(10)
        timer = self.manager.lullaby_timers[SLOT]
        self.assertEqual(timer(default_minutes=15)["default_minutes"], 15)
        self.assertEqual(timer(default_minutes=15)["default_minutes"], 15)
        self.hass.config_entries.async_update_entry.assert_called_once()
        self.assertEqual(before, snapshot)
        snapshot["monitor"][SLOT]["timers"]["lullaby"] = 15
        self.assertEqual(self.entry.options, snapshot)
        self.assertIs(self.manager.notification_mode._prefs, self.entry.options)
        await self.advance(60)
        self.command.assert_awaited_once_with(
            "light", "turn_off", {}, target={"entity_id": "light.n"}, blocking=True)
        self.set("switch.l", state("on"))
        self.assertEqual(timer(), {"remaining": 900, "default_minutes": 15})
        self.assertEqual(timer(2), {"remaining": 120, "default_minutes": 15})
        self.set("switch.l", state("off"))
        self.set("switch.l", state("on"))
        self.assertEqual(timer()["remaining"], 900)
        await self.restart(30, **self.entry.options["monitor"][SLOT])
        self.assertEqual(self.manager.lullaby_timers[SLOT](), {"remaining": 870, "default_minutes": 15})

    async def test_menu_rejects_stale_unavailable_or_ambiguous_defaults(self):
        await self.setup(automatic=False)
        timer = self.manager.lullaby_timers[SLOT]
        for value in (True, False, -1, 0.1, 721, "5"):
            with self.assertRaisesRegex(ValueError, "timer_unavailable"):
                timer(default_minutes=value)
        with self.assertRaises(ValueError):
            timer(0, default_minutes=1)
        for eid in ("switch.l", "switch.p"):
            for unavailable in (state("on"), state("unavailable"), state("off", restored=True)):
                self.states[eid] = unavailable
                with self.assertRaises(ValueError):
                    timer(default_minutes=15)
            self.states[eid] = state("off")
            self.rows[eid].disabled_by = "user"
            with self.assertRaises(ValueError):
                timer(default_minutes=15)
            self.rows[eid].disabled_by = None
        self.talking = True
        with self.assertRaises(ValueError):
            timer(default_minutes=15)
        self.talking = False
        self.roles["lullaby"] = "switch.renamed"
        with self.assertRaises(ValueError):
            timer(default_minutes=15)
        self.roles["lullaby"] = "switch.l"
        self.entry.options = {**self.entry.options, "revision": "new-phones"}
        with self.assertRaises(ValueError):
            timer(default_minutes=15)
        self.hass.config_entries.async_update_entry.assert_not_called()
        self.command.assert_not_awaited()

    async def test_one_off_requires_playback_and_does_not_change_the_defaults(self):
        await self.setup(automatic=False)
        timer = self.manager.lullaby_timers[SLOT]
        self.assertEqual(timer(None), {"remaining": 0, "default_minutes": 0})
        with self.assertRaisesRegex(ValueError, "timer_unavailable"):
            timer(5)
        self.set("switch.l", state("on"))
        for value in (True, False, -1, 0.1, 181, "5"):
            with self.assertRaisesRegex(ValueError, "timer_unavailable"):
                timer(value)
        self.assertEqual(timer(180)["remaining"], 10800)
        self.store.async_delay_save.assert_called_once()
        await self.advance(20)
        self.assertEqual(timer(None)["remaining"], 10780)
        self.assertEqual(timer(1)["remaining"], 60)
        self.assertEqual(timer(0)["remaining"], 0)
        self.assertEqual(self.states["switch.l"].state, "on")
        await self.advance(100)
        self.command.assert_not_awaited()
        timer(1)
        await self.advance(160)
        self.command.assert_awaited_once_with(
            "switch", "turn_off", {}, target={"entity_id": "switch.l"}, blocking=True)
        self.assertNotIn("monitor", self.entry.options)
        self.assertEqual(timer(None)["remaining"], 0)

    async def test_unbounded_slot_numbers_are_independent(self):
        with patch.dict(globals(), SLOT="VRC400_17"):
            await self.setup(automatic=False)
            self.set("switch.l", state("on"))
            self.manager.lullaby_timers[SLOT](1)
            await self.manager.flush_timers()
            self.assertEqual(list(self.storage), [SLOT])
        await self.restart(10, automatic=False)
        await self.manager.flush_timers()
        self.assertEqual(self.storage, {})
        self.assertEqual(self.manager.lullaby_timers[SLOT](None)["remaining"], 0)
        self.command.assert_not_awaited()

    async def test_manual_cancellation_for_this_playback_only(self):
        await self.setup(timers={"lullaby": 720})
        timer = self.manager.lullaby_timers[SLOT]
        self.set("switch.l", state("on"))
        self.assertEqual(timer(None), {"remaining": 43200, "default_minutes": 720})
        timer(0)
        await self.restart(1000, timers={"lullaby": 720})
        timer = self.manager.lullaby_timers[SLOT]
        self.assertEqual(timer(None)["remaining"], 0)
        self.set("switch.l", state("off"))
        self.set("switch.l", state("on"))
        self.assertEqual(timer(None)["remaining"], 43200)
        self.assertEqual(timer(5)["remaining"], 300)
        self.set("switch.l", state("off"))
        await self.advance(301)
        self.command.assert_not_awaited()
        self.assertEqual(self.store.async_delay_save.call_args.args[0](), {})

    async def test_privacy_and_talkback_do_not_allow_arming(self):
        await self.setup(automatic=False)
        timer = self.manager.lullaby_timers[SLOT]
        self.set("switch.l", state("on"))
        self.talking = True
        with self.assertRaises(ValueError):
            timer(2)
        self.talking = False
        timer(1)
        self.set("switch.p", state("on"))
        with self.assertRaises(ValueError):
            timer(2)
        self.set("switch.p", state("off"))
        self.assertEqual(timer(None)["remaining"], 0)
        self.command.assert_not_awaited()

    async def test_manual_timer_survives_reload_across_defaults_and_is_consumed_once(self):
        await self.setup(automatic=False)
        self.set("switch.l", state("on"))
        self.manager.lullaby_timers[SLOT](2)
        await self.advance(20)
        await self.restart(30, timers={"lullaby": 25})
        self.assertEqual(self.manager.lullaby_timers[SLOT](None),
                         {"remaining": 70, "default_minutes": 25})
        await self.advance(69)
        self.command.assert_not_awaited()
        await self.advance(70)
        self.command.assert_awaited_once()
        self.assertEqual(self.storage, {})
        await self.restart(20, timers={"lullaby": 25})
        await self.advance(1501)
        self.command.assert_awaited_once()

    async def test_restart_recovers_deadlines_without_turning_anything_on(self):
        timers = dict(lullaby=2, nightlight=4, fade=3)
        await self.setup(timers=timers)
        self.set("switch.l", state("on"))
        self.set("light.n", state("on", brightness=200))
        await self.advance(15)
        await self.restart(60, timers=timers)
        await self.advance(44)
        self.command.assert_not_awaited()
        await self.advance(45)
        self.assertEqual(self.command.await_args.args[:2], ("switch", "turn_off"))
        await self.restart(30, timers=timers)
        await self.advance(89)
        self.command.assert_awaited_once()
        await self.advance(90)
        self.assertEqual(self.command.await_args.args[:2], ("light", "turn_off"))
        self.assertEqual(self.command.await_count, 2)

    async def test_wait_for_live_state_and_privacy_before_expired_turn_off(self):
        await self.setup(timers={"lullaby": 1})
        self.set("switch.l", state("on"))
        self.states["switch.l"] = state("on", restored=True)
        self.states["switch.p"] = state("unavailable")
        await self.restart(80, timers={"lullaby": 1})
        await self.advance(30)
        self.set("switch.l", state("on"))
        await self.advance(35)
        self.command.assert_not_awaited()
        self.set("switch.p", state("off"))
        await self.advance(36)
        self.command.assert_awaited_once()

    async def test_startup_wait_has_a_deadline(self):
        await self.setup(timers={"lullaby": 1})
        self.set("switch.l", state("on"))
        self.states["switch.l"] = state("unknown")
        await self.restart(40, timers={"lullaby": 1})
        await self.advance(121)
        self.set("switch.l", state("on"))
        await self.advance(122)
        self.command.assert_not_awaited()

    async def test_stale_disabled_or_replaced_timer_does_not_act(self):
        await self.setup(timers={"lullaby": 1})
        self.set("switch.l", state("on"))
        await self.restart(361, timers={"lullaby": 1})
        self.command.assert_not_awaited()
        self.set("switch.l", state("off"))
        self.set("switch.l", state("on"))
        await self.restart(30, timers={"lullaby": 0})
        await self.advance(40)
        self.command.assert_not_awaited()
        self.manager.lullaby_timers[SLOT](1)
        self.rows["switch.l"].id = "replacement"
        await self.restart(30, timers={"lullaby": 0})
        await self.advance(40)
        self.command.assert_not_awaited()
        self.manager.lullaby_timers[SLOT](1)
        await self.manager.flush_timers()
        self.storage[SLOT]["binding"] = {"entry": "another"}
        await self.restart(30, timers={"lullaby": 0})
        await self.advance(40)
        self.command.assert_not_awaited()

    async def test_restart_cannot_repeat_unacknowledged_stop(self):
        await self.setup(timers={"lullaby": 1})
        self.set("switch.l", state("on"))
        self.command.side_effect = TimeoutError
        with self.assertLogs(monitoring._LOGGER, "WARNING"):
            await self.advance(60)
        self.assertEqual(self.storage, {})
        await self.restart(2, timers={"lullaby": 1})
        await self.advance(65)
        self.command.assert_awaited_once()

    async def test_startup_privacy_talkback_and_distinct_links(self):
        self.states["camera.video"] = state("unavailable")
        await self.setup(status=dict(onvif=True, tuya=True, seconds=15))
        await self.advance(59)
        self.set("camera.video", state("idle"))
        await self.advance(60)
        self.set("switch.p", state("on"))
        self.set("camera.video", state("unavailable"))
        await self.advance(120)
        self.set("camera.video", state("idle"))
        self.set("switch.p", state("off"))
        self.talking = True
        self.set("number.speaker", state("unavailable"))
        await self.advance(180)
        self.talking = False
        self.set("number.speaker", state("3"))
        await self.advance(200)
        self.push.assert_not_awaited()
        self.set("camera.video", state("unavailable"))
        await self.advance(214)
        self.push.assert_not_awaited()
        self.set("number.speaker", state("unknown"))
        await self.advance(215)
        self.assertEqual(self.push.await_args.args[:3], (SLOT, "connectivity", "ONVIF"))
        await self.advance(230)
        self.assertEqual(self.push.await_args.args[2], "Tuya Local")
        self.set("camera.video", state("idle"))
        await self.advance(241)
        self.set("camera.video", state("unavailable"))
        await self.advance(255)
        self.assertEqual(self.push.await_count, 2)
        self.set("camera.video", state("idle"))
        self.set("number.speaker", state(2))
        await self.advance(270)
        await self.advance(310)
        self.assertEqual(self.push.await_count, 4)
        self.assertIn("restored", self.push.await_args.args[3])

    async def test_off_or_absent_recipients_do_not_consume_the_alert(self):
        self.selection = self.recipients.OFF
        await self.setup(status=dict(onvif=True, seconds=15))
        self.set("camera.video", state("unavailable"))
        await self.advance(60)
        await self.advance(90)
        self.selection = self.recipients.HOME
        await self.advance(120)
        self.selection = self.recipients.ALL
        self.states["notify.a"] = state("unavailable")
        await self.advance(140)
        self.push.assert_not_awaited()
        self.states["notify.a"] = state("unknown")
        await self.advance(150)
        await self.advance(166)
        self.push.assert_awaited_once()
        self.assertIn("lost", self.push.await_args.args[3])

    async def test_no_recovery_to_a_new_recipient(self):
        self.phones.append({"phone": "b", "label": "B", "entry": "b", "owner": None})
        self.selection = "Только A"
        await self.setup(status=dict(onvif=True, seconds=15))
        self.set("camera.video", state("unavailable"))
        await self.advance(60)
        await self.advance(80)
        self.selection = self.recipients.ALL
        self.set("camera.video", state("idle"))
        await self.advance(100)
        self.push.assert_not_awaited()
        calls = self.recipients.push_monitor.await_args_list
        self.assertEqual(len(calls), 2)
        for call in calls:
            self.assertEqual(call.args[2]["phones"], self.phones[:1])
        self.assertIn("restored", calls[-1].args[6])

    async def test_missing_privacy_prevents_start_and_cancels_pending_commands(self):
        await self.setup(timers=dict(nightlight=1, fade=1, lullaby=1))
        self.set("switch.p", state("unknown"))
        self.set("switch.l", state("on"))
        self.set("switch.p", state("off"))
        await self.advance(70)
        self.command.assert_not_awaited()
        self.set("light.n", state("on", brightness=200))
        self.now = 100
        self.tick()
        self.states["switch.p"] = state("unavailable")
        await asyncio.sleep(0)
        await self.advance(135)
        self.set("switch.p", state("off"))
        await self.advance(200)
        self.command.assert_not_awaited()
        self.roles.pop("privacy")
        self.refresh()
        self.set("switch.l", state("off"))
        self.set("switch.l", state("on"))
        await self.advance(300)
        self.command.assert_not_awaited()

    async def test_power_needs_known_supply_and_a_sustained_real_change(self):
        eid = "binary_sensor.power"
        self.states[eid] = state("off")
        await self.setup(status=dict(power=True, seconds=15))
        await self.advance(60)
        await self.advance(100)
        self.set(eid, state("on"))
        await self.advance(130)
        self.set(eid, state("unavailable"))
        await self.advance(170)
        self.set(eid, state("off"))
        await self.advance(181)
        self.set(eid, state("on"))
        await self.advance(200)
        self.push.assert_not_awaited()
        self.set(eid, state("off"))
        await self.advance(215)
        self.push.assert_awaited_once()
        self.assertEqual(self.push.await_args.args[:3], (SLOT, "connectivity", "External power"))
        self.set(eid, state("unknown"))
        await self.advance(250)
        self.set(eid, state("on"))
        await self.advance(260)
        self.push.assert_awaited_once()
        await self.advance(270)
        self.assertEqual(self.push.await_count, 2)
        self.assertIn("restored", self.push.await_args.args[3])

    async def test_external_sensor_hysteresis_changes_and_no_fallback(self):
        self.states["sensor.bed"] = temperature(86, "°F")
        self.states["sensor.t"] = temperature(-9)
        await self.setup(climate=dict(CLIMATE, temperature_source="external"))
        await self.advance(60)
        await self.advance(120)
        self.assertIn("30.0 °C", self.push.await_args.args[3])
        self.set("sensor.bed", temperature(25.5))
        await self.advance(190)
        self.push.assert_awaited_once()
        self.set("sensor.bed", temperature(25))
        await self.advance(250)
        self.assertIn("back in range", self.push.await_args.args[3])
        self.rows.pop("external")
        self.refresh()
        await self.advance(320)
        self.assertEqual(self.push.await_count, 2)
        self.set("sensor.h", humidity(25))
        await self.advance(360)
        self.set("sensor.h", humidity("nan"))
        await self.advance(420)
        self.assertEqual(self.push.await_count, 2)
        self.set("sensor.h", humidity(30))
        await self.advance(480)
        self.assertIn("below", self.push.await_args.args[3])
        self.set("sensor.h", humidity(37))
        await self.advance(550)
        self.assertEqual(self.push.await_count, 3)
        self.set("sensor.h", humidity(38))
        await self.advance(610)
        self.assertEqual(self.push.await_count, 4)

    async def test_timers_need_real_turn_on_no_phone_required(self):
        self.states["switch.l"] = state("on")
        self.manager.notification_mode = None
        await self.setup(timers=dict(nightlight=2, fade=1, lullaby=1))
        await self.advance(100)
        self.set("switch.l", state("unavailable"))
        self.set("switch.l", state("on"))
        await self.advance(180)
        self.command.assert_not_awaited()
        self.set("switch.l", state("off"))
        self.set("switch.l", state("on"))
        self.set("light.n", state("on", brightness=200))
        await self.advance(240)
        self.assertEqual(self.command.await_args.args[:2], ("switch", "turn_off"))
        await self.advance(270)
        self.assertEqual(self.command.await_args.args, ("light", "turn_on", {"brightness": 100}))
        self.set("light.n", state("on", brightness=175))
        await self.advance(285)
        self.assertEqual(self.command.await_count, 2)
        await self.advance(300)
        self.assertEqual(self.command.await_args.args, ("light", "turn_off", {}))
        await self.advance(600)
        self.assertEqual(self.command.await_count, 3)

    async def test_cancel_before_write_unload_and_replaced_pair(self):
        await self.setup(timers=dict(nightlight=1, fade=1, lullaby=1))
        self.set("light.n", state("on", brightness=220))
        self.now = 30
        self.tick()
        self.set("light.n", state("off"))
        await self.advance(60)
        self.set("switch.l", state("on"))
        self.entry.data = {"cameras": {SLOT: dict(RECORD, entry="replacement")}}
        await self.advance(120)
        self.stop()
        self.stop()
        for listener in self.stop_listeners:
            listener.assert_called_once()
        await self.advance(180)
        self.command.assert_not_awaited()

    async def test_deleted_timer_and_stale_bindings_do_nothing(self):
        await self.setup(binding={"entry": "another"}, timers={"nightlight": 10})
        self.assertFalse(hasattr(self, "tick"))
        await self.setup(timers={"nightlight": 0, "lullaby": 0})
        self.assertFalse(hasattr(self, "tick"))


if __name__ == "__main__":
    unittest.main()
