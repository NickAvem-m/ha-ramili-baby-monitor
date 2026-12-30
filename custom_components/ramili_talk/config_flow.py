"""Connect Ramili cameras, configure monitoring and route notifications."""

from hashlib import sha256
from typing import Any
from uuid import uuid4

from homeassistant import config_entries, data_entry_flow as flow
from homeassistant.components.frontend.storage import async_user_store
from homeassistant.components.http import KEY_HASS_USER, current_request
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector, EntitySelectorConfig,
    TextSelector, ObjectSelector, ObjectSelectorConfig,
)
import voluptuous as vol

from . import recipients
from .alert_options import AlertOptionsMixin, _navigable, _select
from .monitor_options import MonitorOptionsMixin
from .event_options import EventOptionsMixin
from .dashboard_views import dashboard_choices
from .recipients import EVENTS, NO_OWNER, check_label, mobile, person
from .profile_guard import prepare, _ready
from .camera_slots import MODELS, model_for, next_slot, slot_label, valid_slot
from .settings import DOMAIN, form_values, integration_title, make_config, suggestions


async def _form_language(hass):
    """Use the editor locale or the current HA user’s saved UI language."""
    request = current_request.get()
    if request is None or not (user := request.get(KEY_HASS_USER)):
        return None
    # Each browser may have its own language, even under the same HA user.
    if (language := getattr(request, "query", {}).get("ramili_language")) in ("ru", "en"):
        return language
    try:
        store = await async_user_store(hass, user.id)
        locale = store.data.get("language")
    except (HomeAssistantError, OSError, AttributeError):
        return None
    language = locale.get("language") if isinstance(locale, dict) else locale
    return language if isinstance(language, str) else None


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
        return await self._open()

    async def async_step_prepare(self, user_input=None):
        """Install the packaged resources only after an administrator confirms."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if not await _ready(self.hass):
            return self.async_abort(reason="installing")
        status, files = await self.hass.async_add_executor_job(
            prepare, self.hass.config.config_dir, user_input is not None, self.hass.config.language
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
        return await self._open()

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
            return await self._open()
        return self.async_show_form(
            step_id="connect", data_schema=vol.Schema({}),
            errors={"base": "not_connected"} if user_input is not None else {},
        )

    _editing = None
    _original = None
    _user_language = None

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
        return recipients.russian(self._user_language or self.hass.config.language)

    async def _open(self, entry=None):
        self._user_language = await _form_language(self.hass)
        return self._begin(entry)

    def _begin(self, entry=None):
        self._original = entry
        self._snapshot = entry.data if entry else {}
        self._pairs = dict(self._snapshot.get("cameras", {}))
        self._used = set(self._pairs)
        self._editing = None
        if entry:
            return self._list()
        return self._pair_form()

    def _slot_title(self, slot):
        title = slot_label(slot)
        if (self._original and self._snapshot["cameras"].get(slot, {}).get("entry")
                == self._pairs[slot]["entry"]):
            name = recipients.camera_name(self._original.options, slot)
            if name not in (title, slot, slot.replace("_", " ", 1)):
                return f"{name} · {title}"
        return title

    def _labels(self):
        values = form_values(self.hass, {"cameras": self._pairs})
        return {key: f"{self._slot_title(key)} · {values.get(key.lower() + '_camera', '—')}"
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
                                      "pending": "1" if self._pairs != self._snapshot.get("cameras", {}) else "0",
                                      "notice": error or ""},
        )

    async def async_step_camera_list(self, user_input=None):
        return self._list()

    async def async_step_reconfigure(self, user_input=None):
        return await self._open(self._get_reconfigure_entry())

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
        pairs = suggestions(self.hass, self._pairs, self._editing)
        values = dict(values or {})
        if self._editing:
            view = form_values(self.hass, {"cameras": self._pairs})
            for field in ("camera", "volume"):
                values.setdefault(field, view.get(self._editing.lower() + "_" + field))
        if pairs:
            choices = {
                key: f"{row['model']} · {row['camera']} · {row['volume']}"
                for key, row in pairs.items()
            }
            choices["manual"] = "Выбрать вручную" if self._russian else "Choose manually"
            schema[vol.Optional("pair")] = _select(choices)
            if values.get("pair") not in pairs:
                if self._editing or values.get("pair") == "manual" or values.get("camera") or values.get("model"):
                    current = next((key for key, row in pairs.items()
                                    if all(row[k] == values.get(k) for k in ("camera", "volume"))), None)
                    values["pair"] = current if current and not error else "manual"
                elif len(pairs) == 1:
                    values["pair"] = next(iter(pairs))
        # HA omits hidden controls from the submission. Do not mix the
        # selectors' old values with the selected registration.
        def manual(key):
            if not pairs:
                return vol.Optional(key)
            return flow.Optional(key, visible={"field": "pair", "operator": "eq", "value": "manual"})

        if not self._editing:
            schema[manual("model")] = _select({k: k for k in MODELS})
        schema.update({
            manual(field): EntitySelector(
                EntitySelectorConfig(filter={"domain": domain, "integration": integration})
            )
            for field, domain, integration in (("camera", "camera", "onvif"),
                                                ("volume", "number", "tuya_local"))
        })
        if self._pairs:
            labels = ({"apply": "Применить", "back": "← К списку без изменений"} if self._russian
                      else {"apply": "Apply", "back": "← Back to list without changes"})
            schema[vol.Required("action", default="apply")] = _select(labels)
        return self.async_show_form(
            step_id="camera_pair", data_schema=self.add_suggested_values_to_schema(
                vol.Schema(schema), {k: v for k, v in values.items() if v is not None}
            ), errors={"base": error} if error else {},
            description_placeholders={"slot": self._slot_title(self._editing) if self._editing else
                                      ("Новая камера" if self._russian else "New camera")},
        )

    async def async_step_camera_pair(self, user_input=None):
        if blocked := self._review():
            return blocked
        if user_input is None:
            return self._pair_form()
        if self._pairs and user_input.get("action") == "back":
            return self._list()
        choice = user_input.get("pair")
        if not choice and not any(user_input.get(k) for k in ("camera", "volume")):
            return self._pair_form(error="incomplete_pair")
        if choice and choice != "manual":
            match = suggestions(self.hass, self._pairs, self._editing).get(choice)
            if not match:
                return self._pair_form(error="wrong_device")
            user_input = match
        if not self._editing and user_input.get("model") not in MODELS:
            return self._pair_form(user_input, "incomplete_pair")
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


class MonitorOptions(AlertOptionsMixin, EventOptionsMixin, MonitorOptionsMixin, config_entries.OptionsFlowWithReload):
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
        self._user_language = await _form_language(self.hass)
        if blocked := self._guard():
            return blocked
        return self.async_show_menu(
            step_id="init", menu_options=["monitor", "notifications", "readiness"],
        )

    # Reopening an informational menu must never replay a save or a test.
    async_step_no_phones = async_step_init
    async_step_no_target = async_step_init
    async_step_no_android = async_step_init
    async_step_choose_phones = async_step_init
    async_step_no_cameras = async_step_init
    async_step_test_accepted = async_step_init
    async_step_test_failed = async_step_init

    async def async_step_notifications(self, user_input=None):
        if blocked := self._guard():
            return blocked
        return self._notification_menu()

    def _notification_menu(self, status=""):
        return self.async_show_menu(
            step_id="notifications", description_placeholders={"status": status},
            menu_options=[
                "phones", "by_event", "events", "phone", "appearance",
                "android", "ios", "voice", "quiet", "init",
            ],
        )

    def _commit_page(self, options, destination):
        """Apply immediately. Closing the menu later must not lose a saved page."""
        if blocked := self._guard():
            return blocked
        entry = self.config_entry
        if getattr(self.hass.data.get(DOMAIN), "ptz", None):
            return self.async_abort(reason="session_active")
        recipients_changed = options.get("revision") != entry.options.get("revision")
        # Match HA's OptionsFlowWithReload, but keep this options flow open.
        if self.hass.config_entries.async_update_entry(entry, options=options):
            self._snapshot = (entry.data, entry.options)
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
        status = "✓ Сохранено" if self._ru else "✓ Saved"
        if destination == "by_event":
            return self._event_menu(status)
        if destination == "monitor_setup":
            return self._monitor_menu(status)
        if recipients_changed and options.get("phones"):
            status = (
                "Телефоны сохранены. Проверьте «Получатели» и «Голос на Android»." if self._ru else
                "Phones saved. Check Recipients and Voice on Android."
            )
        return self._notification_menu(status)

    async def async_step_readiness(self, user_input=None):
        """Show camera connections, pairing and alert readiness without testing devices."""
        if blocked := self._guard():
            return blocked
        from .readiness import readiness

        return self.async_show_menu(
            step_id="readiness",
            menu_options=["routing", "test_notification", "test_voice", "init"],
            description_placeholders={"report": readiness(self.hass, self.config_entry, ru=self._ru)},
        )

    def _events(self):
        language = int(not self._ru)
        cameras = self.config_entry.data.get("cameras", {})
        portable = any(model_for(slot) == "VRC400" for slot in cameras)
        options = self.config_entry.options
        split = options.get("split_battery") or not options.get("phones")
        return {key: pair[language] for key, pair in EVENTS.items()
                if (key not in recipients.BATTERY_KINDS or portable)
                and (key != "critical" or split)}

    def _streams(self):
        if not self._ru:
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
        destinations = await dashboard_choices(self.hass, values["dashboard_path"], ru=self._ru)
        destinations["manual"] = (
            "Ввести путь вручную…" if self._ru else "Enter a path manually…"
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
            # A global voice edit applies to camera alerts only. Keep the
            # independent monitoring rules, including their chosen streams.
            kinds.extend(k for k in prev.get("voice_kinds", ()) if k in recipients.MONITOR_KINDS)
            changes = {}
            if "voice_streams" in prev:
                changes["voice_streams"] = {k: v for k, v in prev["voice_streams"].items()
                                            if k in recipients.MONITOR_KINDS}
            return self._update(voice_kinds=kinds, voice_stream=stream, **changes)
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

    @_navigable(back="readiness", action="send")
    async def async_step_test_notification(self, user_input=None):
        return await self._test("notification", user_input)

    @_navigable(back="readiness", action="send")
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
                    self.hass, er.async_get(self.hass), phone, kind, stream, prefs=prefs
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
        # A label and column order are presentation, not recipient identity.
        def identities(rows):
            return {p["phone"]: (p["entry"], p.get("owner")) for p in rows}

        previous = prev.get("phones", [])
        revision = prev.get("revision")
        if not revision or identities(self._rows) != identities(previous):
            retained = {}
            if "legacy_recipient_labels" in prev:
                retained["legacy_recipient_labels"] = {}
            if not prev.get("phones") and self._rows:
                # The initial events page offers both thresholds independently.
                retained["split_battery"] = True
            # Pin the native entity's option strings on first setup. An existing
            # selection or automation must survive language and account changes.
            if not revision and (self.hass.config.language or "en").lower().split("-")[0] != "ru":
                retained["recipient_language"] = "en"
            if "phone_rules" in prev or prev.get("limited_audiences"):
                rules = {}
                existing = {(p["phone"], p["entry"]) for p in prev.get("phones", ())}
                for p in self._rows:
                    if (p["phone"], p["entry"]) in existing:
                        if saved := recipients.phone_settings(prev, p):
                            rules[p["phone"]] = saved
                    elif prev.get("limited_audiences"):
                        rules[p["phone"]] = {"entry": p["entry"], "muted": prev["limited_audiences"]}
                retained["phone_rules"] = rules
            return self._update(
                phones=self._rows, kinds=kinds, voice_kinds=[], revision=uuid4().hex[:12], **retained
            )
        # A pre-upgrade select could have persisted just "Only <label>".
        # Remember the original associations once per revision, even across
        # repeated swaps. Never keep discarded labels as plain text.
        labels = {p["phone"]: p["label"] for p in previous}
        retained = {}
        if not prev.get("legacy_recipient_labels") and any(
            p["label"] != labels[p["phone"]] for p in self._rows
        ):
            retained["legacy_recipient_labels"] = {
                ref: sha256(label.encode()).hexdigest() for ref, label in labels.items()
            }
        voice = prev.get("voice_kinds", [])
        if kinds != prev.get("kinds", []):
            voice = [k for k in voice if k in kinds or k in recipients.MONITOR_KINDS]
        return self._update(
            phones=self._rows, kinds=kinds, voice_kinds=voice, revision=revision, **retained
        )

    @_navigable(action="next")
    async def async_step_phones(self, user_input=None):
        """Select phone identities. Editing the event list is a separate action."""
        phones, _ = self._devices()
        prev = self.config_entry.options
        if not phones and not prev.get("phones"):
            return self.async_abort(reason="no_phones")
        self._previous = {p["phone"]: p for p in prev.get("phones", [])}
        values = {"phones": [p for p in self._previous if p in phones]}
        if user_input is not None:
            self._ids = list(dict.fromkeys(user_input.get("phones", [])))
            if not set(self._ids).issubset(phones):
                return self.async_abort(reason="changed")
            self._rows = []
            self._kinds = list(prev.get("kinds", []))
            if not self._ids:
                return self._save()
            return await self.async_step_recipient()
        schema = vol.Schema({vol.Optional("phones"): _select(phones, multiple=True)})
        return self.async_show_form(
            step_id="phones", data_schema=self.add_suggested_values_to_schema(schema, values),
        )

    @_navigable()
    async def async_step_events(self, user_input=None):
        """Change events without prompting for every saved phone or changing recipients."""
        if not self.config_entry.options.get("phones"):
            return self.async_abort(reason="choose_phones")
        return self._event_form("events", user_input)

    @_navigable(back="previous_recipient")
    async def async_step_initial_events(self, user_input=None):
        """Save the first recipients and their events together, only after confirmation."""
        if not getattr(self, "_rows", None) or len(self._rows) != len(self._ids):
            return self.async_abort(reason="changed")
        return self._event_form("initial_events", user_input)

    def _event_form(self, step_id, user_input):
        prev = self.config_entry.options
        events = self._events()
        initial = step_id == "initial_events"
        selected = list(events) if initial else [k for k in prev.get("kinds", ()) if k in events]
        errors = {}
        if user_input is not None:
            selected = list(dict.fromkeys(user_input.get("kinds", [])))
            if not set(selected).issubset(events):
                return self.async_abort(reason="changed")
            if not selected:
                errors["kinds"] = "missing_kind"
            elif initial:
                self._kinds = selected
                return self._save()
            else:
                spoken = [k for k in prev.get("voice_kinds", ()) if k in selected or k in recipients.MONITOR_KINDS]
                return self._update(kinds=selected, voice_kinds=spoken)
        schema = vol.Schema({vol.Optional("kinds"): _select(events, multiple=True)})
        return self.async_show_form(
            step_id=step_id, errors=errors, last_step=True,
            data_schema=self.add_suggested_values_to_schema(schema, {"kinds": selected}),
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
                    if not self._previous or not self._events().keys() & set(self._kinds):
                        return await self.async_step_initial_events()
                    return self._save()
                return await self.async_step_recipient()
        skip = "Без привязки" if self._ru else "No presence check"
        schema = vol.Schema({
            vol.Required("label"): TextSelector(),
            vol.Required("owner"): _select({NO_OWNER: skip, **owners}),
        })
        return self.async_show_form(
            step_id="recipient", errors=errors,
            data_schema=self.add_suggested_values_to_schema(schema, values),
            description_placeholders={"phone": row.entity_id, "index": str(index + 1),
                                      "total": str(len(self._ids))},
            last_step=(index + 1 == len(self._ids)
                       and bool(self._previous and self._events().keys() & set(self._kinds))),
        )
