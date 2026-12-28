# Set up a Ramili camera in Home Assistant

[English overview](../README.en.md) · [Screenshots](gallery.md) · [Русская версия](install.md)

This guide covers Ramili Talk **0.3.0**. Use Home Assistant Core **2026.12 or later** and Tuya Local by make-all. For video alone, complete step 1. To add controls, phone alerts and talkback, continue through step 5. The installer and dashboard use Russian labels.

> [!IMPORTANT]
> Keep the parent monitor available during setup and restarts. The camera's motion, crying and sound switches also affect alerts on the parent monitor. Changes work in both directions. To mute phone alerts only, use the delivery menu in step 5.

Already using Ramili Talk 0.1.0, 0.1.1 or 0.2.0? [Update to 0.3.0](english.md#update-ramili-talk-to-030).

## 1. Check live video

Sign in to Home Assistant (HA) as an administrator. The ONVIF integration requires **at least one H.264 video profile**. If the camera only offers H.265, check whether you can switch one stream to H.264.

1. Confirm the camera works in your own Smart Life or Tuya Smart account. Keep the existing pairing. Find the camera's local IPv4 address in your router and reserve it in DHCP if possible. HA needs to reach that address. Keep camera ports closed to the internet.
2. Open the camera settings in the app. Enable ONVIF and set a unique password if prompted. Note the ONVIF username and port. The video stream may use a different port.
3. In HA, open **Settings → Devices & services → Add integration → [ONVIF](https://www.home-assistant.io/integrations/onvif/)**. Select the discovered camera or enter its address and ONVIF port. Use the camera's ONVIF credentials.
4. Open the camera entity and check for changing frames. HA Core 2026.12.2 enables the widest H.264 streams by default. To use a lower resolution, check the disabled entities on the ONVIF device page. Click the gear icon and copy the entity ID starting with `camera.`. Repeat for the other camera if needed.

## 2. Install through HACS in Marketplace

Home Assistant Core 2026.12 or later is required. HACS has been part of [Marketplace](https://www.home-assistant.io/integrations/marketplace/) since 2026.11. The HA server needs internet access to download integrations and dependencies. You can complete this setup without a network share.

Use the links in steps 1 and 2 even if Marketplace search returns no results. Adding a custom repository requires a GitHub connection.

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

1. Make a backup under **Settings → System → Backups**. [Open Tuya Local by make-all in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=make-all&repository=tuya-local&category=integration). Confirm the repository and select **Install**. Skip this step if Tuya Local is already installed. LocalTuya and the built-in Tuya integration use different formats.
2. [Open Ramili Talk in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=NickAvem-m&repository=ha-ramili-baby-monitor&category=integration). Confirm the repository and select **Install**.
3. Refresh the page. A fresh Marketplace installation on HA 2026.12.2 normally needs no restart. If prompted, wait for both installations, check your configuration under **Tools → YAML** and restart HA once.
4. After installation, [open Ramili Talk setup](https://my.home-assistant.io/redirect/config_flow_start/?domain=ramili_talk) or select **Settings → Devices & services → Add integration → Ramili Talk**. On **Prepare cameras**, confirm installation of both camera profiles and four blueprints. Existing files are preserved. If **Profiles ready** appears, close that window and follow step 3. The files will stay in place. If **Choose cameras for talkback** opens directly, verify the existing pairs as described in step 3.

![Camera preparation in Home Assistant](../assets/prepare.png)

![Profiles ready](../assets/connect.png)

## 3. Connect the controls

1. In **Settings → Devices & services → Add integration**, select **Tuya Local**. Use one entry per camera. Skip cameras already set up with the right profile. Choose cloud-assisted setup. If prompted, find your user code under **Profile → Settings → Account and Security** in Smart Life. Open HA on a second screen, enter the code, scan the QR code with Smart Life on your phone and confirm. Talkback uses a separate QR code.
2. Select your camera. If asked to select a hub, choose **None**. Both models connect directly over Wi-Fi. Close Smart Life before testing the local connection. Confirm the IP address search if prompted. Check the result or enter **the same IPv4 address as ONVIF** manually. A hostname and a numeric address count as different values. Select protocol **3.5** explicitly. Ramili Talk rejects entries that still show `auto` after setup. Leave **Poll only** off.
3. Choose the matching `ramili_rv100` or `ramili_vrc400` profile. Check temperature and humidity. Look for the **PTZ стоп** button on RV100, or battery level and external power on VRC400.
4. Reopen **Settings → Devices & services → Add integration → Ramili Talk**. If you connected the devices in a second tab, you can continue in **Profiles ready** instead. When there is only one matching pair, HA can fill in the fields. Always check both selections. Match **ONVIF camera** and **Speaker volume in Tuya Local** for each model. Speaker volume ranges from 1 to 10. VRC400 also has a separate battery threshold control. Leave both fields empty for a model you do not use.
5. Save the entry. One entry supports one RV100 and one VRC400. To add the other model later, connect the new camera to ONVIF and Tuya Local, then use **⋮ → Reconfigure** on the existing Ramili Talk entry.

## 4. Select phones and events

Skip this step if you only want the dashboard. Phone alerts work without YAML, helpers, automations or Smart Life talkback pairing.

1. Sign in to this HA server in [Home Assistant Companion](https://companion.home-assistant.io/docs/notifications/notifications-basic/) on each phone and allow notifications. The Mobile App integration must expose an enabled `notify` entity for the phone.
2. As an administrator, open **Settings → Devices & services → Ramili Talk → Configure → Phones and events**. Choose your phone and leave only **Call button** checked for the first test. You can choose more than two phones. The chosen events apply to all connected cameras.
3. Give each phone a unique **Display name** of 1–32 characters. For a first test, choose **No presence check**. To use home-only delivery, link each phone to a person whose presence HA tracks. Save the final form.
4. Refresh the HA page. The delivery mode starts at **Выключено** (off). Turn on delivery in step 5.

Turning off motion, crying or sound detection on the camera suppresses the matching alert even if it is checked in **Phones and events**. To stop only the phone alerts, deselect the event in this form.

### Notification appearance

Under **Ramili Talk → Configure → Notification appearance**, all fields are optional.

- **RV100 name** and **VRC400 name** appear for connected models. Enter a short label such as “Nursery” for the message and spoken alert. Use up to 40 letters, digits, spaces or hyphens. An empty field uses the camera model.
- **Dashboard view path** tells Android where to open the camera. Open your HA dashboard in a browser and copy the path to the view, such as `/dashboard-cameras/monitor`. Omit the server address and anything starting with `?` or `#`. The default is `/lovelace/0`. Check that recipients can open this dashboard and camera with their own accounts.

Tapping an event alert in Android Companion opens the camera dialog with talkback controls over the dashboard. **The microphone stays off until you start talkback.** See [step 5](#5-add-the-dashboard-and-check-delivery) to set up a dashboard and try it.

Calls appear separately in the Android channel `alarm_stream`. Other events use **Baby monitors** (**Видеоняни** if the HA server uses Russian). Icons and colors distinguish event types. A repeated event from the same camera can update an existing notification using its tag. Android settings affect the final appearance and sound. Other platforms and phones that HA cannot uniquely identify as Android get standard text alerts.

### Read alerts aloud on Android

Open **Ramili Talk → Configure → Voice on Android**. Under **Events to announce**, choose which of your enabled alerts the phone should read aloud. For example, announce calls but keep motion alerts as text. Leave the list empty to keep voice off, the default.

Under **Phone volume**, choose **Media** (default) or **Alarm**. Both use the current volume of the chosen stream. **Alarm can be audible even on vibrate.** Check with the recipients first. Speech depends on Android text-to-speech settings, the phone and Do Not Disturb.

Companion receives a separate text-to-speech command on eligible Android phones in the active delivery mode. For spoken calls, Ramili Talk sends the voice command first and the notification three seconds later. If HA rejects the command, it sends the notification right away. For all other events, the text goes first. The call notification channel and the speech volume setting are independent.

### Test one phone

Choose **Configure → Test notification** or **Configure → Test voice**. Select one saved phone, check the confirmation box and press **Send**. The voice test works on Android and uses the selected audio stream even if you have no events set to speak.

Tests ignore the delivery mode and presence, including when alerts are off. They leave settings unchanged and do not ring the parent monitor. Only actual event notifications open the camera. HA confirms it accepted the command. Verify delivery or playback on the phone itself. If a phone is missing from the voice test, check its Android Companion registration and give each device a unique name in Companion.

## 5. Add the dashboard and check delivery

Open an editable dashboard. If the current dashboard is generated automatically, go to **Settings → Dashboards → Add dashboard** and create a blank dashboard. Give it a name and, if prompted, an unused path such as `dashboard-ramili`. Enable the sidebar entry, save and open the new dashboard.

Enter edit mode. In a Sections view, add a section if needed. Select **Add card**, search for **Ramili** in the **Cards** tab and choose **Ramili · Видеоняни**. The separate **Ramili Talk** card is for talkback only. Keep **Вид → Монитор** (monitor) and **Камера → Все подключённые** (all connected cameras). Leave the optional RV100 script empty for now. Save and exit edit mode.

![Visual card editor](../assets/editor.png)

If you prefer YAML, choose **Add card → Manual** instead and paste the following two lines.

```yaml
type: custom:ramili-panel
view: monitor
```

Open **Уведомления и вызов** above the video. This menu appears when at least one phone is configured. The same mode applies to both cameras.

| Menu option | Who receives alerts |
| --- | --- |
| Выключено | Nobody through Ramili Talk |
| Только дома | Phones linked to a person currently marked `home` in HA |
| Все | All selected phones |
| Только … | Only the phone with the displayed name |

If you created a new dashboard, set its [view path](#notification-appearance) before testing. Choose **Только …** for your phone. When ringing the parent monitor is safe, press the camera's physical call button once and check that your phone receives one alert with the correct camera name. On Android, tap it and verify that the right camera opens. Choose your preferred mode after the test.

Saving **Phones and events** or changing camera assignments turns delivery off. After changing the phone list, phone names or linked people, select the events to announce again. Saving notification appearance, voice or talkback volume settings keeps your delivery mode.

To add a settings page, add a second card and choose **Вид → Настройки**. To show one model, select it under **Камера**. Turn off **Показывать живое видео** to allow snapshots in the monitor view.

### Low battery on VRC400

When **Low battery on VRC400** is selected, an unplugged camera triggers an alert as its battery level drops to or below the camera's threshold (10–50%). Missing or invalid settings default to 20%. The **Battery critical** alert applies at 10%. For example, drops from 21% to 20% and later from 11% to 10% trigger separate alerts. A single drop from 21% to 9% triggers just one alert. The same applies if both thresholds are 10%. Restarting HA or unplugging an already low camera does not trigger an alert by itself.

### Switch from existing automations

1. Keep built-in delivery at **Выключено** (off) while you configure phones, events, owners, appearance and voice. [Test one phone](#test-one-phone).
2. In **Settings → Automations & scenes**, disable only the messages and speech actions you are moving to Ramili Talk. Include automations created from blueprints. Keep unrelated actions intact. For events you still handle yourself, deselect those events in **Phones and events**.
3. Choose **Только …** for one phone and [check a call](#5-add-the-dashboard-and-check-delivery). Then choose your usual mode. For **Только дома**, make sure each phone has an owner and HA shows the correct presence. HA skips phones with no linked owner or an unknown presence status.

To switch back, turn off built-in delivery before restoring the old actions.

## Talkback

In **Settings → Devices & services → Ramili Talk → Configure → Talkback volume**, select a minimum of **1–10** per camera. **0** leaves the speaker level unchanged. The default is **7**. With permission to adjust the speaker, talkback raises a lower level temporarily and tries to restore it after the call. A level already at or above the minimum stays unchanged.

1. Sign in to HA as an administrator on a computer. Expand **Рация и колыбельные** under the video. Choose the Smart Life account region **EU** or **WE** and click **Связать со Smart Life**. Only those regions are supported. Open **+ → Scan** in Smart Life on your phone and approve the QR login. All selected cameras must be in the same account. This step requires internet access.
2. Open HA over **HTTPS** on a phone connected to the home network. Talkback uses a direct IPv4 WebRTC connection to the camera. Remote access to HA alone does not provide this connection.
3. Wait until the motor stops. Check the image and minimum speaker level before speaking. During a call, Tuya Local controls, sensor updates and alerts may pause.
4. Tap **Говорить** (speak) once, allow microphone access and wait for **Говорите**. Tap **Стоп** to end the call. Transmission lasts up to 25 seconds. Check speaker volume and sensor updates afterwards.

## RV100 pan and tilt

Ramili Talk registers the JavaScript module automatically. Use the script blueprint installed during camera preparation.

1. Under **Settings → Automations & scenes → Scripts**, create a script from **Ramili RV100 · джойстик и свайпы**. Choose the same RV100 for all six fields. Map **PTZ вверх** to up, **PTZ влево** to left, **PTZ вниз** to down, **PTZ вправо** to right, **PTZ стоп** to stop and **Приватный режим** to privacy. Keep the default icons. Save the script with a recognizable name.
2. Edit the monitor card. Under **Сценарий поворота RV100**, choose your saved script. This field is hidden in the settings view and for VRC400 alone. Save and exit the editor. If using YAML, add `ptz_script: script.nursery_pad` with your own script ID.
3. Check that the camera can move freely and that power is accessible. End any call. With privacy and tracking off, press **Стоп** first, then tap one arrow briefly. Watch the camera stop. If it keeps moving, press **Стоп**, try **PTZ стоп** on the Tuya Local device page and safely disconnect power if necessary.

## Picture-in-picture on Android

Allow picture-in-picture for Home Assistant Companion in Android settings. Ramili Talk loads the module for the selected cameras. End talkback and reload Companion. Open the camera's standard **More info** dialog. Tap PiP for system picture-in-picture. If the video stays fullscreen, use the Home gesture. Hold PiP for half a second and release for a movable mini-player inside HA. Behavior depends on Android, WebView and the HA player.

## Update Ramili Talk to 0.3.0

Follow these steps for 0.1.0, 0.1.1 and 0.2.0. End talkback, wait for the camera to stop moving and back up HA. **Keep the existing Ramili Talk entry.** Removing it clears the talkback pairing. Keep the parent monitor available during the restart.

- **Marketplace.** Open **Settings → Marketplace → Installed → Ramili Talk** and update to **0.3.0**. If the update is not yet visible, check again later. You can keep the existing repository entry.
- **File installation.** Download `ramili-install-0.3.0.zip` from **Assets** in [the release](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.3.0). Save local edits separately. Replace the `custom_components/ramili_talk/` folder in HA with the complete matching folder from the ZIP. Keep the rest of `custom_components/` intact. Leave Tuya Local profiles and blueprints in place. The HTML wizard stops if it finds files with different contents.

Check the HA configuration under **Tools → YAML**. If the check passes, restart HA and refresh your browser or reopen Companion. Verify the video and delivery mode. Your camera pairings and saved phones should remain in place. Check [Notification appearance](#notification-appearance) if your dashboard uses a path other than `/lovelace/0`. If you already use automations, [review their actions](#switch-from-existing-automations) before turning on built-in delivery.

## Profile recovery after Tuya Local updates

Ramili Talk installs working profiles in `custom_components/tuya_local/devices/` and stores recovery copies in `custom_components/ramili_talk/profiles/`.

Save any personal profile edits separately before updating Tuya Local. Its installer can replace the whole devices folder. Ramili Talk checks profiles when HA starts and after a detected Tuya Local update. With at least one linked, enabled camera, Marketplace installations check both prepared profiles so you can add a second model later. File installations check linked, enabled cameras only. It verifies the recovery copy against its SHA-256 checksum and restores only missing profiles. Existing files are left untouched. If a problem needs attention, look for a persistent notification in HA. No phone alert is sent for this check.

If Ramili Talk is disabled or not installed, restore the missing `ramili_rv100.yaml` or `ramili_vrc400.yaml` manually from the matching ZIP. If a working file differs, save a copy and compare it first. If the recovery copy itself is damaged, replace it from the same release. If a camera still shows a setup error after the repair, reload only that camera's Tuya Local entry. Check temperature and humidity.

## Alternative installation from files

Use this route if you cannot use Marketplace. Back up HA first. If Tuya Local is already installed, keep its existing folder and profiles. Otherwise, download **Source code (zip)** from the [latest stable Tuya Local release](https://github.com/make-all/tuya-local/releases/latest). Extract it and copy only the `tuya_local` directory from `custom_components` into the HA configuration folder’s `custom_components` directory. Create that directory alongside `configuration.yaml` if needed. Check for `custom_components/tuya_local/manifest.json`.

Open [Ramili 0.3.0](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.3.0) and select the installer under **Assets**. For Ramili, **Source code** and **Code → Download ZIP** contain the source tree.

- **Wizard.** Open **setup.html** in desktop Chrome or Edge. Select **RV100**, **VRC400** or **Обе** (both). Keep **Панель и рация Ramili Talk** checked for the full kit. Select **Выбрать папку config** and choose the writable HA folder containing `configuration.yaml` and `custom_components/tuya_local/manifest.json`. On HA OS you can connect the folder via Samba share on your local network. Review the list, select **Копировать новые файлы** and allow writing. Wait for **Готово**. If adding another model later, first run this same wizard with **Обе** selected.
- **Manual ZIP.** Extract **ramili-install-0.3.0.zip** on your computer. Merge `custom_components`, `blueprints` and `www` into their HA counterparts. Check differences and save local edits before replacing a file.

Check your HA configuration and restart when safe. Continue with [step 3](english.md#3-connect-the-controls). If you are using only the video and profiles without Ramili Talk, use the [manual PiP instructions](pip.md#ручная-установка-файла) and [standalone RV100 controls](ptz.md#варианты-без-автоматической-панели).

## Troubleshooting and other options

- **Missing alerts.** Check **Tools → States**. The `event` state records the last event time. The `event_type` attribute identifies `ring`, `motion`, `cry` or `sound`. A `missed` report does not trigger a second call alert. Check detection switches and keep camera and HA clocks in sync. For [battery alerts](#low-battery-on-vrc400), check external power and the last two readings.
- **The camera did not open.** Use a fresh event notification on Android. Check the [dashboard path](#notification-appearance), the user's access and the phone's Companion registration.
- **Duplicate alerts.** [Check existing automations](#switch-from-existing-automations). For custom channels or custom spoken text, use the [optional blueprints](notifications.md) and exclude the same events from built-in alerts. Turning off built-in delivery leaves separate automations active.
- **Basic cards without Ramili Talk.** Open the downloaded [card builder](../tools/card-builder.html) or paste the [RV100](../dashboard/rv100.yaml) or [VRC400](../dashboard/vrc400.yaml) example in a manual card. Replace every sample entity ID.
- **Optional [HA MCP assistance](assistant.md).** A connected assistant can help identify entities. Keep passwords, local keys, QR codes and backups private.
- **Removal.** End the call, wait for the motor to stop and switch off delivery. Remove the cards, optional resources and unused Ramili scripts and automations. Remove the Ramili Talk entry before deleting its files. Remove each Tuya Local camera entry before deleting an unused profile. Keep ONVIF if you still need video.
