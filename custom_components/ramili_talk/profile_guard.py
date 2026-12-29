"""Recover missing Ramili profiles from the installed release, without replacing files."""

import asyncio
from hashlib import sha256
import json
import logging
import os
from pathlib import Path
import tempfile

_LOGGER = logging.getLogger(__name__)
_REPOSITORY = "make-all/tuya-local"
_NOTICE = "ramili_talk_profiles"
# SHA-256 of the public, LF-normalized YAMLs. Tests check the pins against the release.
_DIGEST = {
    "RV100": "9b0a0689ea92fee9e6c8736235472fd4079811faeac8e9a4d3168ffc4b791ede",
    "VRC400": "a0238af20635ac106e5d387211a68ef8062a84ae2e8db5aaf01a31bdda726389",
}
_EN_DIGEST = {
    "RV100": "3d84a2b8a998976ff6caad8b12a1feee68727dc242223c4a5f62629517542a2c",
    "VRC400": "8c48091c294895291d7ea62973511af87f0b901694854cd5f8401cee8b487ed8",
}
_LIMIT = 128 * 1024


def _read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > _LIMIT:
        raise ValueError("Invalid profile or manifest")
    return path.read_bytes()


def _publish(target, data):
    # A same-directory hard link publishes a complete file exclusively, even if a
    # second installer creates the same name between the check and this call.
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.link(tmp.name, target)
        finally:
            os.unlink(tmp.name)


def restore(config_dir, models, *, preview=False, english=False):
    """Run in the executor. Only allow the two exact shipped profiles."""
    models = set(models).intersection(_DIGEST)
    if not models:
        return {}
    components = Path(config_dir) / "custom_components"
    talk = components / "ramili_talk"
    source = talk / ("bundled/en/profiles" if english else "profiles")
    pins = _EN_DIGEST if english else _DIGEST
    local = components / "tuya_local"
    dest = local / "devices"
    try:
        if any(p.is_symlink() or not p.is_dir() for p in (components, local, dest)):
            raise ValueError
        manifest = json.loads(_read(local / "manifest.json"))
        if not isinstance(manifest, dict) or manifest.get("domain") != "tuya_local":
            raise ValueError
    except (OSError, ValueError):
        return dict.fromkeys(models, "integration")

    results = {}
    for model in sorted(models):
        filename = f"ramili_{model.lower()}.yaml"
        try:
            if talk.is_symlink() or source.is_symlink() or (english and (
                    (talk / "bundled").is_symlink() or source.parent.is_symlink())):
                raise ValueError
            data = _read(source / filename).replace(b"\r\n", b"\n")
            if sha256(data).hexdigest() != pins[model]:
                raise ValueError
        except (OSError, ValueError):
            results[model] = "reference"
            continue

        target = dest / filename
        try:
            created = False
            if not target.is_symlink() and not target.exists():
                if preview:
                    results[model] = "missing"
                    continue
                try:
                    _publish(target, data)
                    created = True
                except FileExistsError:
                    pass
            if sha256(_read(target).replace(b"\r\n", b"\n")).hexdigest() not in (
                    _DIGEST[model], _EN_DIGEST[model]):
                results[model] = "conflict"
            else:
                results[model] = "restored" if created else "ok"
        except (OSError, ValueError):
            results[model] = "access"
    return results



# Marketplace ships these blueprints in the integration directory.
_BLUEPRINTS = (
    "automation/ramili/event-alert.yaml",
    "automation/ramili/low-battery.yaml",
    "script/ramili/ptz_pad.yaml",
    "script/ramili/ptz_step.yaml",
)


def _path(root, relative, create=False):
    """Walk only fixed paths, without following an existing link."""
    path = root
    for part in Path(relative).parts[:-1]:
        path = path / part
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError("Invalid directory")
        if create:
            path.mkdir(exist_ok=True)
    leaf = path / Path(relative).name
    if leaf.is_symlink():
        raise ValueError("Invalid file")
    return leaf


