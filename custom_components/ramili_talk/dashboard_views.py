"""Discover local Android notification destinations when the form opens."""

from collections import Counter

from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.exceptions import HomeAssistantError

from .recipients import clean_path


def _title(value, fallback):
    return value.strip() if isinstance(value, str) and value.strip() else fallback


def _view_paths(panel, views):
    """HA resolves the first matching view path or zero-based view index."""
    seen = set()
    for index, view in enumerate(views):
        if not isinstance(view, dict):
            continue
        slug = view.get("path")
        for key in (slug, str(index)):
            if not isinstance(key, str) or not key or key in seen:
                continue
            # A numeric slug may already refer to an earlier view by index.
            if key.isascii() and key.isdigit() and len(key) <= 64 and int(key) < index:
                continue
            try:
                path = clean_path(f"/{panel}/{key}")
            except ValueError:
                continue
            yield path, index, view
            break
        if isinstance(slug, str):
            seen.add(slug)


async def dashboard_choices(hass, current, *, ru=None):
    """Keep the saved value even if a dashboard is temporarily unavailable."""
    if ru is None:
        ru = (hass.config.language or "en").lower().split("-")[0] == "ru"
    default = clean_path("")
    choices = {}
    data = hass.data.get(LOVELACE_DATA)
    dashboards = dict(data.dashboards) if data else {}
    for key, dashboard in dashboards.items():
        # Match the precedence of the lovelace/config websocket command.
        if key is None and "lovelace" in dashboards:
            continue
        panel = key or "lovelace"
        try:
            clean_path(f"/{panel}/0")
            config = await dashboard.async_load(False)
        except (HomeAssistantError, OSError, ValueError):
            continue
        if not isinstance(config, dict):
            continue
        meta = dashboard.config or {}
        title = _title(meta.get("title"), _title(config.get("title"), panel))
        if meta.get("require_admin"):
            title += " (администратор)" if ru else " (admin)"
        views = config.get("views")
        if not isinstance(views, list):
            # Strategy-generated views only exist in the browser.
            if config.get("strategy"):
                choices[f"/{panel}/0"] = title + (" → Первая вкладка" if ru else " → First view")
            continue
        for path, index, view in _view_paths(panel, views):
            fallback = f"Вкладка {index + 1}" if ru else f"View {index + 1}"
            choices[path] = f"{title} → {_title(view.get('title'), fallback)}"

    counts = Counter(choices.values())
    options = {path: f"{label} ({path})" if counts[label] > 1 else label
               for path, label in choices.items()}
    options.setdefault(default, ("По умолчанию" if ru else "Default") + f" ({default})")
    if current and current != "manual" and current not in options:
        options[current] = ("Текущий путь" if ru else "Current path") + f" ({current})"
    return options
