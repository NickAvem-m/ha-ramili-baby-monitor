"""Offline regression tests for RamiliCoordinator, with in-memory HA and audio peers.

Run with Python 3.11+ and the standard library. The actual network transport,
pairing code, HA services, device storage and real credentials are never used.
"""
import asyncio
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "custom_components" / "ramili_talk" / "__init__.py"
CAMERA = "camera.demo"
VOLUME = "number.demo_speaker"
ENTRY_STATES = Stub(LOADED="loaded", NOT_LOADED="off", SETUP_RETRY="retry", SETUP_ERROR="error")


class SessionError(Exception):
    """Stand-in for transport errors."""


def load_session(peer):
    """Import the production session manager, substituting all external modules."""
    name = "_ramili_session_under_test"
    spec = spec_from_file_location(name, SOURCE)
    module = module_from_spec(spec)
    dependencies = {
        name: module,
        name + ".settings": Stub(DOMAIN="ramili_talk", MODELS=("RV100", "VRC400"), resolve=None, integration_title=None),
        name + ".pairing": Stub(Pairing=None, PairingError=SessionError),
        name + ".transport": Stub(LanError=SessionError, LanTalk=lambda *a, **kw: peer),
        "voluptuous": Stub(),
        "homeassistant.auth.permissions.const": Stub(POLICY_CONTROL="control"),
        "homeassistant.components": Stub(websocket_api=None),
        "homeassistant.config_entries": Stub(ConfigEntryState=ENTRY_STATES),
        "homeassistant.const": Stub(EVENT_HOMEASSISTANT_STOP="stop"),
        "homeassistant.helpers": Stub(
            config_validation=Stub(config_entry_only_config_schema=lambda domain: None),
            entity_registry=Stub(async_get=lambda hass: hass.registry),
        ),
        "homeassistant.helpers.storage": Stub(Store=lambda *a, **kw: None),
    }
    with patch.dict(sys.modules, dependencies):
        spec.loader.exec_module(module)
    return module.RamiliCoordinator


class Peer:
    def __init__(self, fault):
        self.fault = fault
        self.closed = asyncio.Event()
        self.offered = asyncio.Event()
        self.release = asyncio.Event()
        self.close_count = 0

    async def offer(self, _sdp):
        self.offered.set()
        if self.fault == "offer":
            raise SessionError("offer_failed")
        if self.fault == "cancel":
            await self.release.wait()
        return {"sdp": "test"}

    async def speaker(self, _enabled):
        if self.fault == "speaker":
            raise SessionError("speaker_failed")

    async def close(self):
        self.close_count += 1
        self.closed.set()
        if self.fault == "close":
            raise RuntimeError("close_failed")


