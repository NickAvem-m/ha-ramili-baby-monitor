# Set up a Ramili camera in Home Assistant

[English overview](../README.en.md) · [Screenshots](gallery.md) · [Русская версия](install.md)

[Video](#1-check-live-video) · [Marketplace](#2-install-in-marketplace) · [Camera controls](#3-connect-the-controls) · [Phones](#4-select-phones-and-events) · [Dashboard](#5-add-the-dashboard-and-check-delivery) · [Talkback](#talkback) · [Pan and tilt](#rv100-pan-and-tilt) · [PiP](#picture-in-picture-on-android) · [Updates](#update-the-integration) · [Help](#troubleshooting)

Use **Home Assistant Core 2026.12 or later**. Sign in as an administrator and make a backup under **Settings → System → Backups**. Keep the parent monitor available during setup and restarts.

## 1. Check live video

1. Open the camera in Smart Life or Tuya Smart. Enable ONVIF in camera settings and set a unique password if prompted. Note the ONVIF username and port.
2. Find the camera’s local IPv4 address in your router. Reserve it in DHCP if possible. Keep camera ports closed to the internet.
3. In Home Assistant (HA), open **Settings → Devices & services → Add integration → [ONVIF](https://www.home-assistant.io/integrations/onvif/)**. Choose the camera or enter its address and ONVIF port. Enter the camera’s ONVIF credentials.
4. Open the camera entity and check that the picture updates. ONVIF in HA needs at least one **H.264** stream. If the camera offers only H.265, check whether you can change one stream to H.264. Repeat for each camera.

## 2. Install in Marketplace

Follow each link and select **Install** in [Marketplace](https://www.home-assistant.io/integrations/marketplace/). Skip integrations you already use. If HA asks you to connect GitHub, confirm the code on GitHub, return to HA and follow the same link again.

| Integration | Open in Home Assistant |
|---|---|
| 1. **Tuya Local** by make-all | [![Open Tuya Local in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=make-all&repository=tuya-local&category=integration) |
| 2. **Ramili Baby Monitor** | [![Open Ramili Baby Monitor in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=NickAvem-m&repository=ha-ramili-baby-monitor&category=integration) |

<details>
<summary>If the Marketplace buttons do not open</summary>

Go to **Settings → Marketplace → Add from link**. Enter each address separately, choose **Integration** if prompted and select **Add**. Install Tuya Local first.

```text
https://github.com/make-all/tuya-local
```

```text
https://github.com/NickAvem-m/ha-ramili-baby-monitor
```

</details>

Refresh HA. If prompted to restart, wait for both installations to finish, check the configuration under **Tools → YAML** and restart HA.

Open **Settings → Devices & services → Add integration → Ramili Baby Monitor** or use this button.

[![Start Ramili Baby Monitor setup](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ramili_talk)

On **Prepare cameras**, confirm installation of the profiles and blueprints. At **Profiles ready**, leave this window open and start step 3 in another tab. If **New camera** opens instead, [check the camera assignment](#match-video-and-speaker).

| Prepare cameras | Profiles ready |
|---|---|
| ![Profile and blueprint confirmation](../assets/prepare.png) | ![Connecting the cameras](../assets/connect.png) |

## 3. Connect the controls

Use one **Tuya Local** entry per camera. These profiles require Tuya Local by make-all. LocalTuya and the built-in Tuya integration use different formats.

1. In **Settings → Devices & services → Add integration**, select **Tuya Local**. Choose cloud-assisted setup. If prompted, find your user code in Smart Life under **Profile → Settings → Account and Security**.
2. Enter the code in Tuya Local on a computer or tablet. On your phone, open **Smart Life → + → Scan**, scan the QR code and confirm. If your account is linked, select the camera directly.
3. Select **None** if asked for a hub. Close Smart Life before testing the local connection. Check the detected address or enter the **same IPv4 address you used for ONVIF**. HA compares the addresses exactly.
4. Select protocol **3.5**. Leave **Poll only** off so HA can receive events. On **Choose the type of device**, match **Device type** to the model printed on the camera. Name the device and save.

| Ramili RV100 (`ramili_rv100`) | Ramili VRC400 (`ramili_vrc400`) |
|---|---|
| ![RV100 device type](../assets/profile-rv100.png) | ![VRC400 device type](../assets/profile-vrc400.png) |

### Match video and speaker

1. Return to **Profiles ready** and continue. If you closed the window, open **Add integration → Ramili Baby Monitor** again.
2. On **New camera**, select the model, **ONVIF camera** and **Tuya Local speaker volume** for the same device. The speaker control is **Громкость** (1–10). On VRC400, **Порог разряда** sets the battery threshold.
3. Confirm the pair. Under **Cameras**, choose **Add another camera** for each additional device. Finish with **Save list**.

![Pairing a camera with its speaker](../assets/add-camera.png)

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Connections**. Check the ONVIF camera and Tuya Local volume. Smart Life shows **Not linked** until you [set up talkback](#talkback).

| Settings | Connections |
|---|---|
| ![Integration settings](../assets/options.png) | ![Camera and speaker status before talkback setup](../assets/connections.png) |

To leave a settings page without saving, choose **← All settings** or **← Back** under **Action**, then **Continue**.

To add or change a camera later, open **⋮ → Reconfigure** on the Ramili entry. Choose **Add another camera**, **Edit assignment** or **Remove from list**, then **Save list**. Changing camera assignments switches phone delivery off. Dismiss old alerts, check each video and speaker, then [choose a delivery mode](#5-add-the-dashboard-and-check-delivery) again.

## 4. Select phones and events

Skip to [the dashboard](#5-add-the-dashboard-and-check-delivery) if you do not need phone alerts.

1. Sign in to this HA server in [Home Assistant Companion](https://companion.home-assistant.io/docs/notifications/notifications-basic/) on each phone. Allow notifications and give each device a unique name. In HA, check **Settings → Devices & services → Mobile App** for an enabled `notify` entity per phone.
2. Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Phones and events**. Select the phones and at least one event. The selection applies to all cameras.
3. Give each phone a unique **Display name** of 1–32 characters. For home-only alerts, link each phone to a person tracked in **Settings → People**. Otherwise choose **No presence check**. Complete the last form and [enable delivery on the dashboard](#5-add-the-dashboard-and-check-delivery).

| Phones and events | Name and presence |
|---|---|
| ![Companion phones and events](../assets/phones.png) | ![Recipient settings](../assets/owner.png) |

Changing the phone list, names or linked people switches delivery and voice off. Select a delivery mode and any spoken events again. Reordering phones keeps these settings.

### Notification appearance

In **Configure → Notification appearance**, enter camera names and select **Dashboard and view**. Choose a view all recipients can access. If the view is missing, choose **Enter a path manually…** and enter only the path, such as `/dashboard-cameras/monitor`. Omit the server address, query and fragment.

![Choosing a dashboard and view](../assets/dashboard-picker.png)

Tapping a camera event in Companion for Android or iOS opens that camera over the selected view. The microphone stays off until you start talkback.

- Under **Android channels**, choose a channel and importance for each event. Adjust an existing channel’s sound in Android settings.
- Under **iPhone sounds and priorities**, choose a sound and priority per event. Critical alerts need confirmation in HA and permission on the phone.
- Set exclusions and pauses in **Individual phone settings**. Use **Quiet hours and repeats** to limit motion and sound alerts. [Mobile alert settings](alerts-settings.md#mobile-alerts)
- In **Monitoring and timers**, select a camera and open **Connection, power and alerts** for [snapshots and notification buttons](alerts-settings.md#snapshots-and-actions) and [frame checks](monitoring.md#frame-checks). Snapshots may appear on the lock screen. Frame checks increase battery use.

### Read alerts aloud on Android

In **Configure → Voice on Android**, choose **Events to announce**. An empty list turns speech off. Under **Phone volume**, select **Media** or **Alarm**. Speech uses the phone’s current volume for that stream. **Alarm can be audible on vibrate.**

### Test one phone

Use **Configure → Who would receive an alert now?** to preview recipients without sending anything.

For a live test, choose **Test notification** or **Test voice** and select one phone. For a notification, choose a camera event to test its link or plain text to test delivery alone. Tick the confirmation box, select **Send test** under **Action** and continue. Check the phone itself. Tests bypass delivery mode, presence, exclusions and pauses. They may sound in Silent mode.

## 5. Add the dashboard and check delivery

Refresh HA and open an editable dashboard. To create one, open **Settings → Dashboards → Add dashboard**, choose a blank dashboard, name it and save.

1. Enter edit mode. In a Sections view, add a section if needed. Select **Add card → Ramili · Видеоняни**.
2. Choose **Вид → Монитор** (monitor). Under **Камера**, select one camera or **Все подключённые** (all connected cameras). Save the card.
3. For camera controls and diagnostics, add another card with **Вид → Настройки** (settings). Enable **Temperature and humidity graphs** for [24 hours of history](monitoring.md#temperature-and-humidity). Exit edit mode.

![View and camera selection](../assets/editor.png)

**Motion, crying and sound detection sync with the parent monitor in both directions.** To silence only your phones, use **Уведомления и вызов** above the video. This menu appears when you save a phone.

| Option | Delivery |
|---|---|
| Выключено | Off (default) |
| Только дома | Phones whose linked person is currently `home` in HA |
| Все | All selected phones |
| Только … | Only the named phone |

If you created a dashboard, [select it for notifications](#notification-appearance). Choose **Только …** for your phone and [test a camera event](#test-one-phone). Check that tapping the alert opens the correct camera. Then select your usual delivery mode.

### Lullabies and night light

Expand **Рация и колыбельные** below the video. Choose a melody, repeat mode and volume. Under **Timer**, choose a duration before tapping **Включить** (Play). This duration applies each time the camera starts a lullaby. During playback, changing or cancelling the timer affects only that session.

![Choosing a duration before playback](../assets/timer-start.png)

For automatic night light shutoff and dimming, open **Configure → Monitoring and timers**, select a camera and choose **Lullaby and night light timers**. [Timer settings](monitoring.md#sleep-timers)

### Low battery on VRC400

Enable **Low battery on VRC400** in **Phones and events**. When unplugged, the camera triggers an alert as its battery level drops to or below the threshold. In [Monitoring and timers](monitoring.md#connection-and-power), choose 10–50% or leave the field blank for the camera threshold. A separate critical alert applies at 10%. Crossing both thresholds in one update sends one alert.

## Talkback

Talkback needs HTTPS, microphone permission and a direct IPv4 WebRTC connection from the phone or browser to the camera. Connect to the home network. For pairing, use one Smart Life account containing the selected cameras and an internet connection.

1. As an HA administrator, open **Рация и колыбельные** under the video on a computer. Choose your account region **EU** or **WE**, then **Связать со Smart Life** (link Smart Life). In Smart Life on your phone, tap **+ → Scan** and approve the QR login. Talkback uses a separate code from Tuya Local.
2. Under **Configure → Talkback volume**, set the camera’s minimum speaker level from **1–10** (default **7**). Choose **0** to leave volume unchanged. Talkback temporarily raises lower levels and tries to restore the previous volume afterwards unless you change it during the call.
3. Check the picture and wait for the motor to stop. Tap **Говорить** (Speak) once, allow microphone access and wait for **Говорите**. Tap **Стоп** to finish. Transmission lasts up to 25 seconds.

Tuya Local controls, sensor updates and alerts may pause during a call. Check the speaker level and sensor readings afterwards.

## RV100 pan and tilt

1. Check that the cable can move freely and power is accessible. Open the camera’s Tuya Local device page in another tab and locate **PTZ стоп**. Avoid the individual direction buttons on that page. They can leave the motor running.
2. End talkback and disable privacy and tracking. On the monitor card, press **Стоп**, then tap one arrow briefly. Watch the camera stop. **If it keeps moving, press Стоп, try PTZ стоп on the device page and safely disconnect power if necessary.**
3. Hold an arrow for a longer turn. Release it to stop. Tap **Свайпы** (swipes) to use the joystick or swipe on the video. Tap **Готово** (done) to exit. Wait for the motor to stop before starting talkback.

![RV100 joystick and swipe controls](../assets/swipes.png)

## Picture-in-picture on Android

Allow picture-in-picture for Home Assistant Companion in Android settings. End talkback and open the camera video. Tap the picture to show the player controls.

- **Tap PiP** to request a floating window over other apps. If video stays fullscreen, use the Home gesture.
- **Hold PiP for half a second** and release to open a movable mini-player inside HA. Pinch to resize.

## Update the integration

End talkback, wait for the motor to stop and back up HA. Open **Settings → Marketplace → Installed → Ramili Baby Monitor** and select the update. Check the HA configuration, restart when prompted and refresh the browser or Companion. Check video and delivery mode.

### Profile recovery after Tuya Local updates

With a linked, enabled camera, Ramili checks both camera profiles on HA startup and after a detected Tuya Local update. It restores missing profiles and preserves existing files. Check HA notifications for conflicts. If a camera still shows a setup error after recovery, reload its Tuya Local entry and check its sensor readings.

## Troubleshooting

| Symptom | Check |
|---|---|
| Camera assignment rejected | Match the IPv4 address, model, protocol **3.5** and speaker control in [step 3](#3-connect-the-controls). |
| No phone alerts | Check camera detection, the dashboard delivery mode and **Configure → Who would receive an alert now?**. [Event log](alerts-settings.md#event-log) shows events received by HA. Verify delivery on the phone. |
| Duplicate messages | Check **Settings → Automations & scenes**. Enable each event in either an automation or **Phones and events**. |
| Tap opens the wrong view | Check [Notification appearance](#notification-appearance) and each recipient’s dashboard access. Send a fresh camera event test. |
| Missing RV100 controls | Check permissions for the ONVIF camera and Tuya Local entities. Keep the default icons for direction, stop and privacy controls. |
| Microphone unavailable | Check HTTPS, microphone permission and local camera access. Remote access to HA alone cannot establish the direct audio connection. |

[Security](../SECURITY.md) · [Gallery](gallery.md) · [Optional HA MCP assistance in Russian](assistant.md)
