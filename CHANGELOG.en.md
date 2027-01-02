# Releases

[Русский](CHANGELOG.md) · [Installation](docs/en/install.md) · [GitHub releases](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases)

## 0.13.0 · Video checks and ONVIF recovery

- If playback stops, Ramili [covers the last frame with a warning](docs/en/monitoring.md#if-video-stops). Checks run in the background during normal startup and require no additional snapshots or preloading.
- If the required ONVIF record is disabled in Home Assistant, Ramili cards keep the camera name visible and explain how to recover video. Under **Settings → System → Repairs**, administrators can [review the assignment and confirm the change](docs/en/dashboard.md#automatic-video-selection).

## 0.12.0 · Video selection after reconnection

- If Home Assistant creates a different video entity for the same camera, Ramili can select it automatically. The ONVIF connection, serial number and video profile must match.
- The dashboard, connection checks, snapshots and notification links share the same source. Talkback stays paired.
- Added `custom:ramili-video-source` for [cards with a fixed camera ID](docs/en/dashboard.md#automatic-video-selection).

## [0.11.1](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.11.1) · Connection alerts

- When both video and controls go offline, each phone gets one **Baby monitors · camera name** alert. If only one is unavailable, the message identifies it.
- If an unplugged VRC400 reports 0% and controls go offline within 10 minutes, the alert mentions a possible flat battery.
- Restarting Home Assistant no longer repeats the same outage alert on the same phone. A single recovery message follows once the connection is stable.
- Updated the notification previews in settings.

If the camera was already offline when you upgraded from 0.11.0, you may receive one combined alert. Earlier versions did not save ongoing outages.

## [0.11.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.11.0) · Camera settings and phone alerts

- **Ramili settings** now shows events and phones in one table. Tap an icon under a phone name to enable alerts, choose Android speech or turn off that event for the phone.
- An orange dot marks an alert that would be skipped right now. **Who gets it?** explains why without sending a message. The overview now reflects home-only delivery and configured speech settings.
- Open an event to choose a snapshot and buttons for each camera. Calls, crying, motion and sound can each have a different set. Alerts no longer include a long explanation of the pause button.
- Timers and monitoring checks are available directly under each camera. Navigation and dark mode have been updated.

**Android PiP is experimental.** The PiP button in a notification opens the camera and requests fullscreen while the video loads. Tap **Open PiP** if prompted. Tapping the notification itself opens the regular player. The iPhone action remains **Camera**.

## [0.10.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.10.0) · Dashboard settings

Admins can add or replace a camera, set up talkback, timers, monitoring and alerts, open the event log and test delivery from the Settings card. Each section has Back and All settings buttons.

Choose recipients, Android channel, importance, speech and iPhone options for each event. The VRC400 low battery warning and the critical alert at 10% have separate rules. Preview a notification without sending it.

## [0.9.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.9.0) · English and Russian

Localized camera controls, talkback, pan and tilt, event log and settings. Select the language of spoken text per Android phone. English Tuya Local profiles and blueprints for new installations.

## [0.8.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.8.0) · Camera and notification settings

Pair ONVIF and Tuya Local cameras, select events and manage three groups of settings. Admins can adjust minimum talkback volume per camera and view a shared event log.

## [0.7.1](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.7.1) · Lullaby duration

Choose a duration before playback or change the current countdown.

## [0.7.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.7.0) · Cameras, timers and alerts

Add cameras individually, navigate settings, set a sleep timer, attach snapshots and buttons to notifications, review events, check video updates and display room sensor graphs.

## [0.6.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.6.0) · RV100 pan and tilt

Directional pad, joystick and swipes through Tuya Local.

## [0.5.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.5.0) · Monitoring and timers

Android channels, iPhone sounds, delivery rules, connection, power and climate monitoring, timers for the night light and music, and ONVIF presets.

## [0.4.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.4.0) · Connection status

Check ONVIF, Tuya Local and Smart Life. Delivery stops if recipients change.

## [0.3.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.3.0) · Open a camera from a notification

Android links to cameras, custom camera names, event icons and a 10% VRC400 battery warning.

## [0.2.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.2.0) · Speech and talkback volume

Android speech, notification and speech tests, minimum talkback volume per camera.

## [0.1.1](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.1.1) · Marketplace installation

Marketplace links for both integrations, HACS and Hassfest checks.

## [0.1.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.1.0) · RV100 and VRC400 baby monitors

Video, talkback, night light, lullabies, camera controls, alerts and Tuya Local profile recovery.
