# Camera sensors and controls in Tuya Local

**English** · [Русский](../profiles.md) · [All guides](../../README.md) · [Install](install.md) · [ONVIF video](start.md) · [Phone alerts](recipients.md) · [Help](help.md)

[Tuya Local by make-all](https://github.com/make-all/tuya-local) provides camera controls, sensor readings and events. Its device profiles are specific to this integration. LocalTuya and the built-in Tuya integration use other formats.

[Install both integrations and prepare the camera profiles](install.md#prepare-the-cameras). Then add each camera to Tuya Local.

> [!IMPORTANT]
> **Sound**, **Crying** and **Motion** change detection and alerts on the parent monitor. Changes on that monitor also appear in Home Assistant (HA). To mute phones only, [change delivery mode](recipients.md#delivery-mode). Keep another way to monitor your child while setting up.

## Add the camera

1. Open **Settings → Devices & services → Add integration → Tuya Local**. For additional cameras, select **Add entry** on the Tuya Local page. Check for an existing entry first.
2. Choose cloud-assisted setup with Smart Life. You need internet access for this step. If prompted for a user code, find it under **Profile → Settings → Account and Security → User Code** on the phone.
3. Enter the code in Tuya Local on a computer or tablet. In Smart Life on your phone, select **+ → Scan**, scan the QR code displayed by HA and confirm. If the account is already linked, you may see the camera list immediately.
4. Select the camera. Choose **None** for the gateway. The wizard can retrieve the device ID and local key from your account. Close Smart Life before the connection test. Some cameras allow only one local Tuya connection at a time.
5. If prompted, let HA search for the IP address. Enter it manually if discovery fails.

| Field | Value |
|---|---|
| IP address or host | Use the exact IPv4 address from ONVIF. A hostname and a numeric address compare differently |
| Protocol version | Select **3.5** explicitly. Ramili rejects `auto` |
| Poll only | Leave off to receive events |
| Subdevice ID | Leave blank for a camera connected directly to Wi-Fi |

## Choose the device type

After testing the local connection, Tuya Local suggests a profile under **Choose the type of device**. Compare **Device type** with the label on the camera. If it differs, select the correct entry. [Check profile availability](#missing-profile) if the option is absent.

| Camera | Profile ID | Bundled file |
|---|---|---|
| RV100 | `ramili_rv100` | [ramili_rv100.yaml](../../custom_components/ramili_talk/bundled/en/profiles/ramili_rv100.yaml) |
| VRC400 | `ramili_vrc400` | [ramili_vrc400.yaml](../../custom_components/ramili_talk/bundled/en/profiles/ramili_vrc400.yaml) |

| RV100 | VRC400 |
|---|---|
| ![RV100 device type](../../assets/en/profile-rv100.png) | ![VRC400 device type](../../assets/en/profile-vrc400.png) |

Confirm, name the device and save. Use one Tuya Local entry per camera.

HA installs English profiles and blueprints on first setup unless the server language is Russian. Existing files keep their language. Changing your user interface language updates the Ramili cards without renaming Tuya Local entities.

## Check sensors and speaker

1. Open **Settings → Devices & services → Tuya Local** and select the device. Compare temperature and humidity with the camera app. Check battery and external power on VRC400. Locate the PTZ stop button on RV100 without moving the camera.
2. Find the speaker volume control (1–10). VRC400 also has a number for the low battery threshold.
3. [Link video and controls](install.md#match-video-and-speaker). Under **Camera and speaker**, select the row with this device’s ONVIF video and volume control. If needed, choose the model, video and volume manually.
4. [Choose phones and events](recipients.md) and enable a delivery mode on the monitor card.

Ramili translates labels on its own cards. Existing entity names on the Tuya Local device page and raw state values used in automations may still be in Russian. Identify controls by device, range and icon. Use the actual state from HA when writing automations.

## Available controls

| Feature | RV100 | VRC400 |
|---|:---:|:---:|
| Temperature, humidity, night light and night vision | ✓ | ✓ |
| Crying, sound, motion and call button events | ✓ | ✓ |
| Volume, lullaby selection and repeat mode | ✓ | ✓ |
| Recording and mode with a compatible microSD card | ✓ | ✓ |
| ONVIF enabled status | ✓ | ✓ |
| [Pan, tilt](ptz.md) and tracking | ✓ | — |
| Charge, external power and 10–50% threshold | — | ✓ |

Controls depend on firmware and HA settings. Use the RV100 directional pad on **Monitor**. Individual direction buttons on the device page may leave the motor running.

## Verify the call button

Under **Developer tools → States**, find the call entity in the `event` domain. Its state is the last event time. The `event_type` attribute identifies the event. The initial state can be `unknown`.

When a call will not disturb anyone, press the physical button once. Check for a fresh timestamp and `ring`. [Verify phone delivery separately](recipients.md#check-a-call).

| Camera event | `event_type` | Meaning |
|---|---|---|
| Call | `ring` | Call started |
| Call | `missed` | Missed call, no second ring |
| Motion | `motion` | Movement detected |
| Sound | `sound` | Sound detected |
| Crying | `cry` | Crying detected |

## Missing profile

Close the incomplete Tuya Local wizard. Open **Add integration → Ramili Baby Monitor** and confirm [camera preparation](install.md#prepare-the-cameras) if offered. You can close **Profiles ready** without losing the files. Reopen Tuya Local, check the address, protocol 3.5 and model, then check HA notifications and logs.

After a Tuya Local update, an enabled Ramili entry can [restore missing profiles](help.md#tuya-local-updates). If HA reports `Configuration file for … not found`, check HA notifications and the affected Tuya Local entry.

## Firmware compatibility

Sound and crying use Tuya data points 141 and 237. Motion and calls share 212. If events disappear after a firmware update, check the metadata format on these data points.

Keep keys, passwords, QR codes, full logs and private camera screenshots out of public reports.
