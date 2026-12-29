# Ramili Baby Monitor for Home Assistant

[Русский](README.md) · **English** · [Setup guide](docs/english.md) · [Screenshots](docs/gallery.md) · [Troubleshooting](docs/english.md#troubleshooting) · [MIT](LICENSE)

[Installation](#install-in-marketplace) · [Dashboard](#dashboard) · [Talkback](docs/english.md#talkback) · [Pan and tilt](docs/english.md#rv100-pan-and-tilt) · [PiP](docs/english.md#picture-in-picture-on-android) · [Timers](docs/monitoring.md#sleep-timers) · [Phone alerts](#phone-alerts) · [Monitoring](docs/monitoring.md#monitoring-and-timers) · [Updates](docs/english.md#update-the-integration)

Watch **RV100** and **VRC400** cameras in Home Assistant, talk through their speakers and receive alerts on your phone.

![Monitor card with video, room readings and camera controls](assets/monitor.png)

| Features | RV100 | VRC400 |
|---|:---:|:---:|
| Live video with audio, fullscreen and Android picture-in-picture | ✓ | ✓ |
| Talkback with a minimum speaker volume per camera | ✓ | ✓ |
| Call button, motion, crying and sound alerts | ✓ | ✓ |
| Night light color and effects, lullabies, volume, repeat and timers | ✓ | ✓ |
| Temperature and humidity readings, 24-hour graphs and alerts | ✓ | ✓ |
| Connection monitoring and optional frozen image checks | ✓ | ✓ |
| Pan, tilt, joystick, swipes and automatic tracking | ✓ | — |
| Battery level, low battery alerts and external power monitoring | — | ✓ |

**Motion, crying and sound settings sync between Home Assistant and the parent monitor.** To silence only your phones, change the [delivery mode](#phone-alerts).

## Install in Marketplace

Use Home Assistant Core **2026.12 or later**. Sign in as an administrator, back up Home Assistant and [check H.264 video over ONVIF](docs/english.md#1-check-live-video).

| Step | Open in Home Assistant |
|---|---|
| 1. Install **Tuya Local** by make-all | [![Open Tuya Local in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=make-all&repository=tuya-local&category=integration) |
| 2. Install **Ramili Baby Monitor** | [![Open Ramili Baby Monitor in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=NickAvem-m&repository=ha-ramili-baby-monitor&category=integration) |
| 3. Prepare the camera profiles | [![Set up Ramili Baby Monitor](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ramili_talk) |

Install the integrations in order, skipping any you already use. If Marketplace asks you to connect GitHub, confirm the code and follow the same link again. Restart Home Assistant if prompted.

<details>
<summary>If the Marketplace buttons do not open</summary>

Open **Settings → Marketplace → Add from link**. Add and install each repository in order. Choose **Integration** if prompted.

```text
https://github.com/make-all/tuya-local
```

```text
https://github.com/NickAvem-m/ha-ramili-baby-monitor
```

For step 3, open **Settings → Devices & services → Add integration → Ramili Baby Monitor**.

</details>

On **Prepare cameras**, confirm the profiles and blueprints. At **Profiles ready**, [add each camera in Tuya Local](docs/english.md#3-connect-the-controls). Use the same IPv4 address as ONVIF, select protocol **3.5** and match the profile to the camera label.

Return to Ramili Baby Monitor. Choose the model, ONVIF camera and Tuya Local speaker volume for the same device. Use **Add another camera** for each additional camera, then **Save list**.

![Pairing video and speaker volume for a camera](assets/add-camera.png)

## Dashboard

Refresh Home Assistant. On an editable dashboard, select **Add card → Ramili · Видеоняни**. Choose **Вид → Монитор** for live video or **Вид → Настройки** for camera settings. Under **Камера**, select a camera or **Все подключённые** (all connected cameras). [Dashboard instructions](docs/english.md#5-add-the-dashboard-and-check-delivery)

| Card editor | Settings and diagnostics |
|---|---|
| ![View and camera selection](assets/editor.png) | ![Lullabies, night light, detection and diagnostics](assets/settings.png) |

Tap the video for a larger view. On RV100, [check the motor stop button](docs/english.md#rv100-pan-and-tilt) before using the joystick or swipes.

![RV100 fullscreen video with pan and tilt controls](assets/large-player.jpg)

Expand **Рация и колыбельные** under the video to [set up talkback](docs/english.md#talkback) or play music. Pick a [timer](docs/monitoring.md#sleep-timers) before tapping **Включить** (Play) to set the duration for each playback. During playback, timer changes apply only to the current session.

| Talkback | Lullaby timer |
|---|---|
| ![Talkback and music controls](assets/talk.png) | ![Duration before playback](assets/timer-start.png) |

## Phone alerts

In **Settings → Devices & services → Ramili Baby Monitor → Configure → Phones and events**, [choose Companion phones and events](docs/english.md#4-select-phones-and-events). Link each phone to a person for home-only delivery. On the monitor card, choose all phones, people at home, one phone or off.

| Phones and events | Person linked to a phone | Delivery mode |
|---|---|---|
| ![Phone selection](assets/phones.png) | ![Recipient name and presence](assets/owner.png) | ![Delivery options](assets/recipients.png) |

- [Notification appearance](docs/english.md#notification-appearance) sets camera names and the dashboard view that opens when you tap an alert.
- [Mobile alerts](docs/alerts-settings.md#mobile-alerts) include Android channels and speech, iOS sounds and priorities, quiet hours and per-phone exceptions.
- [Monitoring and timers](docs/monitoring.md#monitoring-and-timers) include optional video checks, [snapshots and notification buttons](docs/alerts-settings.md#snapshots-and-actions) for each camera.
- [Event log](docs/alerts-settings.md#event-log) lists up to 50 recent events. [Test one phone](docs/english.md#test-one-phone) to verify delivery.

> [!WARNING]
> Keep an independent way to monitor your child. Video, alerts and motor controls can fail if a connection drops. Keep camera ports closed to the internet.

[Gallery with sample images and readings](docs/gallery.md) · [Security](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Release notes](CHANGELOG.md)