def prepare(config_dir, install=False, language="ru"):
    """Check all six destinations first. Publish only missing files on confirmation."""
    root = Path(config_dir)
    component = root / "custom_components" / "ramili_talk"
    bundle = component / "bundled"
    if not bundle.exists() and not bundle.is_symlink():
        return ("reference", "bundled") if (component / "brand").exists() else ("manual", "")
    # Tuya Local derives entity IDs from names. Never translate installed files.
    english = (language or "en").lower().split("-")[0] != "ru"
    profiles = restore(root, _DIGEST, preview=True, english=english)
    missing = []
    for model, result in profiles.items():
        name = "ramili_" + model.lower() + ".yaml"
        if result == "missing":
            missing.append(name)
        elif result != "ok":
            return result, name
    copies = {}
    for rel in _BLUEPRINTS:
        filename = "blueprints/" + rel
        try:
            prefix = "bundled/en/" if english else "bundled/"
            data = _read(_path(component, prefix + filename)).replace(b"\r\n", b"\n")
            if not data.startswith(b"blueprint:"):
                return "reference", filename
        except (OSError, ValueError):
            return "reference", filename
        try:
            dest = _path(root, filename)
            if dest.exists():
                current = _read(dest).replace(b"\r\n", b"\n")
                if current != data:
                    other = "bundled/" if english else "bundled/en/"
                    if current != _read(_path(component, other + filename)).replace(b"\r\n", b"\n"):
                        return "conflict", filename
            else:
                copies[filename] = data
                missing.append(filename)
        except (OSError, ValueError):
            return "access", filename
    if not missing:
        return "ready", ""
    if not install:
        return "prepare", "\n".join(f"- {name}" for name in missing)
    for model, result in restore(root, _DIGEST, english=english).items():
        if result not in ("restored", "ok"):
            return result, "ramili_" + model.lower() + ".yaml"
    for filename, data in copies.items():
        try:
            dest = _path(root, filename, create=True)
            try:
                _publish(dest, data)
            except FileExistsError:
                pass
            if _read(dest).replace(b"\r\n", b"\n") != data:
                return "conflict", filename
        except (OSError, ValueError):
            return "access", filename
    return "ready", ""


def _restore_installed(config_dir, linked, english_models=()):
    """Restore the packaged profiles for enabled camera installations."""
    if not linked:
        return {}
    bundle = Path(config_dir) / "custom_components" / "ramili_talk" / "bundled"
    # Without a bundle, only the explicitly linked models are managed.
    managed = bundle.is_dir() and not bundle.is_symlink()
    models = set(_DIGEST if managed else linked)
    en = models.intersection(english_models)
    if set(linked).issubset(en):
        # Also keep the unused model ready in the same language.
        en = models
    return {**restore(config_dir, models - en), **restore(config_dir, en, english=True)}


def _linked(hass, entry):
    """Use the exact Tuya Local entries selected when pairing the cameras."""
    result = {}
    for slot, record in entry.data["cameras"].items():
        model = slot.partition("_")[0]
        if model not in _DIGEST:
            continue
        local = hass.config_entries.async_get_entry(record["entry"])
        profile = "ramili_" + model.lower()
        if (local and local.domain == "tuya_local" and not local.disabled_by
                and local.data.get("type") == profile
                and local.options.get("type", profile) == profile):
            result[slot] = local
    return result


_MESSAGES = {
    "integration": "Проверьте установку Tuya Local и наличие папки devices.",
    "reference": "Загрузите «Видеоняни Ramili» заново через Marketplace.",
    "access": "Проверьте файл и права на папку tuya_local/devices.",
    "conflict": "Файл отличается от комплекта. Он сохранён без изменений. Сравните обе версии.",
    "setup": "Профиль на месте. Проверьте ошибку подключения камеры в Tuya Local.",
}


_EN_MESSAGES = {
    "integration": "Check the Tuya Local installation and its devices folder.",
    "reference": "Download Ramili Baby Monitor again from Marketplace.",
    "access": "Check the file and permissions on tuya_local/devices.",
    "conflict": "The installed profile differs from the bundled file. Compare the files before replacing it.",
    "setup": "The profile is installed. Check the camera connection error in Tuya Local.",
}


