# Ramili Baby Monitor for Home Assistant

[Русский](README.ru.md) · [English overview](README.md) · [Setup guide](docs/english.md) · [Screenshots](docs/en/gallery.md) · [Troubleshooting](docs/english.md#troubleshooting) · [MIT](LICENSE)

[Installation](#install-in-marketplace) · [Dashboard](#dashboard) · [Talkback](docs/english.md#talkback) · [Pan and tilt](docs/english.md#rv100-pan-and-tilt) · [PiP](docs/english.md#picture-in-picture-on-android) · [Timers](docs/en/monitoring.md#sleep-timers) · [Phone alerts](#phone-alerts) · [Monitoring](docs/en/monitoring.md#monitoring-and-timers) · [Updates](docs/english.md#update-the-integration)

Watch **RV100** and **VRC400** cameras in Home Assistant, talk through their speakers and receive alerts on your phone.

![Monitor card with video, room readings and camera controls](assets/en/monitor.png)

| Features | RV100 | VRC400 |
|---|:---:|:---:|
| Live video with audio, fullscreen and Android picture-in-picture | ✓ | ✓ |
| [Automatic video selection](docs/en/dashboard.md#automatic-video-selection) after reconnection | ✓ | ✓ |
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

On the **Settings** card, administrators can set **Talkback volume** for each camera. Tap [Ramili settings](docs/en/dashboard.md#ramili-settings) next to [Event log](docs/english.md#event-log) to manage cameras, Smart Life, timers, notifications and tests. **Back** returns to the previous step. **Overview** returns to the main screen.

Under **Cameras**, tap a camera to open its [timers and checks](docs/en/monitoring.md). Open **Camera assignments** to add, replace or remove a camera.

![Ramili settings overview](assets/en/settings-window.png)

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

1. On the **Settings** card, tap **Ramili settings → More → [Phones and owners](docs/en/recipients.md)**. Select Companion phones, name each one and choose events. Link each phone to a person if you use **Home only**.
2. Under **Alerts → Recipients**, choose **All**, **Home only** or a single phone. The selector above the video controls the same setting. Delivery is off by default.
3. Tap the event name to select recipients. Expand **Android** to set the channel, importance and speech or **iPhone** to set the sound and priority. **Preview** shows the draft without sending it. Tap **Save**.

[Alerts by event](docs/en/alerts-settings.md#choose-an-event) · [VRC400 low battery](docs/en/recipients.md#low-battery-on-vrc400)

For spoken calls on Android, set **Call → Android → Speech** to **Alarm**. Speech may play even on vibrate. Set **Speech** to **Off** for **Low battery** and **Critical battery · 10%**. Use a regular Android notification channel for both. The phone controls its sound.

**Home Assistant forms** under **Settings → Devices & services → Ramili Baby Monitor → Configure → Notifications** edit the same settings. Choose **By event** for individual alerts.

| Phones and names | Person linked to a phone | Events |
|---|---|---|
| ![Phone selection](assets/en/phones.png) | ![Recipient name and presence](assets/en/owner.png) | ![Events for all cameras](assets/en/events.png) |

| Motion alert buttons | Delivery mode |
|---|---|
| ![Snapshot and button choices for motion alerts](assets/en/attachments.png) | ![Delivery options](assets/en/recipients.png) |

- Under **Cameras → Names and view**, choose [camera names and the destination view](docs/english.md#notification-appearance). Use **Alerts → Edit multiple events** for shared [Android and iPhone settings](docs/en/alerts-settings.md#mobile-alerts).
- For Android, [choose a speech language](docs/en/recipients.md#speech-language) for each phone. Written alerts follow the HA server language.
- Open **Call**, **Crying**, **Motion** or **Sound** under **Alerts**. In [Snapshots and buttons](docs/en/alerts-settings.md#snapshots-and-actions), choose the snapshot and buttons for each camera. The former **Camera** selection now controls [experimental PiP on Android](docs/en/pip.md#from-a-notification) and **Camera & talk** on iPhone. Existing choices are preserved. Tapping the notification itself still opens the regular player.
- In **More → Checks and tests**, preview recipients or [send a test to one phone](docs/english.md#test-one-phone).

> [!WARNING]
> Keep an independent way to monitor your child. Video, alerts and motor controls can fail if a connection drops. Keep camera ports closed to the internet.

## Development

OpenAI Codex assisted with writing the code, tests, and documentation. The integration was tested on real hardware.

[Gallery with sample images and readings](docs/en/gallery.md) · [Security](SECURITY.en.md) · [Third-party notices](THIRD_PARTY_NOTICES.en.md) · [Release notes](CHANGELOG.en.md)
