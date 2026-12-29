# Install Ramili Baby Monitor

**English** · [Русский](../install.md) · [All guides](../../README.md) · [Gallery](gallery.md) · [Updates](help.md#update-ramili) · [Troubleshooting](help.md)

Use Home Assistant Core **2026.12 or later**, administrator access, an internet connection for HA and an RV100 or VRC400 in Smart Life.

1. Make a backup under **Settings → System → Backups**. Keep the parent monitor within reach during restarts.
2. [Connect the camera over ONVIF](start.md). Check for live H.264 video. Note its IPv4 address for Tuya Local.

## Install both integrations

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

Refresh HA. If prompted to restart, wait for both installations to finish, check the configuration under **Developer tools → YAML** and restart HA.

## Prepare the cameras

Open **Settings → Devices & services → Add integration → Ramili Baby Monitor** or use this button.

[![Start Ramili Baby Monitor setup](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ramili_talk)

Confirm the missing camera profiles and four blueprints on **Prepare cameras**. HA keeps existing files. If the HA server language is Russian, new profiles and blueprints use Russian. Otherwise they use English.

At **Profiles ready**, [add each camera in Tuya Local](profiles.md) in another tab. You can also close the wizard and reopen it later. If **New camera** appears, [check the pairing](#match-video-and-speaker).

| Prepare cameras | Profiles ready |
|---|---|
| ![Installation confirmation](../../assets/en/prepare.png) | ![Connection instructions](../../assets/en/connect.png) |

| Tuya Local setting | Value |
|---|---|
| Gateway | **None** |
| IP address | Same IPv4 address as ONVIF |
| Protocol | **3.5**. Ramili rejects `auto` |
| [Device type](profiles.md#choose-the-device-type) | `ramili_rv100` for RV100 or `ramili_vrc400` for VRC400 |

Check temperature, humidity and speaker volume before continuing.

## Match video and speaker

1. Return to **Profiles ready** and continue. If you closed the window, open **Add integration → Ramili Baby Monitor** again.
2. On **New camera**, select a pair under **Camera and speaker**. If only one pair matches, HA selects it for you. Check that the model, ONVIF video and Tuya Local speaker belong to the same camera.
3. If the pair is missing, select **Choose manually**. When there are no matches, the fields appear directly. Set **Model**, **ONVIF camera** and **Tuya Local speaker volume**. Choose the 1–10 speaker volume control. On VRC400, the other number controls the low battery threshold.
4. Confirm the pair. Under **Cameras**, choose **Add another camera** for each additional device. Finish with **Save list**.

![Pairing a camera with its speaker](../../assets/en/add-camera.png)

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Checks and tests**. Look for check marks beside **ONVIF**, **Tuya Local** and **Profile**. A dash beside **Smart Life** means you still need to [link talkback](talk.md).

| Settings | Checks and tests |
|---|---|
| ![Integration settings](../../assets/en/options.png) | ![Camera, profile and phone checks](../../assets/en/setup-check.png) |

In the built-in HA forms, to leave a page without saving, choose **← All settings** or **← Back** under **Action**, then **Continue**.

To add or change a camera later, open **⋮ → Reconfigure** on the Ramili entry. Choose **Add another camera**, **Edit assignment** or **Remove from list**, then **Save list**. Changing camera assignments switches phone delivery off. Dismiss old alerts, check each video and speaker, then [choose a delivery mode](recipients.md#delivery-mode) again.

## Add the dashboard

1. On an [editable dashboard](dashboard.md#create-a-blank-dashboard) choose **Edit → Add card → Ramili · Baby monitors**.
2. Choose **View → Monitor** and select a camera or **All cameras**. Save and check each stream. For RV100, [check motor stop](ptz.md#check-motor-stop).
3. Add a second card with **View → Settings** for lullabies, night light and detection. Leave edit mode. As an administrator, tap **[Ramili settings](dashboard.md#ramili-settings)** next to **Event log** at the bottom of the card. Use **Back** for the previous step or **All settings** for the main menu.

![Choose a view and camera](../../assets/en/editor.png)

## Test a phone

1. Sign in to this server with Home Assistant Companion on your phone. Allow notifications. Open **Ramili settings → Notifications → [Phones and names](recipients.md)** in HA. Select the phone, give it a name and optionally link a person for home-only delivery.
2. On first setup, **Events** opens next. Select **Call button** for the test. Save. To change it later, open **Notifications → Call button**.
3. In **Notification appearance**, select the dashboard and view with your camera. You can also name cameras here.
4. When a signal will not disturb anyone, open **All settings → Checks and tests → [Test notification](recipients.md#test-one-phone)**. Select your phone and a camera event, confirm and tap **Send test**. Tap the resulting alert to check the camera opens.
5. On the monitor, select your phone under **Alerts and calls**. Press the physical call button once. Check delivery, then select your usual recipients and events.

> [!IMPORTANT]
> **Sound**, **Crying** and **Motion** also change alerts on the parent monitor. To mute only the phones, select **Alerts and calls → Off**.

[Talkback](talk.md) · [Timers](monitoring.md#sleep-timers) · [PiP](pip.md) · [Notification settings](alerts-settings.md) · [Verification checklist](testing.md)