class Rig:
    """Only number.set_value is emulated. Record unsafe writes despite error handling."""

    def __init__(self, initial=3, *, model="RV100", fault="", fallback=False, volumes=None):
        self.loop = asyncio.get_running_loop()
        self.model = model
        self.fault = fault
        self.entity = VOLUME
        self.events = []
        self.writes = []
        self.errors = []
        self.paused = False
        self.is_stopping = False
        self.lock = asyncio.Lock()
        self.peer = Peer(fault)
        self.entry = Stub(entry_id="demo", state="loaded", disabled_by=None, domain="tuya_local")
        self.item = Stub(platform="tuya_local", config_entry_id="demo", disabled_by=None)
        if fault == "wrong_entry":
            self.item.config_entry_id = "other"
        if fault == "disabled":
            self.item.disabled_by = "user"
        self.registry = Stub(async_get=lambda eid: self.item if eid == self.entity else None)
        self.config_entries = Stub(
            async_get_entry=lambda key: self.entry if key == "demo" else None,
            async_unload=self.unload,
            async_setup=self.setup,
        )
        self.set_state(initial)
        self.states = Stub(get=lambda eid: self.state if eid == self.entity else None)
        self.services = Stub(async_call=self.write)
        self.conn = Stub(
            subscriptions={},
            user=Stub(id="demo", is_admin=False, permissions=Stub(check_entity=self.allowed)),
        )
        device = Stub(unique_id="unit", pause=self.pause, resume=self.resume)
        self.data = {"tuya_local": {} if fallback else {
            "unit": {"device": device, "tuyadevice": Stub(parent=None, socket=None),
                     "tuyadevicelock": self.lock},
        }}
        targets = {"volume": self.entity, "camera": CAMERA}
        talk_class = load_session(self.peer)
        self.talk = talk_class(self, {"cameras": {model: targets}}, volumes)
        self.talk.targets = lambda _model: targets
        self.talk.profile = lambda _model: dict(uid=None, auth=None, moto_id=None)
        self.talk.camera = lambda _model: (self.entry, dict(device_id="unit", host=None, local_key=None))
        self.request = dict(type="ramili_talk/open", model=model, sdp="test")

    def allowed(self, eid, policy):
        if policy != "control" or eid not in (CAMERA, self.entity):
            self.errors.append("unexpected permission check")
            return False
        return self.fault != ("deny_camera" if eid == CAMERA else "deny_volume")

    def async_create_background_task(self, coro, name=None):
        return asyncio.create_task(coro, name=name)

    def set_state(self, value):
        self.state = Stub(state=str(value), entity_id=self.entity) if value is not None else None

    def pause(self):
        self.events.append("pause")
        self.paused = True

    def resume(self):
        self.events.append("resume")
        self.paused = False

    async def unload(self, key):
        self.events.append("unload")
        self.entry.state = "off"
        return True

    async def setup(self, key):
        self.events.append("setup")
        self.entry.state = "loaded"
        return True

    async def write(self, domain, service, service_data=None, blocking=False, *, target=None, **kw):
        data = service_data or {}
        if self.lock.locked() or self.paused or self.entry.state != "loaded":
            self.errors.append("write while connection reserved")
        if (domain, service) != ("number", "set_value") or not blocking:
            self.errors.append("unexpected service or blocking mode")
        if (target or data).get("entity_id") != self.entity:
            self.errors.append("wrong volume entity")
        level = data["value"]
        self.writes.append(level)
        self.events.append(level)
        if self.fault == "retry" and len(self.writes) == 2:
            raise RuntimeError("temporary write failure")
        if self.fault == "delayed":
            self.loop.call_later(0.14, self.set_state, level)
        elif self.fault == "lost_ack" and level == 7:
            self.loop.call_later(0.95, self.set_state, level)
        else:
            self.set_state(level)

    async def open(self):
        result = await self.talk.handle(self.conn, self.request)
        self.session = result["session"]

    async def command(self, name):
        return await self.talk.handle(self.conn, dict(type="ramili_talk/" + name, session=self.session))