async def _ready(hass):
    # Marketplace sends its final progress signal before persisting its state.
    # An entry can also be loaded while the files are being replaced.
    for item in hass.config_entries.async_entries("marketplace"):
        repos = getattr(getattr(item, "runtime_data", None), "repositories", None)
        lookup = getattr(repos, "get_by_full_name", None)
        repo = lookup(_REPOSITORY) if lookup else None
        if getattr(repo, "installing", False):
            wait = getattr(repo, "async_wait_for_install", None)
            if wait is None:
                return False
            try:
                await asyncio.wait_for(wait(), timeout=60)
            except TimeoutError:
                _LOGGER.warning("Deferred Ramili profile check while Tuya Local is updating")
                return False
            if repo.installing:
                return False
    return True


def watch(hass, entry):
    """Run once after HA starts and on Marketplace completion, never on a poll."""
    from homeassistant.components import persistent_notification
    from homeassistant.config_entries import ConfigEntryState as State
    from homeassistant.core import callback
    from homeassistant.helpers.dispatcher import async_dispatcher_connect
    from homeassistant.helpers.event import async_call_later
    from homeassistant.helpers.start import async_at_started

    lock = asyncio.Lock()
    closed = updating = False
    timer = None

    def inactive():
        return closed or updating or hass.is_stopping

    async def check(_):
        async with lock:
            if inactive():
                return
            if not await _ready(hass) or inactive():
                return
            linked = _linked(hass, entry)
            results = await hass.async_add_executor_job(
                _restore_installed, hass.config.config_dir,
                tuple(dict.fromkeys(slot.partition("_")[0] for slot in linked)),
                {slot.partition("_")[0] for slot, binding in entry.data["cameras"].items()
                 if binding.get("profile_language") == "en"},
            )
            if inactive():
                return
            english = (getattr(hass.config, "language", None) or "en").lower().split("-")[0] != "ru"
            messages = _EN_MESSAGES if english else _MESSAGES
            issues = []
            for model, result in results.items():
                if result == "restored":
                    _LOGGER.info("Restored Ramili %s profile", model)
                    # Both cameras share the restored file but each failed
                    # config entry must be retried independently.
                    for slot, local in linked.items():
                        if inactive():
                            return
                        if (slot.partition("_")[0] != model
                                or _linked(hass, entry).get(slot) is not local):
                            continue
                        # Never unload working devices or disturb a scheduled retry.
                        if (local.state is State.SETUP_ERROR
                                and local.error_reason_translation_key == "async_setup_entry_failed"
                                and "tuya_local" in hass.config.components):
                            try:
                                await hass.config_entries.async_reload(local.entry_id)
                            except Exception:
                                result = "setup"
                        if local.state not in (State.LOADED, State.SETUP_RETRY):
                            result = "setup"
                if result in _MESSAGES:
                    issues.append(f"ramili_{model.lower()}.yaml — {messages[result]}")
            if inactive():
                return
            if issues:
                persistent_notification.async_create(
                    hass, "\n\n".join(issues),
                    "Ramili · Check Tuya Local profiles" if english else "Ramili · Проверьте профили Tuya Local", _NOTICE
                )
            else:
                persistent_notification.async_dismiss(hass, _NOTICE)

    @callback
    def progress(data):
        nonlocal timer, updating
        if closed or not data or str(data.get("repository")).casefold() != _REPOSITORY:
            return
        if timer is not None:
            timer()
            timer = None
        # The final False also follows a failed install or rollback. Recheck
        # actual files after writes finish, including same-version installs.
        updating = data.get("progress") is not False
        if not updating and not hass.is_stopping:
            timer = async_call_later(hass, 4, check)

    unsubscribe = async_dispatcher_connect(hass, "marketplace_repository_install_progress", progress)
    cancel_start = async_at_started(hass, check)

    @callback
    def close():
        nonlocal closed
        closed = True
        cancel_start()
        unsubscribe()
        if timer is not None:
            timer()
        persistent_notification.async_dismiss(hass, _NOTICE)

    entry.async_on_unload(close)
