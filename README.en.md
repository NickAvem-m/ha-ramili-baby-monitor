# Ramili Baby Monitor for Home Assistant

[Русский](README.ru.md) · [English overview](README.md) · [Setup guide](docs/english.md) · [Screenshots](docs/en/gallery.md) · [Troubleshooting](docs/english.md#troubleshooting) · [MIT](LICENSE)

[Installation](#install-in-marketplace) · [Dashboard](#dashboard) · [Talkback](docs/english.md#talkback) · [Pan and tilt](docs/english.md#rv100-pan-and-tilt) · [PiP](docs/english.md#picture-in-picture-on-android) · [Timers](docs/en/monitoring.md#sleep-timers) · [Phone alerts](#phone-alerts) · [Monitoring](docs/en/monitoring.md#monitoring-and-timers) · [Updates](docs/english.md#update-the-integration)

Watch **RV100** and **VRC400** cameras in Home Assistant, talk through their speakers and receive alerts on your phone.

![Monitor card with video, room readings and camera controls](assets/en/monitor.png)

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

Return to Ramili Baby Monitor. Under **Camera and speaker**, [check the suggested pair](docs/english.md#match-video-and-speaker) or select the matching ONVIF video and Tuya Local speaker. Confirm each pair, then choose **Save list**.

![Pairing video and speaker volume for a camera](assets/en/add-camera.png)

## Dashboard

Refresh Home Assistant. On an editable dashboard, select **Add card → Ramili · Baby monitors**. Choose **View → Monitor** for live video or **View → Settings** for camera settings. Under **Camera**, select a camera or **All cameras**. [Dashboard instructions](docs/english.md#5-add-the-dashboard-and-check-delivery)

| Card editor | Settings and diagnostics |
|---|---|
| ![View and camera selection](assets/en/editor.png) | ![Lullabies, night light, detection and diagnostics](assets/en/settings.png) |

On the **Settings** card, administrators can set **Talkback volume** for each camera and open the [Event log](docs/english.md#event-log) at the bottom.

| Minimum speaker level during talkback | Recent camera events |
|---|---|
| ![Talkback volume selector](assets/en/volume.png) | ![Event log with camera names and times](assets/en/journal.png) |

Tap the video for a larger view. On RV100, [check the motor stop button](docs/english.md#rv100-pan-and-tilt) before using the joystick or swipes.

![RV100 fullscreen video with pan and tilt controls](assets/en/large-player.jpg)

Expand **Talk and lullabies** under the video to [set up talkback](docs/english.md#talkback) or play music. Pick a [timer](docs/en/monitoring.md#sleep-timers) before tapping **Play** to set the duration for each playback. During playback, timer changes apply only to the current session.

| Talkback | Lullaby timer |
|---|---|
| ![Talkback and music controls](assets/en/talk.png) | ![Duration before playback](assets/en/timer-start.png) |

## Phone alerts

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Notifications → Phones and names**. [Select Companion phones](docs/english.md#4-select-phones-and-events), name each one and choose events. Link each phone to a person for home-only delivery. On the monitor card, choose all phones, people at home, one phone or off.

| Phones and names | Person linked to a phone | Events |
|---|---|---|
| ![Phone selection](assets/en/phones.png) | ![Recipient name and presence](assets/en/owner.png) | ![Events for all cameras](assets/en/events.png) |

| Notifications | Snapshots and buttons | Delivery mode |
|---|---|---|
| ![Notification settings](assets/en/notifications.png) | ![Optional snapshot and actions for a camera](assets/en/attachments.png) | ![Delivery options](assets/en/recipients.png) |

- In **Notifications**, set [camera names and the destination view](docs/english.md#notification-appearance), [snapshots and buttons](docs/en/alerts-settings.md#snapshots-and-actions), [Android and iPhone alerts](docs/en/alerts-settings.md#mobile-alerts) and quiet hours.
- For Android, [choose a speech language](docs/en/recipients.md#speech-language) for each phone. Written alerts follow the HA server language.
- In **Cameras and timers**, set up [connection, video, battery and climate checks](docs/en/monitoring.md#monitoring-and-timers).
- In **Checks and tests**, preview recipients or [send a test to one phone](docs/english.md#test-one-phone).

> [!WARNING]
> Keep an independent way to monitor your child. Video, alerts and motor controls can fail if a connection drops. Keep camera ports closed to the internet.

[Gallery with sample images and readings](docs/en/gallery.md) · [Security](SECURITY.en.md) · [Third-party notices](THIRD_PARTY_NOTICES.en.md) · [Release notes](CHANGELOG.en.md)
