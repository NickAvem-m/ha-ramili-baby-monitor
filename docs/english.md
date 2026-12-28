# Set up a Ramili camera in Home Assistant

[English overview](../README.en.md) · [Screenshots](gallery.md) · [Русская версия](install.md)

This guide covers Ramili **0.1.1**. Installation was tested on Home Assistant Core **2026.12.2** with two versions of Tuya Local, **2026.11.2** and **2026.12.0**. For video alone, complete step 1. To add controls, phone alerts and talkback, continue through step 5. The installer and dashboard use Russian labels.

> [!IMPORTANT]
> Keep the parent monitor available during setup and restarts. The camera's motion, crying and sound switches also affect alerts on the parent monitor. Changes work in both directions. To mute phone alerts only, use the delivery menu in step 5.

Already using Ramili Talk 0.1.0? [Update to 0.1.1](english.md#update-ramili-talk-from-010-to-011).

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

Skip this step if you only want the dashboard. Standard alerts need no YAML, helper, automation or voice login.

1. Sign in to this HA server in [Home Assistant Companion](https://companion.home-assistant.io/docs/notifications/notifications-basic/) on each phone and allow notifications. The Mobile App integration must expose an enabled `notify` entity for the phone.
2. As an administrator, open **Settings → Devices & services → Ramili Talk → Configure**. In **Phones and events**, choose your phone and leave only **Call button** checked for the first test. The chosen events apply to all connected cameras.
3. Give each phone a unique **Display name** of 1–32 characters. For a first test, choose **No presence check**. To use home-only delivery, link each phone to a person whose presence HA tracks. Save the final form.
4. Refresh the HA page. The delivery mode starts at **Выключено** (off). Turn on delivery in step 5.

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

Choose **Только …** for your phone. When ringing the parent monitor is safe, press the camera's physical call button once and check that your phone receives a message. Choose your preferred mode after the test. Saving phone settings or changing camera assignments resets delivery to off.

To add a settings page, add a second card and choose **Вид → Настройки**. To show one model, select it under **Камера**. Turn off **Показывать живое видео** to allow snapshots in the monitor view.

## Talkback

1. Sign in to HA as an administrator on a computer. Expand **Рация и колыбельные** under the video. Choose the Smart Life account region **EU** or **WE** and click **Связать со Smart Life**. Only those regions are supported. Open **+ → Scan** in Smart Life on your phone and approve the QR login. All selected cameras must be in the same account. This step requires internet access.
2. Open HA over **HTTPS** on a phone connected to the home network. Talkback uses a direct IPv4 WebRTC connection to the camera. Remote access to HA alone does not provide this connection.
3. Wait until the motor stops. Check the image before speaking. The camera speaker may temporarily rise to level 7 out of 10. During a call, Tuya Local controls, sensor updates and alerts may pause.
4. Tap **Говорить** (speak) once, allow microphone access and wait for **Говорите**. Tap **Стоп** to end the call. Transmission lasts up to 25 seconds. Check speaker volume and sensor updates afterwards.

## RV100 pan and tilt

Ramili Talk registers the JavaScript module automatically. Use the script blueprint installed during camera preparation.

1. Under **Settings → Automations & scenes → Scripts**, create a script from **Ramili RV100 · джойстик и свайпы**. Choose the same RV100 for all six fields. Map **PTZ вверх** to up, **PTZ влево** to left, **PTZ вниз** to down, **PTZ вправо** to right, **PTZ стоп** to stop and **Приватный режим** to privacy. Keep the default icons. Save the script with a recognizable name.
2. Edit the monitor card. Under **Сценарий поворота RV100**, choose your saved script. This field is hidden in the settings view and for VRC400 alone. Save and exit the editor. If using YAML, add `ptz_script: script.nursery_pad` with your own script ID.
3. Check that the camera can move freely and that power is accessible. End any call. With privacy and tracking off, press **Стоп** first, then tap one arrow briefly. Watch the camera stop. If it keeps moving, press **Стоп**, try **PTZ стоп** on the Tuya Local device page and safely disconnect power if necessary.

## Picture-in-picture on Android

Allow picture-in-picture for Home Assistant Companion in Android settings. Ramili Talk loads the module for the selected cameras. End talkback and reload Companion. Open the camera's standard **More info** dialog. Tap PiP for system picture-in-picture. If the video stays fullscreen, use the Home gesture. Hold PiP for half a second and release for a movable mini-player inside HA. Behavior depends on Android, WebView and the HA player.

## Update Ramili Talk from 0.1.0 to 0.1.1

End talkback, wait for the camera to stop moving and back up HA. Keep the parent monitor available during the restart.

- **Marketplace.** Open **Settings → Marketplace → Installed → Ramili Talk** and update to **0.1.1**. If the update is not yet visible, check again later. You can keep the existing repository entry.
- **File installation.** Download `ramili-install-0.1.1.zip` from [the release](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.1.1). Save local edits separately. Compare and replace only `__init__.py`, `frontend.py`, `manifest.json` and `strings.json` in `custom_components/ramili_talk/` with their counterparts in the archive. The HTML wizard stops when it finds a file with different contents.

Check the HA configuration. Restart HA after a manual update or when Marketplace prompts you. Refresh the dashboard and check the video and phone selection. Camera pairings, Tuya Local profiles and blueprints can stay in place.

## Profile recovery after Tuya Local updates

Ramili Talk installs working profiles in `custom_components/tuya_local/devices/` and stores recovery copies in `custom_components/ramili_talk/profiles/`.

Save any personal profile edits separately before updating Tuya Local. Its installer can replace the whole devices folder. Ramili Talk checks profiles when HA starts and after a detected Tuya Local update. With at least one linked, enabled camera, Marketplace installations check both prepared profiles so you can add a second model later. File installations check linked, enabled cameras only. It verifies the recovery copy against its SHA-256 checksum and restores only missing profiles. Existing files are left untouched. If a problem needs attention, look for a persistent notification in HA. No phone alert is sent for this check.

If Ramili Talk is disabled or not installed, restore the missing `ramili_rv100.yaml` or `ramili_vrc400.yaml` manually from the matching ZIP. If a working file differs, save a copy and compare it first. If the recovery copy itself is damaged, replace it from the same release. If a camera still shows a setup error after the repair, reload only that camera's Tuya Local entry. Check temperature and humidity.

## Alternative installation from files

Use this route if you cannot use Marketplace. Back up HA first. If Tuya Local is already installed, keep its existing folder and profiles. Otherwise, download **Source code (zip)** from the [latest stable Tuya Local release](https://github.com/make-all/tuya-local/releases/latest). Extract it and copy only the `tuya_local` directory from `custom_components` into the HA configuration folder’s `custom_components` directory. Create that directory alongside `configuration.yaml` if needed. Check for `custom_components/tuya_local/manifest.json`.

Open [Ramili 0.1.1](https://github.com/NickAvem-m/ha-ramili-baby-monitor/releases/tag/0.1.1) and select the installer under **Assets**. For Ramili, **Source code** and **Code → Download ZIP** contain the source tree.

- **Wizard.** Open **setup.html** in desktop Chrome or Edge. Select **RV100**, **VRC400** or **Обе** (both). Keep **Панель и рация Ramili Talk** checked for the full kit. Select **Выбрать папку config** and choose the writable HA folder containing `configuration.yaml` and `custom_components/tuya_local/manifest.json`. On HA OS you can connect the folder via Samba share on your local network. Review the list, select **Копировать новые файлы** and allow writing. Wait for **Готово**. If adding another model later, first run this same wizard with **Обе** selected.
- **Manual ZIP.** Extract **ramili-install-0.1.1.zip** on your computer. Merge `custom_components`, `blueprints` and `www` into their HA counterparts. Check differences and save local edits before replacing a file.

Check your HA configuration and restart when safe. Continue with [step 3](english.md#3-connect-the-controls). If you are using only the video and profiles without Ramili Talk, use the [manual PiP instructions](pip.md#ручная-установка-файла) and [standalone RV100 controls](ptz.md#варианты-без-автоматической-панели).

## Troubleshooting and other options

- **Missing alerts.** Check **Tools → States**. The `event` state records the last event time. The `event_type` attribute identifies `ring`, `motion`, `cry` or `sound`. A `missed` report does not trigger a second call alert. Keep camera and HA clocks in sync. For VRC400, the battery must drop from above the threshold to that level or below while unplugged. The fallback threshold is 20%.
- **Duplicate alerts.** Check existing automations. For custom channels, dashboard links or text-to-speech, use the [optional blueprints](notifications.md) and exclude the same events from built-in alerts. Turning off Ramili delivery leaves separate automations active.
- **Basic cards without Ramili Talk.** Open the downloaded [card builder](../tools/card-builder.html) or paste the [RV100](../dashboard/rv100.yaml) or [VRC400](../dashboard/vrc400.yaml) example in a manual card. Replace every sample entity ID.
- **Optional [HA MCP assistance](assistant.md).** A connected assistant can help identify entities. Keep passwords, local keys, QR codes and backups private.
- **Removal.** End the call, wait for the motor to stop and switch off delivery. Remove the cards, optional resources and unused Ramili scripts and automations. Remove the Ramili Talk entry before deleting its files. Remove each Tuya Local camera entry before deleting an unused profile. Keep ONVIF if you still need video.
