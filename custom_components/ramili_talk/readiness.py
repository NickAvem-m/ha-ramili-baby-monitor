"""Read-only setup checklist for the options flow."""

from homeassistant.helpers import entity_registry as er

from .camera_slots import slot_label
from .recipients import OFF, camera_name, mobile
from .settings import DOMAIN, form_values


def readiness(hass, entry, *, ru=None):
    """Suggest a next step from local records. Do not start video, pairing or tests."""
    if ru is None:
        ru = (hass.config.language or "en").lower().split("-")[0] == "ru"
    manager = hass.data.get(DOMAIN)
    values = form_values(hass, entry.data, effective=True)
    rows = []
    hints = []

    def translate(russian, english):
        return russian if ru else english

    def available(key):
        eid = values.get(key)
        state = hass.states.get(eid) if eid else None
        return state is not None and state.state not in ("unknown", "unavailable")

    for slot in entry.data.get("cameras", {}):
        pair = manager.pairing_status(slot) if manager else None
        checks = (
            ("ONVIF", available(slot.lower() + "_camera"),
             translate("Проверьте камеру в ONVIF и режим приватности.",
                       "Check the camera in ONVIF and check privacy mode.")),
            ("Tuya Local", available(slot.lower() + "_volume"),
             translate("Проверьте доступность громкости в Tuya Local.",
                       "Check the volume entity in Tuya Local.")),
            (translate("Профиль", "Profile"), pair is not None,
             translate("В «Перенастроить» выберите видео и громкость одной камеры. Проверьте профиль Ramili и протокол 3.5.",
                       "In Reconfigure, match video and volume for the same camera. Check the Ramili profile and protocol 3.5.")),
        )
        line = []
        for label, ok, hint in checks:
            line.append(f"{label} {'✓' if ok else '—'}")
            if not ok:
                hints.append(hint)
        if pair is not None:
            line.append("Smart Life " + ("✓" if pair else "—"))
            if not pair:
                hints.append(translate("Для рации откройте «Рация и колыбельные» и отсканируйте QR-код в Smart Life.",
                                       "For talkback, open Talk and lullabies and scan the QR code in Smart Life."))
        name = camera_name(entry.options, slot)
        title = slot_label(slot)
        if name not in (title, slot, slot.replace("_", " ", 1)):
            title = f"{name} · {title}"
        rows.append(f"**{title}**  \n" + " · ".join(line))

    phones = entry.options.get("phones", [])
    selector = getattr(manager, "notification_mode", None)
    mode = selector._active() if selector else OFF
    if phones:
        registry = er.async_get(hass)
        registered = sum(mobile(registry, p["phone"], p["entry"]) is not None for p in phones)
        rows.append(translate(f"Телефоны в реестре HA · {registered} из {len(phones)}",
                              f"Phones in the HA registry · {registered} of {len(phones)}"))
        if registered != len(phones):
            hints.append(translate("Заново выберите недоступные телефоны.", "Select missing phones again."))
        if not mode or mode == OFF:
            hints.append(translate("Выберите получателей на карточке «Уведомления и вызов».",
                                   "Select recipients on the notification card."))
        elif not entry.options.get("kinds"):
            hints.append(translate("Выберите события для оповещений.", "Select events for notifications."))
        else:
            rows.append(translate("Проверьте адресатов в «Кому придёт сейчас?».",
                                  "Use the recipient preview to check routing."))
    else:
        hints.append(translate("Для уведомлений добавьте телефоны с приложением Home Assistant.",
                               "To receive alerts, add phones running the Home Assistant app."))
    if hints:
        rows.append("  \n".join(f"• {hint}" for hint in dict.fromkeys(hints)))
    rows.append(translate("Проверены настройки HA. Видео, микрофон и отправка на телефоны не запускались.",
                          "Checked HA settings only. No stream, microphone or notification was started."))
    return "\n\n".join(rows)
