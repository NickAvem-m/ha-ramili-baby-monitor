# Security and privacy

**English** · [Русский](SECURITY.md) · [Overview](README.md) · [Troubleshooting and removal](docs/en/help.md)

## Installation and updates

- Back up Home Assistant before installation. Custom integrations run with HA permissions. Verify the [repository URL](https://github.com/NickAvem-m/ha-ramili-baby-monitor) in Marketplace and use releases from sources you trust.
- Confirm GitHub access for Marketplace on GitHub itself. Keep the code shown in HA private. Never send anyone your HA password to configure cameras or phones.
- After you confirm **Prepare cameras**, Ramili installs missing profiles in `custom_components/tuya_local/devices/` and blueprints in `blueprints/script/ramili/` and `blueprints/automation/ramili/`. Check these separately during [removal](docs/en/help.md#remove-ramili) because they are outside `custom_components/ramili_talk/`.
- Automatic recovery restores only missing `ramili_rv100.yaml` and `ramili_vrc400.yaml` files after checking the SHA-256 checksum of the bundled copy. Back up your edits separately. Use an HA backup to restore settings and keys.

## Home network and access

- Use cameras you are authorized to control. Tell household members who can see the video and receive alerts.
- Keep ONVIF, RTSP and Tuya ports closed to the internet. Use secure remote access to HA for remote viewing. Limit camera permissions to the intended accounts. Hiding a card does not restrict access.
- Store local keys and passwords in HA integration settings. Keep them out of YAML, `www`, PiP resource URLs, support requests and the card editor. Static files under `www` may be accessible without signing in.
- Ramili loads dashboard, talkback, PiP and movement JavaScript in the signed-in user’s HA interface. Review the source and verify its origin. Tapping PiP may minimize the Android app. People nearby may see the floating video.
- Lock screen notifications, pictures and speech can reveal household activity. For the first test use one consenting recipient. Alarm volume may be audible on vibrate.

## Recipients and speech

Ramili stores phone display names and references to selected registry entries in HA settings. Names appear in delivery modes and may reach HA history and backups. Choose labels without phone numbers or full names. Users with control of the shared selector can change recipients for all cameras.

Camera names may appear on the lock screen and be spoken aloud. Use neutral names. Choose a [dashboard view](docs/en/recipients.md#notification-appearance) recipients can access. When entering a path manually omit server details, parameters and keys. Check camera permissions and lock screen settings. The microphone requires manual activation.

Home-only delivery uses a person’s HA state. The message contains no coordinates. Depending on Companion settings, alerts may pass through a cloud service. When a phone changes owners, remove it from the list and check custom automations too.

Android speech starts off. When enabled Companion receives a separate command containing the text to speak. Review the phone speech engine’s settings and privacy terms. [Speech language](docs/en/recipients.md#speech-language) can differ for each Android device.

**Test notification** and **Test voice** target one saved phone after confirmation. A test can sound even when the owner is away or delivery is off. Warn the recipient first.

## Child safety

Cameras, automations, detectors and phone alerts cannot guarantee continuous supervision. Loss of power, network or app service may cause missed events. Keep the camera and cables out of reach. Check clearance and access to power before moving the camera. Stop commands can fail. Leave device safety features enabled.

## Reporting problems

For ordinary reproducible bugs, use Issues with fictional identifiers. Keep HA backups, private images, child photos, audio, diagnostics exports and complete logs out of reports.

For security concerns use **Security → Report a vulnerability** in the repository if available. Otherwise request a private channel from the maintainer without disclosing technical details. Never post vulnerabilities or secrets in a public issue.

After accidental disclosure, revoke access or rotate the affected secret immediately. Removing a file from the latest version leaves it in history.

## Microphone and Smart Life pairing

- Limit camera selection and speaker access. Grant microphone permission only on a trusted HTTPS address. Latency checks also use the microphone. Check its indicator turns off afterwards.
- The owner confirms linking through the Smart Life web portal. Availability depends on that portal. Keep QR codes, sign-in details, storage contents and backups private. On ownership changes remove the integration and review Smart Life permissions.
- Talkback may temporarily raise speaker volume to the selected minimum, 7 out of 10 by default. [Choose zero](docs/en/talk.md#talkback-volume) to disable automatic adjustment. Tuya Local communication pauses for that camera. Stop the motor first and keep another way to monitor the room. After a connection failure check volume and sensors manually. [Removal and recovery](docs/en/help.md)
