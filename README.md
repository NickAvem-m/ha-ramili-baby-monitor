# Ramili Baby Monitor for Home Assistant

**English** · [Русский](README.ru.md) · [Installation](docs/en/install.md) · [Gallery](docs/en/gallery.md) · [Phone alerts](docs/en/recipients.md) · [Troubleshooting](docs/en/help.md)

<details>
<summary><strong>All guides</strong></summary>

- **Get started** · [Install](docs/en/install.md) · [First video](docs/en/start.md) · [Tuya Local profiles](docs/en/profiles.md) · [Dashboard cards](docs/en/dashboard.md) · [Single-page guide](docs/english.md)
- **Camera controls** · [Talkback](docs/en/talk.md) · [Pan, tilt and swipes](docs/en/ptz.md) · [PiP](docs/en/pip.md) · [Add or replace cameras](docs/en/extra-cameras.md) · [Monitoring and timers](docs/en/monitoring.md)
- **Notifications** · [Choose phones](docs/en/recipients.md) · [Speech on Android](docs/en/recipients.md#voice-on-android) · [Android channels, iPhone and pauses](docs/en/alerts-settings.md) · [Open a camera](docs/en/recipients.md#notification-appearance) · [Automation blueprints](docs/en/notifications.md)
- **Reference** · [Features](#camera-features) · [Gallery](docs/en/gallery.md) · [Checks after setup](docs/en/testing.md) · [Updates and recovery](docs/en/help.md#updates-and-recovery) · [HA MCP](docs/en/assistant.md)
- **Project** · [Release notes](CHANGELOG.en.md) · [Security](SECURITY.en.md) · [Contributing](CONTRIBUTING.en.md) · [License](LICENSE) · [Credits and photos](THIRD_PARTY_NOTICES.en.md)

</details>

Stream video from **RV100** and **VRC400** cameras in Home Assistant, talk through the cameras and receive phone alerts. Show a single camera or all connected cameras on one dashboard.

![Two camera streams, sensor readings and controls](assets/en/monitor.png)

*The examples use [CC0 photographs](THIRD_PARTY_NOTICES.en.md#photos-and-interface) and demo readings.*

## Install in Marketplace

Use Home Assistant Core **2026.12 or later**. Sign in as an administrator, back up Home Assistant and [check H.264 video over ONVIF](docs/en/start.md).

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

On **Prepare cameras**, confirm the profiles and blueprints. At **Profiles ready**, [add each camera in Tuya Local](docs/en/profiles.md). Use the same IPv4 address as ONVIF, select protocol **3.5** and match the profile to the camera label.

Return to Ramili Baby Monitor. Under **Camera and speaker**, [check the suggested pair](docs/en/install.md#match-video-and-speaker) or select the matching ONVIF video and Tuya Local speaker. Confirm each pair, then choose **Save list**.

[Step-by-step installation](docs/en/install.md) · [Add another camera](docs/en/extra-cameras.md) · [Update Ramili](docs/en/help.md#update-ramili)

## Camera features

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

## Dashboard

Refresh HA. Choose **Edit → Add card → Ramili · Baby monitors**. Select **View → Monitor** for live video or **View → Settings** for controls and diagnostics. Choose a camera or **All cameras** and save. [Dashboard examples](docs/en/dashboard.md)

| Card editor | Camera and speaker |
|---|---|
| ![Choose a view and camera](assets/en/editor.png) | ![Match the camera and its speaker](assets/en/add-camera.png) |

![Camera settings and diagnostics](assets/en/settings.png)

### Ramili settings

As an administrator, tap **Ramili settings** next to **Event log** at the bottom of the **Settings** card. [Manage cameras](docs/en/dashboard.md#ramili-settings), link Smart Life, set timers, configure [phone alerts](#phone-alerts) and check delivery. Use **Back** for the previous step or **Overview** to return to the main screen.

Under **Cameras**, tap a camera to open its [timers and checks](docs/en/monitoring.md). Open **Camera assignments** to add, replace or remove a camera.

![Ramili settings overview](assets/en/settings-window.png)

### Night light and lullabies

Choose a night light color and effect, a melody, repeat mode and speaker volume. Available effects depend on firmware.

![Night light and lullaby controls](assets/en/light.png)

Open **Talk and lullabies**, choose **30 min** and tap **Play**. HA will stop the music after half an hour on each start. During playback [timer changes](docs/en/monitoring.md#sleep-timers) affect only the current session.

![Choosing a timer before playback](assets/en/timer-start.png)

### Detection and diagnostics

| RV100 detection and tracking | VRC400 battery and external power |
|---|---|
| ![Sensitivity and tracking](assets/en/detection.png) | ![Battery, power and diagnostics](assets/en/battery.png) |

## Fullscreen and pan controls

Tap the picture to open the player. On RV100, [check motor stop](docs/en/ptz.md#check-motor-stop) before using the arrows. The red square stops movement.

![RV100 landscape video and directional pad](assets/en/large-player.jpg)

| Camera window | Portrait fullscreen |
|---|---|
| ![Camera player](assets/en/dialog.jpg) | ![Portrait view](assets/en/portrait-player.jpg) |

Hide the directional pad with the corner arrow and restore it with the four-arrow button. On supported devices swipe down to exit fullscreen after ending talkback and resetting zoom.

![Collapsed directional pad](assets/en/folded.jpg)

Tap an arrow for a step or hold to move farther. Choose **Swipes** for the joystick. Use **Done** to return or wait 20 seconds without input.

![Joystick over the picture](assets/en/swipes.png)

![RV100 controls](assets/en/thin.png)

VRC400 offers sound, talkback and PiP in fullscreen.

![Portable camera fullscreen](assets/en/portable.jpg)

## Picture-in-picture

Tap **PiP** for a floating window on supported Android devices. Hold for a movable mini-player inside HA. Pinch to resize it. [Android setup](docs/en/pip.md)

![In-app mini-player](assets/en/mini-player.jpg)

## Talkback

Connect to your home network. Expand **Talk and lullabies → [Link to Smart Life](docs/en/talk.md)**. After pairing, tap **Talk**, wait for **Speak now** and tap **Stop** to finish.

![Talk and lullabies](assets/en/talk.png)

![Speaking in fullscreen](assets/en/speaking.jpg)

![Active talkback on the dashboard](assets/en/active.png)

| Smart Life pairing | Audio settings |
|---|---|
| ![Select the account region](assets/en/enroll.png) | ![Latency measurement](assets/en/audio.png) |

On the **Settings** card, administrators can set [Talkback volume](docs/en/talk.md#talkback-volume) for each camera. By default HA raises lower levels to **7 out of 10** during calls and tries to restore the previous volume afterwards. Choose **0** to leave the level unchanged.

![Minimum speaker level during calls](assets/en/volume.png)

During a call, HA pauses Tuya Local communication with that camera. Some events may be missed.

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

- Under **Cameras → Names and view**, choose [camera names and the destination view](docs/en/recipients.md#notification-appearance). Use **Alerts → Edit multiple events** for shared [Android and iPhone settings](docs/en/alerts-settings.md#mobile-alerts).
- For Android, [choose a speech language](docs/en/recipients.md#speech-language) for each phone. Written alerts follow the HA server language.
- Open **Call**, **Crying**, **Motion** or **Sound** under **Alerts**. In [Snapshots and buttons](docs/en/alerts-settings.md#snapshots-and-actions), choose the snapshot and buttons for each camera. The former **Camera** selection now controls [experimental PiP on Android](docs/en/pip.md#from-a-notification) and **Camera & talk** on iPhone. Existing choices are preserved. Tapping the notification itself still opens the regular player.
- In **More → Checks and tests**, preview recipients or [send a test to one phone](docs/en/recipients.md#test-one-phone).

Administrators can open the [Event log](docs/en/alerts-settings.md#event-log) at the bottom of **Settings** to see up to 50 recent camera events since HA started. Verify phone delivery separately.

![Recent events for the selected cameras](assets/en/journal.png)

## Check the setup

Open **Ramili settings → More → Checks and tests**. Check ONVIF, Tuya Local and the Smart Life link. **Who would receive an alert now?** previews recipients and speech without sending a message. Use **Test notification** or **Test voice** to [test one phone](docs/en/recipients.md#test-one-phone).

| Camera status | Recipient preview |
|---|---|
| ![Setup checks](assets/en/setup-check.png) | ![Current recipients](assets/en/routing.png) |

[Verification checklist](docs/en/testing.md) · [Tuya Local profile recovery](docs/en/help.md#tuya-local-updates) · [Troubleshooting](docs/en/help.md)

> [!WARNING]
> Keep an independent way to monitor your child. Video, alerts and motor controls can fail if a connection drops. Keep camera ports closed to the internet.

## Development

OpenAI Codex assisted with writing the code, tests, and documentation. The integration was tested on real hardware.

[Gallery with sample images and readings](docs/en/gallery.md) · [Security](SECURITY.en.md) · [Third-party notices](THIRD_PARTY_NOTICES.en.md) · [Release notes](CHANGELOG.en.md)
