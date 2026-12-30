# Set up a Ramili camera in Home Assistant

[All guides](../README.md) · [Quick overview](../README.en.md) · [Installation](en/install.md) · [Screenshots](en/gallery.md) · [Русская версия](install.md)

[Video](#1-check-live-video) · [Marketplace](#2-install-in-marketplace) · [Camera controls](#3-connect-the-controls) · [Phones](#4-select-phones-and-events) · [Dashboard](#5-add-the-dashboard-and-check-delivery) · [Event log](#event-log) · [Talkback](#talkback) · [Pan and tilt](#rv100-pan-and-tilt) · [PiP](#picture-in-picture-on-android) · [Updates](#update-the-integration) · [Help](#troubleshooting)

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

On **Prepare cameras**, confirm installation of the profiles and blueprints. New files use Russian if the HA server language is Russian and English otherwise. Existing files are preserved.

At **Profiles ready**, leave this window open and start step 3 in another tab. If **New camera** opens instead, [check the camera assignment](#match-video-and-speaker).

| Prepare cameras | Profiles ready |
|---|---|
| ![Profile and blueprint confirmation](../assets/en/prepare.png) | ![Connecting the cameras](../assets/en/connect.png) |

## 3. Connect the controls

Use one **Tuya Local** entry per camera. These profiles require Tuya Local by make-all. LocalTuya and the built-in Tuya integration use different formats.

1. In **Settings → Devices & services → Add integration**, select **Tuya Local**. Choose cloud-assisted setup. If prompted, find your user code in Smart Life under **Profile → Settings → Account and Security**.
2. Enter the code in Tuya Local on a computer or tablet. On your phone, open **Smart Life → + → Scan**, scan the QR code and confirm. If your account is linked, select the camera directly.
3. Select **None** if asked for a hub. Close Smart Life before testing the local connection. Check the detected address or enter the **same IPv4 address you used for ONVIF**. HA compares the addresses exactly.
4. Select protocol **3.5**. Leave **Poll only** off so HA can receive events. On **Choose the type of device**, match **Device type** to the model printed on the camera. Name the device and save.

| Ramili RV100 (`ramili_rv100`) | Ramili VRC400 (`ramili_vrc400`) |
|---|---|
| ![RV100 device type](../assets/en/profile-rv100.png) | ![VRC400 device type](../assets/en/profile-vrc400.png) |

### Match video and speaker

1. Return to **Profiles ready** and continue. If you closed the window, open **Add integration → Ramili Baby Monitor** again.
2. On **New camera**, select a pair under **Camera and speaker**. If only one pair matches, HA selects it for you. Check that the model, ONVIF video and Tuya Local speaker belong to the same camera.
3. If the pair is missing, select **Choose manually**. When there are no matches, the fields appear directly. Set **Model**, **ONVIF camera** and **Tuya Local speaker volume**. Choose the 1–10 speaker volume control. On VRC400, the other number controls the low battery threshold.
4. Confirm the pair. Under **Cameras**, choose **Add another camera** for each additional device. Finish with **Save list**.

![Pairing a camera with its speaker](../assets/en/add-camera.png)

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Checks and tests**. Look for check marks beside **ONVIF**, **Tuya Local** and **Profile**. A dash beside **Smart Life** means you still need to [link talkback](#talkback).

| Settings | Checks and tests |
|---|---|
| ![Integration settings](../assets/en/options.png) | ![Camera, profile and phone checks](../assets/en/setup-check.png) |

In the built-in HA forms, to leave a page without saving, choose **← All settings** or **← Back** under **Action**, then **Continue**.

To add or change a camera later, open **⋮ → Reconfigure** on the Ramili entry. Choose **Add another camera**, **Edit assignment** or **Remove from list**, then **Save list**. Changing camera assignments switches phone delivery off. Dismiss old alerts, check each video and speaker, then [choose a delivery mode](#5-add-the-dashboard-and-check-delivery) again.

## 4. Select phones and events

Skip to [the dashboard](#5-add-the-dashboard-and-check-delivery) if you do not need phone alerts.

1. Sign in to this HA server in [Home Assistant Companion](https://companion.home-assistant.io/docs/notifications/notifications-basic/) on each phone. Allow notifications and give each device a unique name. In HA, check **Settings → Devices & services → Mobile App** for an enabled `notify` entity per phone.
2. Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Notifications → Phones and names**. Select phones and press **Continue**.
3. Give each phone a unique **Display name** of 1–32 characters. Under **Person for home-only delivery**, select a person tracked in **Settings → People**. Phones set to **No presence check** are skipped in home-only mode.
4. On first setup, **Events** opens after the last phone. Choose at least one event for all cameras. To receive calls only, select **Call button** alone. Leave **Action** set to **Save** and press **Continue**. [Enable delivery on the dashboard](#5-add-the-dashboard-and-check-delivery).

![Companion phone selection](../assets/en/phones.png)

| Name and presence | Events |
|---|---|
| ![Recipient settings](../assets/en/owner.png) | ![Events for all cameras](../assets/en/events.png) |

Open **Notifications → By event** to change one event’s recipients, sound and speech. Renaming or reordering phones preserves the delivery mode and speech settings. A single selected phone stays selected under its new name. If you add, remove or replace a phone or change its owner, delivery and speech turn off. Select a delivery mode and any spoken events again.

### Notification appearance

In **Configure → Notifications → Camera names and notification link**, enter camera names for the dashboard and alerts. If **Camera names** appears, use the pencil to edit the list. Blank names use the model number.

Under **Dashboard and view**, select a view all recipients can access. If the view is missing, choose **Enter a path manually…** and enter only the path, such as `/dashboard-cameras/monitor`. Omit the server address, query and fragment.

Tap a camera alert in Companion for Android or iOS to open the camera over the selected view. The microphone stays off until you start talkback.

### Snapshots and buttons

In **Ramili settings → Alerts**, tap **Call**, **Crying**, **Motion** or **Sound**. In **Snapshots and buttons**, choose a snapshot and any combination of buttons for each camera. Tap **Save**.

- A snapshot shows a live frame fetched when the alert arrives. It may appear on the lock screen.
- On Android, [experimental PiP](en/pip.md#from-a-notification) replaces **Camera**. On iPhone the button stays **Camera & talk**. Your existing selection for each camera and event carries over. Tapping the notification body still opens the regular camera player.
- **Night light** turns on the light. **Pause 15 min** pauses motion and sound alerts from all cameras on this phone only. [Button availability](en/alerts-settings.md#snapshots-and-actions)

![Motion alert snapshot and button choices for each camera](../assets/en/attachments.png)

### Phone settings

Under **Configure → Notifications → By event**, open an event. Enable **Send notifications** and select **Recipients**. Delivery is limited to these phones within the current **Alerts and calls** mode.

- Set the Android channel and importance. Adjust an existing channel’s sound in Android settings.
- Choose an iPhone sound and priority. Critical alerts need confirmation in HA and permission on the phone.
- Set exclusions and pauses in **Individual phone settings**. Use **Quiet hours and repeats** to limit motion and sound alerts. [Mobile alert settings](en/alerts-settings.md#mobile-alerts)

### Read alerts aloud on Android

In **Configure → Notifications → By event**, choose an event. Under **Speech on Android**, select **Off**, **Media** or **Alarm**. Speech uses the phone’s current volume for that stream. **Alarm can be audible on vibrate.**

Choose [Speech language](en/recipients.md#speech-language) under **Ramili settings → Alerts → phone name → Language and exceptions** for each Android phone. **Auto** uses the server language. English and Russian are available for speech and voice tests. The phone's text-to-speech engine supplies the voice. Written alerts follow the server language.

### Test one phone

Open **Configure → Checks and tests → Who would receive an alert now?** to preview recipients without sending anything.

Return to **Checks and tests** and choose one test.

- **Test notification** sends one message without snapshots, buttons or speech. Under **Test case**, choose a camera event to check its link or **Plain text** to check delivery alone.
- **Test voice** speaks a test phrase on one Android phone using the shared stream shown in the test. The stream may differ from an individual event’s setting.

Select one phone, tick the confirmation box, set **Action** to **Send test** and press **Continue**. Check the phone itself. Tests bypass delivery mode, presence, exclusions and pauses. They may sound in Silent mode.

## 5. Add the dashboard and check delivery

Refresh HA and open an editable dashboard. To create one, open **Settings → Dashboards → Add dashboard**, choose a blank dashboard, name it and save.

1. Enter edit mode. In a Sections view, add a section if needed. Select **Add card → Ramili · Baby monitors**.
2. Choose **View → Monitor**. Under **Camera**, select one camera or **All cameras**. Save the card.
3. For camera controls and diagnostics, add another card with **View → Settings**. Enable **Temperature and humidity graphs** for [24 hours of history](en/monitoring.md#temperature-and-humidity). Exit edit mode.

![View and camera selection](../assets/en/editor.png)

**Motion, crying and sound detection sync with the parent monitor in both directions.** To silence only your phones, use **Alerts and calls** above the video. This menu appears when you save a phone.

![Choosing recipients on the monitor card](../assets/en/recipients.png)

| Option | Delivery |
|---|---|
| Off | No automatic phone alerts (default) |
| Home only | Phones whose linked person is currently `home` in HA |
| All | All selected phones |
| Only … | Only the named phone |

If you created a dashboard, [select it for notifications](#notification-appearance). [Test a camera event](#test-one-phone) and check that tapping the alert opens the correct camera. Select your usual delivery mode.

### Ramili settings

As an administrator, tap **Ramili settings** next to **Event log** at the bottom of the **Settings** card. Under **Cameras**, select a camera to see its timers and checks. Open **Cameras → Camera assignments** to add, replace or remove a camera. **Cameras → Names and view** sets the camera names and the destination for alerts. **More → Talkback and volume** contains Smart Life pairing and audio controls. Use **Back** for the previous step, **Overview** for the main screen or **×** to close the window.

If no phones are configured, tap **Alerts → Add a phone**. After saving a phone, open **Alerts → Edit multiple events** for shared events, Android channels, iPhone sounds and priorities or speech. To change one phone’s settings, tap its column heading and choose **Language and exceptions**. If a list appears, choose the phone.

Under **Alerts**, tap an event name. Tap **Preview** to check the draft without sending anything. **Save** applies the form. On the overview, use **Alerts → Who gets it?** to check saved recipients and pauses for an event and a camera.

### Event log

As an administrator, open **Event log** at the bottom of the **Settings** card. It shows up to 50 events since HA started, newest first. A single-camera card filters this list to its camera. An entry confirms that HA recorded an event. [Test the phone](#test-one-phone) to check delivery.

![Recent camera events in Home Assistant local time](../assets/en/journal.png)

### Connection and climate alerts

Open **Ramili settings → Cameras** and select a camera. Set up recipients and optional speech under **Alerts → Connection** or **Alerts → Climate**. Speech starts off for both.

- In **Connection and power**, choose whether to monitor ONVIF video and Tuya Local controls. **Check frames once a minute** can [detect an unchanging image](en/monitoring.md#frame-checks) and increase battery use.
- In **Climate**, set limits and a notification delay. Leave each external sensor field blank to use the camera sensor.

### Lullabies and night light

Expand **Talk and lullabies** below the video. Choose a melody, repeat mode and volume. Under **Timer**, choose a duration before tapping **Play**. This duration applies each time the camera starts a lullaby. During playback, changing or cancelling the timer affects only that session.

![Choosing a duration before playback](../assets/en/timer-start.png)

To turn off the night light automatically, select a camera under **Ramili settings → Cameras** and tap **Timers**. [Timer settings](en/monitoring.md#sleep-timers)

### Low battery on VRC400

Under **Ramili settings → Alerts**, set up **Low battery** and **Critical battery** separately. Under **Cameras**, choose the VRC400 and open **Connection and power**. Set the [battery threshold](en/monitoring.md#connection-and-power) to 10–50% or leave it blank for the camera threshold. HA sends an alert when the unplugged camera’s charge drops to or below the threshold. If a reading crosses both levels, only the critical rule applies.

## Talkback

Talkback needs HTTPS, microphone permission and a direct IPv4 WebRTC connection from the phone or browser to the camera. Connect to the home network. For pairing, use one Smart Life account containing the selected cameras and an internet connection.

1. As an HA administrator, open **Talk and lullabies** under the video on a computer. Choose your account region **EU** or **WE**, then **Link to Smart Life**. In Smart Life on your phone, tap **+ → Scan** and approve the QR login. Talkback uses a separate code from Tuya Local.
2. On the **Settings** dashboard card, find **Talkback volume** below the camera’s speaker volume. Administrators can set a minimum of **1–10** (default **7**) or choose **0** to leave volume unchanged. At the next call, HA raises lower levels and tries to restore the original volume afterwards unless you change it during the call.
3. Check the picture and wait for the motor to stop. Tap **Talk** once, allow microphone access and wait for **Speak now**. Tap **Stop** to finish. Transmission lasts up to 25 seconds.

![Minimum speaker level for talkback](../assets/en/volume.png)

Tuya Local controls, sensor updates and alerts may pause during a call. Check the speaker level and sensor readings afterwards.

## RV100 pan and tilt

1. Check that the cable can move freely and power is accessible. Open the camera’s Tuya Local device page in another tab and locate **PTZ stop**. Avoid the individual direction buttons on that page. They can leave the motor running.
2. End talkback and disable privacy and tracking. On the monitor card, press **Stop**, then tap one arrow briefly. Watch the camera stop. **If it keeps moving, press Stop, try PTZ stop on the device page and safely disconnect power if necessary.**
3. Hold an arrow for a longer turn. Release it to stop. Tap **Swipes** to use the joystick or swipe on the video. Tap **Done** to exit. Wait for the motor to stop before starting talkback.

![RV100 joystick and swipe controls](../assets/en/swipes.png)

## Picture-in-picture on Android

Allow picture-in-picture for Home Assistant Companion in Android settings. End talkback and open the camera video. Tap the picture to show the player controls.

- **Tap PiP in a notification** to open the matching camera in Companion. It tries once to enter system PiP via fullscreen and Home. You may see HA and the home screen. Automatic return to your previous app is not guaranteed. If prompted, tap **Open PiP**. If the prompt disappears, tap the video to reveal the [player controls](en/pip.md#from-a-notification).
- **Tap PiP in the player** to request a floating window over other apps. If video stays fullscreen, use the Home gesture.
- **Hold PiP for half a second** and release to open a movable mini-player inside HA. Pinch to resize.

## Update the integration

End talkback, wait for the motor to stop and back up HA. Open **Settings → Marketplace → Installed → Ramili Baby Monitor** and select the update. Check the HA configuration, restart when prompted and refresh the browser or Companion. Check video and delivery mode.

### Profile recovery after Tuya Local updates

With a linked, enabled camera, Ramili checks both camera profiles on HA startup and after a detected Tuya Local update. It restores missing profiles and preserves existing files. Check HA notifications for conflicts. If a camera still shows a setup error after recovery, reload its Tuya Local entry and check its sensor readings.

## Troubleshooting

| Symptom | Check |
|---|---|
| Camera assignment rejected | Match the IPv4 address, model, protocol **3.5** and speaker control in [step 3](#3-connect-the-controls). |
| No phone alerts | Check detection and the dashboard delivery mode. Compare the [event log](#event-log) with the recipient preview under [Checks and tests](#test-one-phone). |
| Duplicate messages | Check **Settings → Automations & scenes**. Enable each event in either an automation or **Ramili settings → Alerts**. |
| Tap opens the wrong view | Check [Notification appearance](#notification-appearance) and each recipient’s dashboard access. Send a fresh camera event test. |
| Missing RV100 controls | Check permissions for the ONVIF camera and Tuya Local entities. Keep the default icons for direction, stop and privacy controls. |
| Microphone unavailable | Check HTTPS, microphone permission and local camera access. Remote access to HA alone cannot establish the direct audio connection. |

[Security](../SECURITY.en.md) · [Gallery](en/gallery.md) · [HA MCP](en/assistant.md)
