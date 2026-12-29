"""Connect Ramili cameras, set talkback levels and configure notifications."""

from operator import itemgetter
from typing import Any
from uuid import uuid4

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector, EntitySelectorConfig, NumberSelector, NumberSelectorConfig,
    TextSelector, ObjectSelector, ObjectSelectorConfig,
)
import voluptuous as vol

from . import recipients
from .alert_options import AlertOptionsMixin, _navigable, _select
from .monitor_options import MonitorOptionsMixin
from .dashboard_views import dashboard_choices
from .recipients import EVENTS, NO_OWNER, check_label, mobile, person
from .profile_guard import prepare, _ready
from .camera_slots import MODELS, model_for, next_slot, slot_label, valid_slot
from .settings import DOMAIN, form_values, integration_title, make_config, suggestions


class RamiliFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Keep all selected camera pairs in a single entry."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MonitorOptions()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Create one entry for the selected monitors."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is None:
            return await self.async_step_prepare()
        return self._begin()

    async def async_step_prepare(self, user_input=None):
        """Install the packaged resources only after an administrator confirms."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if not await _ready(self.hass):
            return self.async_abort(reason="installing")
        status, files = await self.hass.async_add_executor_job(
            prepare, self.hass.config.config_dir, user_input is not None
        )
        if status == "prepare":
            return self.async_show_form(
                step_id="prepare", data_schema=vol.Schema({}),
                description_placeholders={"files": files},
            )
        if status not in ("manual", "ready"):
            return self.async_abort(reason="prepare_" + status, description_placeholders={"file": files})
        if status == "ready" and not self._has_devices():
            return await self.async_step_connect()
        return self._begin()

    def _has_devices(self):
        return any(
            entry.options.get("type", entry.data.get("type")) in ("ramili_rv100", "ramili_vrc400")
            and not entry.disabled_by
            for entry in self.hass.config_entries.async_entries("tuya_local")
        ) and any(not e.disabled_by for e in self.hass.config_entries.async_entries("onvif"))

    async def async_step_connect(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if self._has_devices():
            return self._begin()
        return self.async_show_form(
            step_id="connect", data_schema=vol.Schema({}),
            errors={"base": "not_connected"} if user_input is not None else {},
        )

    _editing = None
    _original = None

    def _review(self):
        if self._original is not None:
            current = self.hass.config_entries.async_get_entry(self._original.entry_id)
            if (current is not self._original or current.data != self._snapshot):
                return self.async_abort(reason="changed")
            manager = self.hass.data.get(DOMAIN)
            if manager and (manager.call or manager.pair or getattr(manager, "ptz", None)):
                return self.async_abort(reason="session_active")
        return None

    @property
    def _russian(self):
        return self.hass.config.language == "ru"

    def _begin(self, entry=None):
        self._original = entry
        self._snapshot = entry.data if entry else {}
        self._pairs = dict(self._snapshot.get("cameras", {}))
        self._used = set(self._pairs)
        self._editing = None
        if entry:
            return self._list()
        return self._pair_form()

    def _labels(self):
        values = form_values(self.hass, {"cameras": self._pairs})
        return {key: f"{slot_label(key)} · {values.get(key.lower() + '_camera', '—')}"
                for key in self._pairs}

    def _list(self, error=None):
        if blocked := self._review():
            return blocked
        self._editing = None
        actions = ["add_camera", "edit_camera"]
        if len(self._pairs) > 1:
            actions.append("remove_camera")
        actions.append("save_cameras")
        return self.async_show_menu(
            step_id="camera_list", menu_options=actions,
            description_placeholders={"cameras": "  \n".join(self._labels().values()),
                                      "notice": error or ""},
        )

    async def async_step_camera_list(self, user_input=None):
        return self._list()

    async def async_step_reconfigure(self, user_input=None):
        return self._begin(self._get_reconfigure_entry())

    async def async_step_add_camera(self, user_input=None):
        self._editing = None
        return self._pair_form()

    def _pick(self, step, user_input):
        if blocked := self._review():
            return blocked
        if user_input is None:
            labels = {"back": "← К списку" if self._russian else "← Back to list", **self._labels()}
            return self.async_show_form(
                step_id=step, data_schema=vol.Schema({
                    vol.Required("slot", default="back"): _select(labels)
                }),
            )
        slot = user_input.get("slot")
        if slot == "back":
            return self._list()
        if slot not in self._pairs:
            return self.async_abort(reason="changed")
        if step == "remove_camera":
            if len(self._pairs) == 1:
                return self._list()
            del self._pairs[slot]
            return self._list()
        self._editing = slot
        return self._pair_form()

    async def async_step_edit_camera(self, user_input=None):
        return self._pick("edit_camera", user_input)

    async def async_step_remove_camera(self, user_input=None):
        return self._pick("remove_camera", user_input)

    def _pair_form(self, values=None, error=None):
        if blocked := self._review():
            return blocked
        schema = {}
        if self._pairs:
            labels = ({"apply": "Применить", "back": "← К списку без изменений"} if self._russian
                      else {"apply": "Apply", "back": "← Back to list without changes"})
            schema[vol.Required("action", default="apply")] = _select(labels)
        if not self._editing:
            schema[vol.Required("model", default=MODELS[0])] = _select({k: k for k in MODELS})
        schema.update({
            vol.Optional(field): EntitySelector(
                EntitySelectorConfig(filter={"domain": domain, "integration": integration})
            )
            for field, domain, integration in (("camera", "camera", "onvif"),
                                                ("volume", "number", "tuya_local"))
        })
        if values is None:
            values = {}
            view = form_values(self.hass, {"cameras": self._pairs}) if self._editing else suggestions(self.hass)
            choices = [m for m in MODELS if m.lower() + "_camera" in view
                       and not any(model_for(k) == m for k in self._pairs)]
            suggested = self._editing or (choices[0] if len(choices) == 1 else None)
            if suggested:
                values = {k: view.get(suggested.lower() + "_" + k) for k in ("camera", "volume")}
                if not self._editing:
                    values["model"] = suggested
        return self.async_show_form(
            step_id="camera_pair", data_schema=self.add_suggested_values_to_schema(
                vol.Schema(schema), {k: v for k, v in values.items() if v is not None}
            ), errors={"base": error} if error else {},
            description_placeholders={"slot": slot_label(self._editing) if self._editing else
                                      ("Новая камера" if self._russian else "New camera")},
        )

    async def async_step_camera_pair(self, user_input=None):
        if blocked := self._review():
            return blocked
        if user_input is None:
            return self._pair_form()
        if self._pairs and user_input.get("action") == "back":
            return self._list()
        try:
            slot = self._editing or next_slot(user_input.get("model"), self._used)
            if not (user_input.get("camera") and user_input.get("volume")):
                raise ValueError("incomplete_pair")
            inputs = form_values(self.hass, {"cameras": self._pairs})
            inputs.update({slot.lower() + "_" + f: user_input[f] for f in ("camera", "volume")})
            checked = make_config(self.hass, inputs)["cameras"]
            if any(k != slot and checked.get(k) != old for k, old in self._pairs.items()):
                raise ValueError("wrong_device")
        except ValueError as exc:
            return self._pair_form(user_input, str(exc))
        self._pairs[slot] = checked[slot]
        self._used.add(slot)
        return self._list()

    async def async_step_save_cameras(self, user_input=None):
        if blocked := self._review():
            return blocked
        data = {"cameras": self._pairs}
        try:
            if make_config(self.hass, form_values(self.hass, data)) != data:
                raise ValueError("wrong_device")
        except ValueError:
            return self._list("Проверьте привязки камер." if self._russian else "Check camera assignments.")
        entry = self._original
        if entry is None:
            if self._async_current_entries():
                return self.async_abort(reason="single_instance_allowed")
            return self.async_create_entry(title=integration_title(self.hass), data=data)
        if entry.data == data:
            return self.async_abort(reason="unchanged")
        options = dict(entry.options)
        kept = {key for key, record in self._pairs.items()
                if entry.data["cameras"].get(key, {}).get("entry") == record["entry"]}
        for pref in ("camera_names", "talk_volumes", "monitor"):
            if pref in options:
                options[pref] = {k: v for k, v in options[pref].items() if k in kept}
        if options.get("phones"):
            options["revision"] = uuid4().hex[:12]
        return self.async_update_reload_and_abort(entry, data=data, options=options)


class MonitorOptions(AlertOptionsMixin, MonitorOptionsMixin, config_entries.OptionsFlowWithReload):
    """Keep edits separate from one-shot tests, which never save or reload."""

    _snapshot = None
    _test_started = False

    def _guard(self):
        """Stop stale forms from reverting edits or testing a replacement phone."""
        manager = self.hass.data.get(DOMAIN)
        if manager is not None and (manager.call or manager.pair):
            return self.async_abort(reason="session_active")
        current = (self.config_entry.data, self.config_entry.options)
        if self._snapshot is None:
            self._snapshot = current
        elif self._snapshot != current or self._test_started:
            return self.async_abort(reason="changed")
        return None

    async def async_step_init(self, user_input=None):
        if blocked := self._guard():
            return blocked
        return self._settings_menu()

    # HA requires a handler even for read-only result screens. Resuming one
    # without a menu selection must never replay a save or a notification.
    async_step_no_phones = async_step_init
    async_step_no_target = async_step_init
    async_step_no_android = async_step_init
    async_step_choose_phones = async_step_init
    async_step_no_cameras = async_step_init
    async_step_test_accepted = async_step_init
    async_step_test_failed = async_step_init
    async_step_phone_saved = async_step_init

    def _settings_menu(self, status=""):
        return self.async_show_menu(
            step_id="init", description_placeholders={"status": status},
            menu_options=[
                "readiness", "connections", "journal", "phones", "phone", "routing", "appearance",
                "android", "ios", "voice", "quiet", "monitor", "volume",
                "test_notification", "test_voice",
            ],
        )

    def _commit_page(self, options, destination):
        """Apply immediately. Closing the menu later must not lose a saved page."""
        if blocked := self._guard():
            return blocked
        entry = self.config_entry
        if getattr(self.hass.data.get(DOMAIN), "ptz", None):
            return self.async_abort(reason="session_active")
        # Match HA's OptionsFlowWithReload, but keep this options flow open.
        if self.hass.config_entries.async_update_entry(entry, options=options):
            self._snapshot = (entry.data, entry.options)
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
        status = "✓ Сохранено" if self._ru else "✓ Saved"
        if destination == "monitor_setup":
            return self._monitor_menu(status)
        if destination == "phone_saved":
            return self.async_show_menu(
                step_id="phone_saved", menu_options=["phone", "routing", "init"],
            )
        return self._settings_menu(status)

    async def async_step_journal(self, user_input=None):
        """Display accepted camera events independently of phone delivery."""
        if blocked := self._guard():
            return blocked
        from homeassistant.util import dt as dt_util
        from .mobile_actions import journal

        labels = {
            **recipients.EVENTS,
            "frozen": ("Возможно, видео зависло", "Frame may be frozen"),
            "image_failed": ("Кадр недоступен", "Image unavailable"),
            "video_ok": ("Кадры обновляются", "Frames updating"),
        }
        cameras = self.config_entry.data["cameras"]
        rows = []
        for stamp, slot, binding, kind in journal(self.hass, self.config_entry):
            if cameras.get(slot, {}).get("entry") != binding or kind not in labels:
                continue
            moment = dt_util.as_local(dt_util.utc_from_timestamp(stamp)).strftime("%d.%m %H:%M:%S")
            label = labels[kind][not self._ru]
            name = recipients.camera_name(self.config_entry.options, slot)
            rows.append(f"`{moment}` · {name} · {label}")
        empty = "Событий пока нет." if self._ru else "No events yet."
        return self.async_show_menu(
            step_id="journal", menu_options=["journal", "init"],
            description_placeholders={"events": "  \n".join(rows) if rows else empty},
        )

    async def async_step_readiness(self, user_input=None):
        """Show the local setup checks and jump directly to the relevant options."""
        if blocked := self._guard():
            return blocked
        from .readiness import readiness

        return self.async_show_menu(
            step_id="readiness",
            menu_options=["connections", "phones", "routing", "appearance", "test_notification", "init"],
            description_placeholders={"report": readiness(self.hass, self.config_entry)},
        )

    async def async_step_connections(self, user_input=None):
        """Read HA states and the local pairing record without opening a stream."""
        if blocked := self._guard():
            return blocked
        manager = self.hass.data.get(DOMAIN)
        values = form_values(self.hass, self.config_entry.data)
        en = self.hass.config.language != "ru"

        def status(key):
            eid = values.get(key)
            state = self.hass.states.get(eid) if eid else None
            if state is None or state.state in ("unavailable", "unknown"):
                return "check" if en else "проверьте"
            return "available" if en else "доступно"

        rows = []
        for model in self.config_entry.data.get("cameras", {}):
            if not valid_slot(model):
                continue
            prefix = model.lower()
            bound = manager.pairing_status(model) if manager else None
            if bound is None:
                pairing = "check camera pair" if en else "проверьте пару"
            elif bound:
                pairing = "linked" if en else "привязано"
            else:
                pairing = "not linked" if en else "нет привязки"
            rows.append(
                f"**{slot_label(model)}**  \nONVIF · {status(prefix + '_camera')}  \n"
                f"Tuya Local · {status(prefix + '_volume')}  \nSmart Life · {pairing}"
            )
        return self.async_show_menu(
            step_id="connections", menu_options=["readiness", "init"],
            description_placeholders={"cameras": "\n\n".join(rows)},
        )

    def _events(self):
        language = int(self.hass.config.language == "en")
        cameras = self.config_entry.data.get("cameras", {})
        return {key: pair[language] for key, pair in EVENTS.items()
                if key != "battery" or any(model_for(slot) == "VRC400" for slot in cameras)}

    def _streams(self):
        if self.hass.config.language == "en":
            return {"music_stream": "Media", "alarm_stream": "Alarm"}
        return {"music_stream": "Мультимедиа", "alarm_stream": "Будильник"}

    def _update(self, **changes):
        return self.async_create_entry(
            title="", data={**self.config_entry.options, **changes}
        )

    def _camera_fields(self):
        """Keep existing field IDs. Object selectors let HA label any extra slots."""
        fields = {m.lower(): m for m in self.config_entry.data.get("cameras", {}) if valid_slot(m)}
        grouped = any("_" in m and not m.endswith("_2") for m in fields.values())
        return fields, grouped

    @_navigable()
    async def async_step_appearance(self, user_input=None):
        """Customize alert labels and the local notification destination."""
        fields, grouped = self._camera_fields()
        if not fields:
            return self.async_abort(reason="no_cameras")
        prev = self.config_entry.options
        names = prev.get("camera_names", {})
        values = {key: names[model] for key, model in fields.items()
                  if names.get(model) and names[model] != model}
        values["dashboard_path"] = prev.get("dashboard_path") or recipients.clean_path("")
        errors = {}
        if user_input is not None:
            labels = {}
            supplied = user_input.get("names", {}) if grouped else user_input
            for key, model in fields.items():
                try:
                    values[key] = recipients.clean_name(supplied.get(key, ""))
                except ValueError:
                    errors["names" if grouped else key] = "invalid_name"
                    values[key] = supplied.get(key, "")
                else:
                    labels[model] = values[key] or model
            path = user_input.get("dashboard_path", "")
            if path == "manual":
                if not errors:
                    self._manual_labels = labels
                    return await self.async_step_manual_path()
                values["dashboard_path"] = path
            else:
                try:
                    values["dashboard_path"] = recipients.clean_path(path)
                except ValueError:
                    errors["dashboard_path"] = "invalid_path"
                if not errors:
                    return self._update(camera_names=labels, dashboard_path=values["dashboard_path"])
        destinations = await dashboard_choices(self.hass, values["dashboard_path"])
        destinations["manual"] = (
            "Ввести путь вручную…" if self.hass.config.language == "ru" else "Enter a path manually…"
        )
        if grouped:
            controls = {vol.Optional("names"): ObjectSelector(ObjectSelectorConfig(fields={
                key: {"label": slot_label(model), "selector": TextSelector()}
                for key, model in fields.items()
            }))}
            values = {"dashboard_path": values.pop("dashboard_path"), "names": values}
        else:
            controls = {vol.Optional(key): TextSelector() for key in fields}
        controls[vol.Optional("dashboard_path")] = _select(destinations)
        return self.async_show_form(
            step_id="appearance", errors=errors,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(controls), values),
        )

    @_navigable(back="appearance")
    async def async_step_manual_path(self, user_input=None):
        """Only ask for an address if the user explicitly chose manual entry."""
        errors = {}
        if user_input is not None:
            try:
                path = recipients.clean_path(user_input.get("dashboard_path", ""))
            except ValueError:
                errors["dashboard_path"] = "invalid_path"
            else:
                return self._update(camera_names=self._manual_labels, dashboard_path=path)
        values = user_input or {"dashboard_path": self.config_entry.options.get("dashboard_path", "")}
        schema = vol.Schema({vol.Optional("dashboard_path"): TextSelector()})
        return self.async_show_form(
            step_id="manual_path", last_step=True, errors=errors,
            data_schema=self.add_suggested_values_to_schema(schema, values),
        )

    @_navigable()
    async def async_step_volume(self, user_input=None):
        fields, grouped = self._camera_fields()
        if not fields:
            return self.async_abort(reason="no_cameras")
        levels = dict(self.config_entry.options.get("talk_volumes", {}))
        errors = {}
        if user_input is not None:
            supplied = user_input.get("levels", {}) if grouped else user_input
            for key, model in fields.items():
                value = supplied.get(key)
                if type(value) not in (int, float) or value not in range(11):
                    errors["levels" if grouped else key] = "invalid_level"
                else:
                    levels[model] = int(value)
            if not errors:
                return self._update(talk_volumes=levels)
        volume = NumberSelector(NumberSelectorConfig(min=0, max=10, step=1))
        if grouped:
            names = self.config_entry.options.get("camera_names", {})
            defaults = {k: levels.get(m, 7) for k, m in fields.items()}
            schema = vol.Schema({vol.Required("levels", default=defaults):
                ObjectSelector(ObjectSelectorConfig(fields={
                    key: {"label": f"{slot_label(model)} · {names[model]}"
                          if names.get(model) and names[model] != model else slot_label(model),
                          "selector": volume, "required": True}
                    for key, model in fields.items()
                }))})
        else:
            schema = vol.Schema({
                vol.Required(key, default=levels.get(model, 7)): volume
                for key, model in fields.items()
            })
        return self.async_show_form(
            step_id="volume", data_schema=schema, errors=errors, last_step=True,
        )

    @_navigable()
    async def async_step_voice(self, user_input=None):
        prev = self.config_entry.options
        events = {k: v for k, v in self._events().items() if k in prev.get("kinds", ())}
        if not prev.get("phones") or not events:
            return self.async_abort(reason="choose_phones")
        streams = self._streams()
        if user_input is not None:
            kinds = list(dict.fromkeys(user_input.get("voice_kinds", [])))
            stream = user_input.get("voice_stream")
            if not set(kinds).issubset(events) or stream not in streams:
                return self.async_abort(reason="changed")
            if kinds and not self._targets("voice"):
                return self.async_abort(reason="no_android")
            return self._update(voice_kinds=kinds, voice_stream=stream)
        schema = vol.Schema({
            vol.Optional("voice_kinds"): _select(events, multiple=True),
            vol.Required("voice_stream", default=prev.get("voice_stream", "music_stream")):
                _select(streams),
        })
        values = {"voice_kinds": [k for k in prev.get("voice_kinds", ()) if k in events]}
        return self.async_show_form(
            step_id="voice", last_step=True,
            data_schema=self.add_suggested_values_to_schema(schema, values),
        )

    def _targets(self, kind):
        """Only offer saved phones still present under the same registration."""
        registry = er.async_get(self.hass)
        targets = {}
        for phone in self.config_entry.options.get("phones", []):
            row = mobile(registry, phone["phone"], phone["entry"])
            if not row or not (state := self.hass.states.get(row.entity_id)):
                continue
            if state.state == "unavailable":
                continue
            if kind == "voice" and not recipients.can_speak(self.hass, registry, phone):
                continue
            targets[phone["phone"]] = (phone, row.entity_id)
        return targets

    @_navigable(action="send")
    async def async_step_test_notification(self, user_input=None):
        return await self._test("notification", user_input)

    @_navigable(action="send")
    async def async_step_test_voice(self, user_input=None):
        return await self._test("voice", user_input)

    async def _test(self, kind, user_input):
        prefs = self.config_entry.options
        if not prefs.get("phones"):
            return self.async_abort(reason="choose_phones")
        targets = self._targets(kind)
        if not targets:
            return self.async_abort(reason="no_android" if kind == "voice" else "no_target")
        stream = prefs.get("voice_stream", "music_stream")
        scenarios = self._test_events() if kind == "notification" else {}
        scenario = (user_input or {}).get("scenario", "plain")
        errors = {}
        if user_input is None:
            self._offered = (kind, targets)
        elif getattr(self, "_offered", None) != (kind, targets) or user_input.get("phone") not in targets:
            return self.async_abort(reason="changed")
        elif kind == "notification" and scenario not in scenarios:
            return self.async_abort(reason="changed")
        elif user_input.get("confirm") is not True:
            errors["confirm"] = "confirm_test"
        else:
            self._test_started = True
            phone, _ = targets[user_input["phone"]]
            if kind == "notification" and scenario != "plain":
                model, event = scenario.split(":")
                accepted = await recipients.test_event(
                    self.hass, er.async_get(self.hass), prefs, phone, event, model
                )
            else:
                accepted = await recipients.send_test(
                    self.hass, er.async_get(self.hass), phone, kind, stream
                )
            return self.async_abort(reason="test_accepted" if accepted else "test_failed")
        labels = {ref: f"{phone['label']} · {entity}" for ref, (phone, entity) in targets.items()}
        schema = vol.Schema({
            vol.Required("phone"): _select(labels),
            **({vol.Required("scenario", default="plain"): _select(scenarios)} if scenarios else {}),
            vol.Required("confirm", default=False): bool,
        })
        return self.async_show_form(
            step_id=f"test_{kind}", errors=errors, last_step=True,
            description_placeholders={"stream": self._streams()[stream]} if kind == "voice" else {},
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
        )

    def _devices(self):
        registry = er.async_get(self.hass)
        phones, people = {}, {}
        for domain, result, allowed in (("notify", phones, mobile), ("person", people, person)):
            for state in self.hass.states.async_all(domain):
                row = registry.async_get(state.entity_id)
                if row and allowed(registry, row.id):
                    result[row.id] = f"{state.name} · {state.entity_id}"
        return phones, people

    def _save(self):
        registry = er.async_get(self.hass)
        for saved in self._rows:
            if (not mobile(registry, saved["phone"], saved["entry"])
                    or saved["owner"] and not person(registry, saved["owner"])):
                return self.async_abort(reason="changed")
        prev = self.config_entry.options
        kinds = self._kinds if self._rows else []
        # HA restores the selected mode only for the same recipient revision.
        # Compare whole rows, including owner, registration and display label.
        by_phone = itemgetter("phone")
        revision = prev.get("revision")
        if not revision or sorted(self._rows, key=by_phone) != sorted(
            prev.get("phones", []), key=by_phone
        ):
            retained = {}
            if "phone_rules" in prev:
                retained["phone_rules"] = {
                    p["phone"]: rules for p in self._rows
                    if p in prev.get("phones", []) and (rules := recipients.phone_settings(prev, p))
                }
            return self._update(
                phones=self._rows, kinds=kinds, voice_kinds=[], revision=uuid4().hex[:12], **retained
            )
        voice = [k for k in prev.get("voice_kinds", ()) if k in kinds]
        return self._update(
            phones=self._rows, kinds=kinds, voice_kinds=voice, revision=revision
        )

    @_navigable(action="next")
    async def async_step_phones(self, user_input=None):
        phones, _ = self._devices()
        prev = self.config_entry.options
        if not phones and not prev.get("phones"):
            return self.async_abort(reason="no_phones")
        kinds = self._events()
        self._previous = {p["phone"]: p for p in prev.get("phones", [])}
        values = {
            "phones": [p for p in self._previous if p in phones],
            "kinds": [k for k in prev.get("kinds", list(kinds)) if k in kinds],
        }
        errors = {}
        if user_input is not None:
            self._ids = list(dict.fromkeys(user_input.get("phones", [])))
            self._kinds = list(dict.fromkeys(user_input.get("kinds", [])))
            self._rows = []
            if not set(self._ids).issubset(phones) or not set(self._kinds).issubset(kinds):
                return self.async_abort(reason="changed")
            if not self._ids:
                return self._save()
            if self._kinds:
                return await self.async_step_recipient()
            errors["base"] = "missing_kind"
            values = user_input
        schema = vol.Schema({
            vol.Optional("phones"): _select(phones, multiple=True),
            vol.Optional("kinds"): _select(kinds, multiple=True),
        })
        return self.async_show_form(
            step_id="phones", errors=errors,
            data_schema=self.add_suggested_values_to_schema(schema, values),
        )

    async def async_step_previous_recipient(self, user_input=None):
        if not self._rows:
            return await self.async_step_phones()
        row = self._rows.pop()
        self._previous[row["phone"]] = row
        return await self.async_step_recipient()

    @_navigable(back="previous_recipient", action="next")
    async def async_step_recipient(self, user_input=None):
        phones, owners = self._devices()
        index = len(self._rows)
        ref = self._ids[index]
        row = mobile(er.async_get(self.hass), ref)
        if ref not in phones or row is None:
            return self.async_abort(reason="changed")
        errors = {}
        previous = self._previous.get(ref, {})
        owner = previous.get("owner")
        values = {
            "label": previous.get("label", self.hass.states.get(row.entity_id).name[:32]),
            "owner": owner if owner in owners else NO_OWNER,
        }
        if user_input is not None:
            values = user_input
            try:
                label = check_label(user_input["label"], self._rows)
            except ValueError as exc:
                errors["label"] = str(exc)
            else:
                owner = user_input["owner"]
                if owner != NO_OWNER and owner not in owners:
                    return self.async_abort(reason="changed")
                self._rows.append({"phone": ref, "entry": row.config_entry_id,
                                   "label": label, "owner": None if owner == NO_OWNER else owner})
                if len(self._rows) == len(self._ids):
                    return self._save()
                return await self.async_step_recipient()
        skip = "No presence check" if self.hass.config.language == "en" else "Без привязки"
        schema = vol.Schema({
            vol.Required("label"): TextSelector(),
            vol.Required("owner"): _select({NO_OWNER: skip, **owners}),
        })
        return self.async_show_form(
            step_id="recipient", errors=errors,
            data_schema=self.add_suggested_values_to_schema(schema, values),
            description_placeholders={"phone": row.entity_id, "index": str(index + 1),
                                      "total": str(len(self._ids))},
            last_step=index + 1 == len(self._ids),
        )