class TalkSession(unittest.IsolatedAsyncioTestCase):
    async def finish(self, rig, expected):
        await asyncio.wait_for(rig.talk.worker, timeout=8)
        self.assertEqual(rig.errors, [])
        self.assertEqual(rig.writes, expected)
        self.assertFalse(rig.lock.locked())
        self.assertFalse(rig.paused)
        self.assertEqual(rig.entry.state, "loaded")
        self.assertEqual(rig.peer.close_count, 1)
        self.assertFalse(rig.conn.subscriptions)
        self.assertIsNone(rig.talk.call)

    async def test_threshold_and_missing_levels_on_both_models(self):
        async def run(model, initial):
            rig = Rig(initial, model=model)
            await rig.open()
            change = isinstance(initial, int) and 1 <= initial < 7
            self.assertEqual(rig.writes, [7] if change else [])
            await rig.command("speaker")
            await rig.command("close")
            await self.finish(rig, [7, initial] if change else [])
            expected = [7, "pause", "resume", initial] if change else ["pause", "resume"]
            self.assertEqual(rig.events, expected, (model, initial))

        levels = [*range(12), 2.5, None, "unknown", "unavailable"]
        await asyncio.gather(*(run(m, n) for m in ("RV100", "VRC400") for n in levels))

    async def test_independent_minimum_levels_and_disabled_boost(self):
        async def run(model, initial, levels, expected):
            rig = Rig(initial, model=model, volumes=levels)
            await rig.open()
            self.assertEqual(rig.writes, expected[:1])
            await rig.command("close")
            await self.finish(rig, expected)

        levels = {"RV100": 4, "VRC400": 10}
        await asyncio.gather(
            run("RV100", 3, levels, [4, 3]),
            run("RV100", 4, levels, []),
            run("RV100", 5, levels, []),
            run("VRC400", 8, levels, [10, 8]),
            run("VRC400", 2, {"RV100": 8}, [7, 2]),
            *(run("RV100", 1, {"RV100": v}, []) for v in (0, 1, -1, 11, 5.5, True, "7", None)),
        )

    async def test_user_change_to_old_default_survives_custom_minimum(self):
        rig = Rig(2, volumes={"RV100": 9})
        await rig.open()
        rig.set_state(7)
        await rig.command("close")
        await self.finish(rig, [9])
        self.assertEqual(rig.state.state, "7")

    async def test_manual_changes_survive(self):
        for level in (2, 8):
            rig = Rig()
            await rig.open()
            rig.set_state(level)
            await rig.command("close")
            await self.finish(rig, [7])
            self.assertEqual(rig.state.state, str(level))

    async def test_access_and_ownership(self):
        denied = Rig(fault="deny_camera")
        with self.assertRaisesRegex(SessionError, "forbidden"):
            await denied.open()
        self.assertEqual(denied.events, [])
        self.assertFalse(denied.conn.subscriptions)
        for fault in ("deny_volume", "wrong_entry", "disabled"):
            rig = Rig(fault=fault)
            await rig.open()
            await rig.command("close")
            await self.finish(rig, [])

    async def test_target_visibility(self):
        for fault, expected in (
            ("deny_camera", {}),
            ("deny_volume", {"RV100": {"camera": CAMERA}}),
            ("", {"RV100": {"camera": CAMERA, "volume": VOLUME}}),
        ):
            rig = Rig(fault=fault)
            visible = await rig.talk.handle(rig.conn, {"type": "ramili_talk/targets"})
            self.assertEqual(visible, expected)
            self.assertFalse(rig.events)
            self.assertFalse(rig.errors)

    async def test_competing_session_and_foreign_close(self):
        rig = Rig()
        await rig.open()
        with self.assertRaisesRegex(SessionError, "busy"):
            await rig.talk.handle(rig.conn, rig.request)
        with self.assertRaisesRegex(SessionError, "closed"):
            await rig.talk.handle(Stub(), dict(type="ramili_talk/close", session=rig.session))
        self.assertTrue(rig.paused)
        await rig.command("close")
        await self.finish(rig, [7, 3])

    async def test_cancel_pending_offer(self):
        rig = Rig(fault="cancel")
        job = asyncio.create_task(rig.open())
        try:
            await asyncio.wait_for(rig.peer.offered.wait(), timeout=3)
        finally:
            job.cancel()
            rig.peer.release.set()
        with self.assertRaises(asyncio.CancelledError):
            await job
        await self.finish(rig, [7, 3])

    async def test_release_on_failure_or_shutdown(self):
        async def run(fault, fallback):
            rig = Rig(fault=fault, fallback=fallback, model="VRC400")
            if fault == "offer":
                # assertRaises clears traceback frames while the worker is
                # still unwinding the exception shared through its future.
                try:
                    await rig.open()
                except SessionError as exc:
                    self.assertEqual(str(exc), "offer_failed")
                else:
                    self.fail("An injected offer failure should abort the call")
            else:
                await rig.open()
                if fault == "speaker":
                    with self.assertRaisesRegex(SessionError, "speaker_failed"):
                        await rig.command("speaker")
                elif fault == "disconnect":
                    rig.conn.subscriptions[rig.session]()
                elif fault == "peer_lost":
                    rig.peer.closed.set()
                elif fault == "shutdown":
                    await rig.talk.shutdown()
                else:
                    await rig.command("close")
            await self.finish(rig, [7, 3])
            actions = ["unload", "setup"] if fallback else ["pause", "resume"]
            self.assertEqual(rig.events, [7, *actions, 3])

        faults = ("offer", "speaker", "disconnect", "peer_lost", "shutdown", "close")
        await asyncio.gather(*(run(f, fallback) for f in faults for fallback in (False, True)))

    async def test_late_reports_and_restore_retry(self):
        async def run(fault):
            rig = Rig(fault=fault)
            await rig.open()
            if fault == "reconnect":
                rig.set_state("unavailable")
                rig.loop.call_later(0.38, rig.set_state, 7)
            await rig.command("close")
            await self.finish(rig, [7, 3, 3] if fault == "retry" else [7, 3])
            self.assertEqual(rig.state.state, "3")

        with self.assertLogs("_ramili_session_under_test", level="WARNING"):
            await asyncio.gather(*(run(f) for f in ("delayed", "lost_ack", "reconnect", "retry")))
