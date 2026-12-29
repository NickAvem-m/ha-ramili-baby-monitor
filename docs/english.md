# Set up a Ramili camera in Home Assistant

[English overview](../README.en.md) · [Screenshots](gallery.md) · [Русская версия](install.md)

This guide covers Ramili Baby Monitor **0.5.0**. Use Home Assistant Core **2026.12 or later** and Tuya Local by make-all. For video alone, complete step 1. For controls and phone alerts, continue through step 5. To speak through a camera, [link Smart Life for talkback](#talkback) after step 5. The offline installer and dashboard use Russian labels.

> [!IMPORTANT]
> Keep the parent monitor available during setup and restarts. The camera's motion, crying and sound switches also affect alerts on the parent monitor. Changes work in both directions. To mute phone alerts only, use the delivery menu in step 5.

Already using **Ramili Talk**? That is the former name of Ramili Baby Monitor. [Update your existing installation](#update-the-integration) to keep your camera pairings and saved phones.

## 1. Check live video

Sign in to Home Assistant (HA) as an administrator. The ONVIF integration requires **at least one H.264 video profile**. If the camera only offers H.265, check whether you can switch one stream to H.264.

1. Confirm the camera works in your own Smart Life or Tuya Smart account. Keep the existing pairing. Find the camera's local IPv4 address in your router and reserve it in DHCP if possible. HA needs to reach that address. Keep camera ports closed to the internet.
2. Open the camera settings in the app. Enable ONVIF and set a unique password if prompted. Note the ONVIF username and port. The video stream may use a different port.
3. In HA, open **Settings → Devices & services → Add integration → [ONVIF](https://www.home-assistant.io/integrations/onvif/)**. Select the discovered camera or enter its address and ONVIF port. Use the camera's ONVIF credentials.
4. Open the camera entity and check for changing frames. HA Core 2026.12.2 enables the widest H.264 streams by default. To use a lower resolution, check the disabled entities on the ONVIF device page. Click the gear icon and copy the entity ID starting with `camera.`. Repeat for the other camera if needed.

## 2. Install through HACS in Marketplace

Home Assistant Core 2026.12 or later is required. HACS has been part of [Marketplace](https://www.home-assistant.io/integrations/marketplace/) since 2026.11. The HA server needs internet access to download integrations and dependencies. You can complete this setup without a network share.

The buttons below work even if Marketplace search returns no results. Adding a custom repository requires a GitHub connection.

- If My Home Assistant asks which server to open, enter your HA address.
- If prompted to connect GitHub, follow the link from HA, confirm the displayed code on GitHub, return to HA and **open the same Marketplace link again**.
- If Marketplace shows a warning, read it. If you agree, select **I understand the risks and agree** and **Continue**.

<details>
<summary>If the Marketplace links do not open</summary>

Go to **Settings → Marketplace → Add from link**. Enter the first GitHub address, choose **Integration** if prompted and select **Add**. Open the integration and select **Install**. Repeat for the second address.

```text
https://github.com/make-all/tuya-local
```

```text
https://github.com/NickAvem-m/ha-ramili-baby-monitor
```

If you cannot connect GitHub to Marketplace, [install the files manually](english.md#alternative-installation-from-files).

</details>

Make a backup under **Settings → System → Backups**.

1. Install **Tuya Local by make-all**. Skip this step if it is already installed. LocalTuya and the built-in Tuya integration use different formats.

   [![Open Tuya Local by make-all in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=make-all&repository=tuya-local&category=integration)

   In Marketplace, confirm the repository and select **Install**.

2. Install **Ramili Baby Monitor**.

   [![Open Ramili Baby Monitor in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=NickAvem-m&repository=ha-ramili-baby-monitor&category=integration)

   Confirm the repository and select **Install**.

3. Refresh the page. A fresh Marketplace installation on HA 2026.12.2 normally needs no restart. If prompted, wait for both installations, check your configuration under **Tools → YAML** and restart HA once.

4. Once both integrations are installed, start the **Ramili Baby Monitor** setup wizard.

   [![Start Ramili Baby Monitor setup](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ramili_talk)

   If the button does not open the wizard, go to **Settings → Devices & services → Add integration → Ramili Baby Monitor**.

On **Prepare cameras**, confirm installation of both camera profiles and four blueprints. Existing files are preserved. If **Profiles ready** appears, close that window and [connect the controls](#3-connect-the-controls). The files will stay in place. If **New camera** opens directly, verify the existing pairs as described in step 3.

![Camera preparation in Home Assistant](../assets/prepare.png)

![Profiles ready](../assets/connect.png)

## 3. Connect the controls

1. In **Settings → Devices & services → Add integration**, select **Tuya Local**. Use one entry per camera. Skip cameras already set up with the right profile. Choose cloud-assisted setup. If prompted, find your user code under **Profile → Settings → Account and Security** in Smart Life. Open HA on a second screen. Enter the code in the Tuya Local setup form, scan the QR code in Smart Life on your phone and confirm. If you have the device ID and local key, enter them only in Tuya Local’s manual setup form. The dashboard requests a separate Smart Life QR code for talkback.
2. Select your camera. If asked to select a hub, choose **None**. Both models connect directly over Wi-Fi. Close Smart Life before testing the local connection. Confirm the IP address search if prompted. Check the result or enter **the same IPv4 address as ONVIF** manually. A hostname and a numeric address count as different values. Select protocol **3.5** explicitly. Ramili Baby Monitor rejects entries that still show `auto` after setup. Leave **Poll only** off.
3. Once Tuya Local connects, open the **Device type** field on **Choose the type of device**. Check the suggested profile against the camera label. Select `Ramili RV100 (ramili_rv100)` or `Ramili VRC400 (ramili_vrc400)` as shown in the [two setup screenshots](profiles.md#выберите-тип-устройства). On **Device details**, name the camera and save. Existing installations can keep their profiles when updating Ramili Baby Monitor. Check temperature and humidity. Look for the **PTZ стоп** button on RV100, or battery level and external power on VRC400.
4. Reopen **Settings → Devices & services → Add integration → Ramili Baby Monitor**. If you connected the devices in a second tab, continue from **Profiles ready**. On **New camera**, select the model, **ONVIF camera** and **Tuya Local speaker volume** for the same physical camera. Check the suggested values. On VRC400, choose the volume control with a range of 1–10. A separate control sets the battery threshold. Apply the selection.
5. On **Cameras**, choose **Add another camera** to repeat the process or **Save list** to finish. Save the list even if you have only one camera.

![Adding a camera](../assets/add-camera.png)

You can add any number of RV100 and VRC400 cameras to one entry. To add another one later, connect it to ONVIF and Tuya Local first. On the existing Ramili Baby Monitor entry, open **⋮ → Reconfigure → Add another camera**. Use **Edit assignment** to correct a pair or **Remove from list** to unlink it. At least one pair must remain. Closing the wizard before **Save list** discards your changes.

Choose the assigned camera in the card editor. In YAML, use `RV100`, `RV100_2`, `RV100_3` and so on. VRC400 cameras follow their own numbering. Removing the first pair leaves the second in place. Old notifications can open a replacement camera if you reuse a position. Dismiss old alerts, verify the video, check the Smart Life pairing and select recipients again after changing the cameras. [Card examples](extra-cameras.md#отдельная-карточка)

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Connections**. Check whether HA sees the ONVIF camera and Tuya Local volume control, and whether it has a saved Smart Life pairing for talkback. An unpaired status is expected before you set up talkback.

| Settings menu | Connections before linking talkback |
|---|---|
| ![Integration settings](../assets/options.png) | ![ONVIF, Tuya Local and Smart Life for two cameras](../assets/connections.png) |

This read-only screen shows the last known states in HA. It does not start video or contact Smart Life.

**Moving between settings.** On a form, choose **Save** under **Action**, then select **Continue** to apply that page. You can keep working in the same window. Under **Monitoring and timers**, saving takes you back to the same camera. To leave a form without saving or sending a test, select **← All settings** or **← Back** where available, then **Continue**. Closing the window keeps previously saved pages.

In **Configure**, open **Monitoring and timers**, select a camera, then choose **Connection, power and alerts** for [snapshots and notification buttons](alerts-settings.md#snapshots-and-actions) or [frame checks](monitoring.md#frame-checks). All three switches start off. Open [Event log](alerts-settings.md#event-log) in the main settings menu to see what the integration recorded.

- If ONVIF or Tuya Local shows **check**, follow its link and check the camera or volume entity. To change the pairing, open **⋮ → Reconfigure → Edit assignment** on the Ramili Baby Monitor entry.
- If Smart Life shows **check camera pair**, verify the ONVIF and Tuya Local assignments first. **Not linked** means you can [link talkback](#talkback) from the dashboard. **Linked** confirms a saved pairing for that camera. You can use phone alerts in either case without scanning the talkback QR code.

## 4. Select phones and events

Skip this step if you only want the dashboard. Phone alerts work without YAML, helpers, automations or Smart Life talkback pairing.

1. Sign in to this HA server in [Home Assistant Companion](https://companion.home-assistant.io/docs/notifications/notifications-basic/) on each phone and allow notifications. Give each device a unique name in Companion. Check **Settings → Devices & services → Mobile App** for an enabled `notify` entity for each phone.
2. As an administrator, open **Settings → Devices & services → Ramili Baby Monitor → Configure → Phones and events**. Choose your phone and leave only **Call button** checked for the first test. You can choose more than two phones. The chosen events apply to all connected cameras.
3. Give each phone a unique **Display name** of 1–32 characters. The word `дома` is reserved for the home-only mode. For a first test, choose **No presence check**. To use home-only delivery, link each phone to a person whose presence HA tracks in **Settings → People**. Save the final form.
4. Refresh the HA page. The delivery mode starts at **Выключено** (off). Turn on delivery in step 5.

Turning off motion, crying or sound detection on the camera suppresses the matching alert even if it is checked in **Phones and events**. To stop phone alerts for one event, deselect it here. Keep at least one event selected while saving phones. To pause all built-in phone alerts, choose **Выключено** on the dashboard.

### Notification appearance

Open **Ramili Baby Monitor → Configure → Notification appearance**.

- Each connected camera has a name field. For camera number 3 or higher, look under **Camera names**. Enter a short label such as “Nursery” for the message and spoken alert. Use up to 40 characters, including at least one letter or digit. Spaces and hyphens are allowed. An empty field uses the camera model.
- In **Dashboard and view**, select where Android and iOS open the camera. The dashboard name appears first, followed by its view. Save your selection. All connected cameras and phones use the same view.

The default is `/lovelace/0`. Updates keep your saved path. The list refreshes each time you open the form.

![Choosing a dashboard and view (Russian interface)](../assets/dashboard-picker.png)

If your view is missing, choose **Enter a path manually…** and continue. Copy only the path from your browser, for example `/dashboard-cameras/monitor`. Omit the server address and anything starting with `?` or `#`.

Check that each recipient can open the selected dashboard and camera with their own account.

Tapping an event alert in Companion for Android or iOS opens the camera dialog with talkback controls over the dashboard. **The microphone stays off until you start talkback.** See [step 5](#5-add-the-dashboard-and-check-delivery) to set up a dashboard and try it.

By default each call gets a separate notification in the Android channel `alarm_stream`. Other events use **Baby monitors** if the HA server language is English, or **Видеоняни** otherwise. Repeated alerts for the same event type and camera in this channel can update one notification. Android settings affect the final appearance and sound. Use **Android channels** to customize each event. Use **iPhone sounds and priorities** for iOS. Critical alerts need confirmation in the integration and permission on the phone. Other platforms and phones that HA cannot uniquely identify get standard text alerts.

Check **Who would receive an alert now?** to preview eligible phones without sending messages. Use **Individual phone settings** for exceptions and temporary pauses, and **Quiet hours and repeats** to schedule quiet hours and set cooldowns for motion and sound. [Mobile alert settings](alerts-settings.md#mobile-alerts)

### Read alerts aloud on Android

Open **Ramili Baby Monitor → Configure → Voice on Android**. Under **Events to announce**, choose which of your enabled alerts the phone should read aloud. For example, announce calls but keep motion alerts as text. Leave the list empty to keep voice off, the default.

Under **Phone volume**, choose **Media** (default) or **Alarm**. Both use the current volume of the chosen stream. **Alarm can be audible even on vibrate.** Check with the recipients first. Speech depends on Android text-to-speech settings, the phone and Do Not Disturb.

Companion receives a separate text-to-speech command on eligible Android phones in the active delivery mode. For spoken calls, Ramili Baby Monitor sends the voice command first and the notification three seconds later. If HA rejects the command, it sends the notification right away. For all other events, the text goes first. The call notification channel and the speech volume setting are independent.

### Test one phone

Choose **Configure → Test notification** or **Configure → Test voice**. Select one saved phone. For a notification, choose plain text or an event for a specific camera. Check the confirmation box and press **Send**. The voice test works on Android and uses the selected audio stream even if you have no events set to speak.

Tests bypass delivery mode, presence, pauses and exclusions. They may sound in Silent mode. They leave settings unchanged and do not ring the parent monitor. Tap a camera event test to check its link. Plain text tests have no link. HA confirms it accepted the command. Verify delivery or playback on the phone itself. If a phone is missing from the voice test, check its Android Companion registration and give each device a unique name in Companion.

## 5. Add the dashboard and check delivery

Open an editable dashboard. If the current dashboard is generated automatically, go to **Settings → Dashboards → Add dashboard** and create a blank dashboard. Give it a name and, if prompted, an unused path such as `dashboard-ramili`. Enable the sidebar entry, save and open the new dashboard.

Enter edit mode. In a Sections view, add a section if needed. Select **Add card**, search for **Ramili** in the **Cards** tab and choose **Ramili · Видеоняни**. The separate **Ramili · Рация** card has talkback and music controls without video. Keep **Вид → Монитор** (monitor). Under **Камера**, select one camera or **Все подключённые** (all connected cameras). Save and exit edit mode.

![View and camera selection in the Ramili card editor](../assets/editor.png)

The monitor adds a directional pad and a **Свайпы** (swipes) button under each RV100 video. No script is needed. [Check that the motor stops](#rv100-pan-and-tilt) before using the joystick. The VRC400 has no motor.

If you prefer YAML, choose **Add card → Manual** instead and paste the following two lines.

```yaml
type: custom:ramili-panel
view: monitor
```

Open **Уведомления и вызов** above the video. This menu appears when at least one phone is configured. The same mode applies to all configured cameras.

| Menu option | Who receives alerts |
| --- | --- |
| Выключено | Nobody through Ramili Baby Monitor |
| Только дома | Phones linked to a person currently marked `home` in HA |
| Все | All selected phones |
| Только … | Only the phone with the displayed name |

If you created a new dashboard, [select its view](#notification-appearance) before testing. Choose **Только …** for your phone. When ringing the parent monitor is safe, press the camera's physical call button once and check that your phone receives one alert with the correct camera name. On Android or iPhone, tap it and verify that the right camera opens. Choose your preferred mode after the test.

Saving the same recipients, reordering phones or editing events keeps the delivery mode. Removing an event also disables speech for it. To announce a newly selected event, enable it under **Voice on Android**.

Adding, removing or replacing a phone, changing a phone label or linking a different person turns delivery and voice off. Check the recipients, choose a delivery mode and reselect any events to announce. Changing camera assignments also turns delivery off. Saving notification appearance, voice or talkback volume settings keeps your delivery mode.

To add a settings page, add a second card and choose **Вид → Настройки**. To show one camera, select it under **Камера**. Turn off **Показывать живое видео** to allow snapshots in the monitor view.

On the settings card, turn on **Temperature and humidity graphs** for [24 hours of sensor history](monitoring.md#temperature-and-humidity). In YAML, add `climate_graphs: true` alongside `view: settings`. Leave this option off for a more compact layout.

Expand **Рация и колыбельные** below the video. The **Timer** appears just below **Включить** (Play) and under the lullaby switch on the settings card. [Choose a duration](monitoring.md#sleep-timers) before playback to set it for every session on this camera. Changing the timer during playback affects only the current countdown.

![Setting the timer before playback](../assets/timer-start.png)

The full `custom:ramili-talk` card also includes the timer. To show a timer on its own, add a manual card and replace the example values with the assigned camera number, its ONVIF entity and its Tuya Local lullaby switch.

```yaml
type: custom:ramili-lullaby-timer
model: RV100
camera: camera.nursery
entity: switch.nursery_lullaby
```

### Low battery on VRC400

When **Low battery on VRC400** is selected, an unplugged camera triggers an alert as its battery level drops to or below the camera's threshold (10–50%). You can override the threshold in HA under [Monitoring and timers](monitoring.md#monitoring-and-timers). Missing or invalid settings default to 20%. The **Battery critical** alert applies at 10%. For example, drops from 21% to 20% and later from 11% to 10% trigger separate alerts. A single drop from 21% to 9% triggers just one alert. The same applies if both thresholds are 10%. Restarting HA or unplugging an already low camera does not trigger an alert by itself.

### Switch from existing automations

1. Keep built-in delivery at **Выключено** (off) while you configure phones, events, owners, appearance and voice. [Test one phone](#test-one-phone).
2. In **Settings → Automations & scenes**, disable only the messages and speech actions you are moving to Ramili Baby Monitor. Include automations created from blueprints. Keep unrelated actions intact. For events you still handle yourself, deselect those events in **Phones and events**.
3. Choose **Только …** for one phone and [check a call](#5-add-the-dashboard-and-check-delivery). Then choose your usual mode. For **Только дома**, make sure each phone has an owner and HA shows the correct presence. HA skips phones with no linked owner or an unknown presence status.

To switch back, turn off built-in delivery before restoring the old actions.

## Talkback

In **Settings → Devices & services → Ramili Baby Monitor → Configure → Talkback volume**, select a minimum of **1–10** per camera. If you have camera number 3 or higher, look under **Per-camera volume**. **0** leaves the speaker level unchanged. The default is **7**. With permission to adjust the speaker, talkback raises a lower level temporarily and tries to restore it after the call. A level already at or above the minimum stays unchanged.

1. Sign in to HA as an administrator on a computer. Expand **Рация и колыбельные** or **Рация** under the video. If **Говорить** is already available, continue to step 2. Otherwise, choose your Smart Life account region **EU** or **WE** and click **Связать со Smart Life**. Only those regions are supported. Open **+ → Scan** in Smart Life on your phone and approve the QR login. This step requires internet access and one account containing all selected cameras.
2. Open HA over **HTTPS** on a phone connected to the home network. Talkback uses a direct IPv4 WebRTC connection to the camera. Remote access to HA alone does not provide this connection.
3. Wait until the motor stops. Check the image and minimum speaker level before speaking. During a call, Tuya Local controls, sensor updates and alerts may pause.
4. Tap **Говорить** (speak) once, allow microphone access and wait for **Говорите**. Tap **Стоп** to end the call. Transmission lasts up to 25 seconds. Check speaker volume and sensor updates afterwards.

## RV100 pan and tilt

Starting with 0.6.0, pan and tilt are built into the [monitor card](#5-add-the-dashboard-and-check-delivery). The integration finds the controls on the Tuya Local device you paired with the ONVIF video. Check each RV100 separately.

1. Check that the video matches the camera, the cable can move freely and power is accessible. Keep the Tuya Local device page with **PTZ стоп** (motor stop) open in another tab. Avoid pressing direction buttons on that page. They can leave the motor running.
2. End any call. With privacy and tracking off, press **Стоп** on the monitor card first, then tap one arrow briefly. Watch the camera stop. If it keeps moving, press **Стоп**, try **PTZ стоп** on the Tuya Local device page and safely disconnect power if necessary. A lost connection or HA restart can prevent the motor from stopping. If both stop attempts fail, HA shows a warning. Check the motor immediately. Releasing an arrow ends only your own hold. Anyone with control access can press **Стоп** to stop a turn.
3. Hold an arrow for a longer turn and release to stop. Tap **Свайпы**, then drag the joystick or swipe along either axis on the video. Tap **Готово** (done) to exit. Swipe mode closes after 20 seconds of inactivity. Wait for the motor to stop before starting talkback.

**Missing controls.** Check the selected camera, privacy state and HA permissions to view and control the camera and its Tuya Local entities. Keep the default icons on **PTZ вверх** (up), **PTZ влево** (left), **PTZ вниз** (down), **PTZ вправо** (right), **PTZ стоп** (stop) and **Приватный режим** (privacy). Refresh HA after changes.

**Existing cards.** An explicitly selected script still handles that camera. The card shows one set of controls and never repeats a failed command through the built-in controls. To switch, wait for the motor to stop, clear **Сценарий поворота RV100** or **Сценарий поворота RV100 №2** in the monitor editor and save. In YAML, remove `ptz_script` or `ptz_script_2` for that camera. New cards have no script field. RV100 number 3 and above always use built-in controls. [Example with two RV100 cameras](extra-cameras.md#поворот-двух-rv100)

**Standalone cards.** Without Ramili Baby Monitor, use the [short step blueprint](../blueprints/script/ramili/ptz_step.yaml) for basic buttons or the [joystick blueprint](../blueprints/script/ramili/ptz_pad.yaml) for [a separate card with swipes](ptz.md#своя-карточка-с-джойстиком). Under **Settings → Automations & scenes → Scripts**, create a script from the chosen blueprint and select the six entities listed above from one RV100.

If the selected RV100 profile exposes saved ONVIF positions and privacy is off, the monitor shows position buttons. Check the camera and position token before confirming a move. The panel sends `onvif.ptz` with `GotoPreset` only after confirmation. If you turn privacy off after opening the panel, reload the page to see the buttons.

## Picture-in-picture on Android

Allow picture-in-picture for Home Assistant Companion in Android settings. Ramili Baby Monitor loads the module for the selected cameras. End talkback and reload Companion. Open the camera's standard **More info** dialog. Tap PiP for system picture-in-picture. If the video stays fullscreen, use the Home gesture. Hold PiP for half a second and release for a movable mini-player inside HA. Behavior depends on Android, WebView and the HA player.

## Update the integration

Version **0.4.0** renames the default **Ramili Talk** entry to **Ramili Baby Monitor** (**Видеоняни Ramili** on a Russian HA server). Custom entry names are preserved. The folder and integration ID remain `ramili_talk` so existing dashboards and settings keep working. Leave the folder name and the existing integration entry in place. Removing the entry clears the talkback pairing.

End talkback, wait for the camera to stop moving and back up HA. Keep the parent monitor available during the restart.

- **Marketplace.** Open **Settings → Marketplace → Installed**, search for **Ramili** and update the existing integration. You may still see the old name before the update. If the update is not yet visible, check again later. You can keep the existing repository entry.
- **File installation.** Download `ramili-install-<version>.zip` from **Assets** in [the latest release](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/latest). Save local edits separately. Replace the `custom_components/ramili_talk/` folder in HA with the complete matching folder from the ZIP. Keep the rest of `custom_components/` intact. Leave Tuya Local profiles and blueprints in place. The HTML wizard stops if it finds files with different contents.

Check the HA configuration under **Tools → YAML**. If the check passes, restart HA and refresh your browser or reopen Companion. Verify the video and delivery mode. Your camera pairings and saved phones should remain in place. Updates keep your saved view path. If the address has changed, select the view again under [Notification appearance](#notification-appearance). If you already use automations, [review their actions](#switch-from-existing-automations) before turning on built-in delivery.

RV100 monitor cards without a script now show [built-in pan and tilt controls](#rv100-pan-and-tilt). Existing script selections stay in place.

## Profile recovery after Tuya Local updates

Ramili Baby Monitor installs working profiles in `custom_components/tuya_local/devices/` and stores recovery copies in `custom_components/ramili_talk/profiles/`.

Save any personal profile edits separately before updating Tuya Local. Its installer can replace the whole devices folder. Ramili Baby Monitor checks profiles when HA starts and after a detected Tuya Local update. With at least one linked, enabled camera, Marketplace installations check both prepared profiles so you can add a second model later. File installations check linked, enabled cameras only. It verifies the recovery copy against its SHA-256 checksum and restores only missing profiles. Existing files are left untouched. If a problem needs attention, look for a persistent notification in HA. No phone alert is sent for this check.

If Ramili Baby Monitor is disabled or not installed, restore the missing `ramili_rv100.yaml` or `ramili_vrc400.yaml` manually from the matching ZIP. If a working file differs, save a copy and compare it first. If the recovery copy itself is damaged, replace it from the same release. If a camera still shows a setup error after the repair, reload only that camera's Tuya Local entry. Check temperature and humidity.

## Alternative installation from files

Use this route if you cannot use Marketplace. Back up HA first. If Tuya Local is already installed, keep its existing folder and profiles. Otherwise, download **Source code (zip)** from the [latest stable Tuya Local release](https://github.com/make-all/tuya-local/releases/latest). Extract it and copy only the `tuya_local` directory from `custom_components` into the HA configuration folder’s `custom_components` directory. Create that directory alongside `configuration.yaml` if needed. Check for `custom_components/tuya_local/manifest.json`.

Open [the latest Ramili Baby Monitor release](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/latest) and select the installer under **Assets**. For Ramili, **Source code** and **Code → Download ZIP** contain the source tree.

- **Wizard.** Open **setup.html** in desktop Chrome or Edge. Select **RV100**, **VRC400** or **Обе** (both). Keep **Интеграция «Видеоняни Ramili»** checked for the full kit. Select **Выбрать папку config** and choose the writable HA folder containing `configuration.yaml` and `custom_components/tuya_local/manifest.json`. On HA OS you can connect the folder via Samba share on your local network. Review the list, select **Копировать новые файлы** and allow writing. Wait for **Готово**. If adding another model later, first run this same wizard with **Обе** selected.
- **Manual ZIP.** Extract `ramili-install-<version>.zip` on your computer. Merge `custom_components`, `blueprints` and `www` into their HA counterparts. Check differences and save local edits before replacing a file.

Check your HA configuration and restart when safe. Continue with [step 3](english.md#3-connect-the-controls). If you are using only the video and profiles without Ramili Baby Monitor, use the [manual PiP instructions](pip.md#ручная-установка-файла) and [standalone RV100 controls](ptz.md#варианты-без-автоматической-панели).

## Troubleshooting and other options

- **Missing alerts.** Check **Tools → States**. The `event` state records the last event time. The `event_type` attribute identifies `ring`, `motion`, `cry` or `sound`. A `missed` report does not trigger a second call alert. Check detection switches and keep camera and HA clocks in sync. For [battery alerts](#low-battery-on-vrc400), check external power and the last two readings.
- **The camera did not open.** Use a fresh camera event notification or a camera event test on Android or iPhone. Check the [selected dashboard and view](#notification-appearance), the user's access and the phone's Companion registration.
- **Duplicate alerts.** [Check existing automations](#switch-from-existing-automations). For custom spoken text, use the [optional blueprints](notifications.md) and exclude the same events from built-in alerts. Turning off built-in delivery leaves separate automations active.
- **Basic cards without Ramili Baby Monitor.** Open the downloaded [card builder](../tools/card-builder.html) or paste the [RV100](../dashboard/rv100.yaml) or [VRC400](../dashboard/vrc400.yaml) example in a manual card. Replace every sample entity ID.
- **Optional [HA MCP assistance](assistant.md).** A connected assistant can help identify entities. Keep passwords, local keys, QR codes and backups private.
- **Removal.** End the call, wait for the motor to stop and switch off delivery. Remove the cards, optional resources and unused Ramili scripts and automations. Remove the Ramili Baby Monitor entry before deleting its files. Remove each Tuya Local camera entry before deleting an unused profile. Keep ONVIF if you still need video.
