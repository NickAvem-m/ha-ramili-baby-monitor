# Ramili Baby Monitor for Home Assistant

[Русский](README.md) · **English** · [Setup guide](docs/english.md) · [Gallery](docs/gallery.md) · [MIT](LICENSE)

[Video](docs/start.md) · [Profiles](docs/profiles.md) · [Dashboard](docs/dashboard.md) · [Talkback](docs/talk.md) · [Phone alerts](docs/english.md#4-select-phones-and-events) · [Advanced alerts](docs/notifications.md) · [Pan and tilt](docs/english.md#rv100-pan-and-tilt) · [PiP](docs/pip.md) · [HA MCP](docs/assistant.md) · [Troubleshooting](docs/help.md)

**[Step-by-step installation](docs/english.md)** · Home Assistant 2026.12 or later

First, back up Home Assistant and [check live video over ONVIF](docs/english.md#1-check-live-video). If Tuya Local by make-all is already installed, start with the second button.

| Steps | Open in Home Assistant |
|---|---|
| 1. Install **Tuya Local** | [![Open Tuya Local by make-all in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=make-all&repository=tuya-local&category=integration) |
| 2. Install **Ramili Baby Monitor** | [![Open Ramili Baby Monitor in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=NickAvem-m&repository=ha-ramili-baby-monitor&category=integration) |
| 3. Set up **Ramili Baby Monitor** | [![Start Ramili Baby Monitor setup](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ramili_talk) |

Confirm each installation in Marketplace. Start the setup wizard once both integrations are installed.

## About the project

**All the features of the Ramili RV100 and VRC400 cameras in Home Assistant. And a little more.**

- Live video with audio, fullscreen viewing and picture-in-picture (PiP)
- Phone-to-camera talkback and alerts from the physical call button
- Night light colors and effects, lullabies with volume and repeat controls
- Motion, crying and sound alerts
- Temperature and humidity
- Pan, tilt, swipe controls and automatic tracking on RV100
- Battery level and external power status on VRC400
- Add RV100 and VRC400 cameras one at a time in a single entry, including more than two of the same model
- Optional [notification snapshots and actions](docs/alerts-settings.md#snapshots-and-actions), a recent event log and checks for a frozen picture
- One-off lullaby countdowns and automatic timers that keep the original deadline across restarts
- Optional temperature and humidity graphs covering the last 24 hours
- [Connection and climate alerts, night light and lullaby timers](docs/monitoring.md#monitoring-and-timers)
- [Channel, sound, priority, per-phone and quiet hour settings](docs/alerts-settings.md#mobile-alerts)

The parent monitor still works. You can limit alerts to people at home and set a minimum talkback volume for each camera. Android phones can read selected alerts aloud and open the right camera with a tap.

| Feature | RV100 | VRC400 |
|---|---|---|
| Video through [ONVIF](https://www.home-assistant.io/integrations/onvif/) | Yes | Yes |
| [Tuya Local](https://github.com/make-all/tuya-local) profiles | [RV100](profiles/ramili_rv100.yaml) | [VRC400](profiles/ramili_vrc400.yaml) |
| Temperature, humidity, night light and events | Yes | Yes |
| Pan, tilt, joystick and swipes | [Built into the monitor card](docs/english.md#rv100-pan-and-tilt) | No motor |
| Battery and external power | — | [Low battery alerts](docs/english.md#low-battery-on-vrc400) |
| Android picture-in-picture | Optional | Optional |
| Phone-to-camera talkback | Optional | Optional |

![Ramili Home Assistant cards](assets/monitor.png)

*Genuine frontend components in an isolated demo. The [gallery](docs/gallery.md) uses stock photos and example readings.*

**Motion, crying and sound switches sync both ways.** Changing a switch in HA changes the corresponding parent monitor alerts. The monitor can change the same setting and HA reflects the camera report. To pause built-in phone alerts, choose Выключено on the dashboard.

## Install with HACS

**Ramili Talk became Ramili Baby Monitor in 0.4.0.** [Update your existing installation](docs/english.md#update-the-integration) to keep your camera pairings, saved phones and dashboard cards.

In Home Assistant Core 2026.12 or later, HACS is built into **Settings → Marketplace**. You can install the kit from a phone without access to the HA configuration folder. For initial pairing, open HA on a second screen so you can scan the QR code with Smart Life on your phone.

If Marketplace asks you to connect GitHub, confirm the code on GitHub and **open the same link again**. Skip any integration already installed.

1. Sign in as an HA administrator and make a backup. Set up ONVIF with at least one **H.264** profile. [Open Tuya Local by make-all in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=make-all&repository=tuya-local&category=integration). Confirm the repository and select **Install**.
2. [Open Ramili Baby Monitor in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=NickAvem-m&repository=ha-ramili-baby-monitor&category=integration), confirm the repository and select **Install**. Refresh the page. If prompted to restart, wait for both installations to finish, check the configuration and restart HA once.
3. After installation, [start setup](https://my.home-assistant.io/redirect/config_flow_start/?domain=ramili_talk) or go to **Settings → Devices & services → Add integration → Ramili Baby Monitor**. Confirm profile and blueprint installation. If **Profiles ready** appears, close it and [add the cameras in Tuya Local](docs/english.md#3-connect-the-controls) with protocol **3.5**. In **Choose the type of device**, match the profile to the model printed on the camera. Reopen Ramili Baby Monitor, select the model, then choose the ONVIF camera and Tuya Local speaker volume for that device. Select **Add another camera** for each additional camera, then **Save list**.
4. Refresh HA. Open an editable dashboard or [create a blank one](docs/english.md#5-add-the-dashboard-and-check-delivery). Select **Add card → Ramili · Видеоняни**. Choose **Вид → Монитор** (monitor). Under **Камера**, select one camera or **Все подключённые** (all connected cameras). Save the card. For a second card with camera settings, choose **Вид → Настройки**.

![View and camera selection in the Ramili card editor](assets/editor.png)

Use **⋮ → Reconfigure** on the existing integration entry to [add cameras later](docs/english.md#3-connect-the-controls). To see graphs, enable **Temperature and humidity graphs** in the settings card editor.

![Adding a camera to the integration](assets/add-camera.png)

**Play a lullaby for half an hour.** Expand **Рация и колыбельные** below the video. Under **Timer**, choose **30 min**, then tap **Включить** (Play). This camera now plays for 30 minutes each time. To [change the current countdown only](docs/monitoring.md#sleep-timers), pick a duration while the music is playing.

![Choosing a duration before playback](assets/timer-start.png)

Each RV100 gets a directional pad and swipe controls automatically. [Check that the motor stops](docs/english.md#rv100-pan-and-tilt) before using the joystick. If a card already specifies a script, it keeps using that script with a single set of controls. Clear the script field to switch to built-in control.

For talkback, an administrator must approve the Smart Life QR login in the matching supported region (EU or WE). The web portal requires internet and may change. Use HTTPS on a phone on the same local network. Stop camera movement before talking. Audio goes to the camera over WebRTC. Under **Configure → Talkback volume**, set a minimum of 1–10 per camera (default 7) or 0 to leave the volume alone. Talkback raises lower levels temporarily and tries to restore the previous volume when the call ends. Tuya Local updates and event reporting may pause during a call. Verify the speaker level and sensor updates after hanging up.

If the links do not open, go to **Settings → Marketplace → Add from link**. Add and install each repository separately, in this order. Choose **Integration** if prompted.

```text
https://github.com/make-all/tuya-local
```

```text
https://github.com/NickAvem-m/ha-ramili-baby-monitor
```

Open **Configure → [Connections](docs/english.md#3-connect-the-controls)** to check the ONVIF camera, Tuya Local speaker volume and saved Smart Life pairing for each camera. Follow the links there to manage ONVIF and Tuya Local. To [link Smart Life for talkback](docs/english.md#talkback), open the talkback controls under the video.

After saving a page, you can continue in the same window. To leave a form without saving, choose **← All settings** under **Action**, then **Continue**.

![Fullscreen controls](assets/large-player.jpg)

## Choose phones and events

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Phones and events**. Select the Companion phones and events, then name each phone. You can add more than two phones. **Все** (All) sends alerts to every selected phone. Link a person to each phone for home-only delivery. Choose a delivery mode on the monitor card after initial setup. Saving the same recipients again keeps that mode. No notification automation is required.

| Phones and events | Individual recipient |
|---|---|
| ![Phones](assets/phones.png) | ![Recipient](assets/owner.png) |

![Recipient modes](assets/recipients.png)

Under **Configure → [Notification appearance](docs/english.md#notification-appearance)**, set camera names and select an entry from **Dashboard and view**. On a recognized Android phone, iPhone or iPad, tap an event notification to open the camera with talkback controls over the selected view. The microphone stays off until you start talking. On Android, the default channels are `alarm_stream` for calls and **Baby monitors** for other events on English HA servers. On iOS you can set a sound and priority per event. Critical alerts require explicit confirmation and iOS permission.

Under **Configure → Voice on Android**, choose which events to read aloud. Voice starts off. **Media** uses media volume. **Alarm** uses the phone’s current alarm volume and may be audible on vibrate.

Under **Configure → [Monitoring and timers](docs/monitoring.md#monitoring-and-timers)**, choose a camera and open **Connection, power and alerts** to enable [snapshots and notification buttons](docs/alerts-settings.md#snapshots-and-actions). Keep frame checks off when using battery power. **Configure → [Event log](docs/alerts-settings.md#event-log)** shows up to 50 recent events since HA started. Verify delivery on the phone itself.

Choose **Test notification** or **Test voice**, select one saved phone and confirm. These [tests](docs/english.md#test-one-phone) work even with delivery turned off. Choose a camera and event to test its link. The plain text option checks delivery only. Use **Setup check** and **Who would receive an alert now?** to review your settings without sending anything.

See the [English instructions](docs/english.md#5-add-the-dashboard-and-check-delivery) for mode names. [Switch from existing automations](docs/english.md#switch-from-existing-automations) without duplicate messages.

## Basic cards and optional automations

**Start with [the setup guide](docs/english.md).** The automation blueprints require Home Assistant Core 2026.12 or later. Open the downloaded [offline card builder](tools/card-builder.html) in a browser to generate a dashboard card. The builder, blueprint forms and entity names use Russian labels. The guide explains the key labels in English.

The [event blueprint](blueprints/automation/ramili/event-alert.yaml) handles calls, motion, crying and sound. It verifies the timestamp reported by the camera so that a reconnect is less likely to replay an old alert. For custom delivery, exclude the same event from built-in alerts. A call alert never opens your phone microphone automatically.

> [!WARNING]
> Keep an independent way to monitor your child. This is a community project and cannot guarantee continuous video, alerts or safe motor operation. Do not expose camera ports to the internet. Cloud-assisted enrollment and phone notifications may require internet access.

The optional integration also includes server code. End calls and remove the Ramili Baby Monitor entry before removing its files. Ramili Baby Monitor checks for missing profiles at startup and after Marketplace reports a Tuya Local installation. With one or more linked, enabled cameras, the Marketplace installation restores both bundled profiles. File installations restore profiles for linked, enabled cameras only. Back up your edits before updating Tuya Local, which may replace its entire devices folder. Existing files are preserved. Conflicts appear in HA notifications. Without Ramili Baby Monitor, restore missing profiles from your installation ZIP. See [security](SECURITY.md), [testing](docs/testing.md), [third-party notices](THIRD_PARTY_NOTICES.md) and [release notes](CHANGELOG.md).
