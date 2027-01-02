# Troubleshooting

**English** · [Русский](../help.md) · [All guides](../../README.md) · [Install](install.md) · [Verification checklist](testing.md) · [Security](../../SECURITY.en.md)

## Installation and pairing

| Symptom | Check |
|---|---|
| Marketplace search cannot find an integration | [Open both repository links](install.md#install-both-integrations), starting with Tuya Local by make-all. Complete GitHub authorization if prompted |
| Ramili missing from Add integration | Look under **Settings → Marketplace → Installed**. Refresh the page. If prompted, check the HA configuration and restart once after both installations |
| Profiles ready, but no Tuya Local device | [Add the camera to Tuya Local](profiles.md), then return to Ramili |
| Profile preparation failed | Verify Tuya Local by make-all and HA write permissions. For a conflict, back up the existing file and compare it with the installed Ramili copy |
| Dependency installation failed | Check HA internet access and logs. A first installation may need `segno==1.6.6` |
| Camera and speaker pair missing | Select **Choose manually** or fill in the fields directly. Use one device’s model, ONVIF video and speaker volume. On VRC400 use the 1–10 control |
| Assignment rejected | Compare the exact IPv4 address in ONVIF and Tuya Local. Check the [profile](profiles.md#choose-the-device-type) and protocol **3.5**. Each camera and speaker can be used once |

## Video and controls

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Checks and tests**. Check ONVIF, Tuya Local and Profile. For a dash beside Smart Life, [link talkback](talk.md#link-to-smart-life).

| Symptom | Check |
|---|---|
| ONVIF reports `no_h264` | Enable H.264 on at least one stream |
| No Add card button | Use an administrator account on an [editable dashboard](dashboard.md#create-a-blank-dashboard) |
| Temperature appears but video is blank | Open [ONVIF video](start.md) directly. Check address, password, connectivity from HA, H.264 and privacy mode. Verify live video and snapshots separately |
| Two entities appear for one camera after it reconnects | Check **Monitor** first. If video works there, update [your cards](dashboard.md#automatic-video-selection) and check automations that use the old ID. If Ramili cannot verify the camera and profile, it will not switch. Check the [video and speaker assignment](extra-cameras.md) |
| Video disabled in Home Assistant, talkback and pan controls unavailable | Open **Settings → System → Repairs** and restore the [disabled ONVIF record](dashboard.md#automatic-video-selection). Keep both records for the same profile enabled and leave talkback paired |
| No timer | Refresh the page and expand **Talk and lullabies**. Check permissions for the ONVIF camera and Tuya Local lullaby switch. [Timer](monitoring.md#sleep-timers) is below **Play** |
| No snapshot or buttons | Check [this camera’s settings](alerts-settings.md#snapshots-and-actions), the event type and Companion access to HA. Expand the notification |
| Frozen frame warning | Check live video. [Three identical snapshots](monitoring.md#frame-checks) can also indicate a still scene |
| Video works but sensors do not | End talkback and close the camera app. Check the [Tuya Local profile](profiles.md) and any [profile warnings](#tuya-local-updates) in HA |
| Unknown `ramili-panel` | Check the Ramili entry. Fully refresh the page or restart Companion. Ramili registers its own card |
| Camera or controls missing | Check the card’s camera selector, entity availability and permissions. After a replacement check **⋮ → Reconfigure** |
| Model shown instead of name | Enter names in **Configure → Notifications → Camera names and notification link** and refresh the dashboard |
| No minimum volume or event log | Open the **Settings** card as an administrator. Look below each speaker volume and at the bottom of the card |
| Entity ID changed | Verify live video. Check **⋮ → Reconfigure → Edit assignment**, then check custom cards and automations |
| Microphone unavailable | Check HTTPS, microphone permissions, local Wi-Fi access and [Smart Life pairing](talk.md) |
| RV100 arrows missing or inactive | Select **Monitor**, end talkback and check privacy, permissions and [Tuya Local buttons](ptz.md#troubleshooting) |
| PiP missing | Open the standard player in Companion on Android. Check permissions and [PiP setup](pip.md) |

## Missing notifications

1. Check **[Ramili settings](dashboard.md#ramili-settings) → More → Phones and owners**. Open the [event](alerts-settings.md#choose-an-event) and check **Send notifications** and **Recipients**. If the phone is missing, sign in through Companion on this server and enable the device’s `notify` entity.
2. On the [monitor card](dashboard.md) choose your phone under **Alerts and calls**. Check delivery mode after changes to phones, owners or camera assignments. For home-only delivery link a person whose current state is `home`.
3. Open **Configure → Checks and tests → Who would receive an alert now?**. Compare recipients. [Test one phone](recipients.md#test-one-phone) if appropriate.
4. To check a physical call, end talkback and press the camera button once when safe. Under **Developer tools → States**, find the [call event](profiles.md#verify-the-call-button). Inspect the timestamp and `event_type`. Look for `ring`. A later `missed` event does not send another alert.
5. For a recent `ring`, compare camera and server clocks, phone permissions and Companion connectivity. HA filters old and repeated events. [Review delivery settings](recipients.md).

**Battery alerts audible in vibrate mode.** Open [Low battery and Critical battery · 10%](recipients.md#low-battery-on-vrc400) separately. For each, set **Android → Speech → Off** and choose a regular channel. Check the channel in the phone’s Home Assistant notification settings.

**Message without speech.** Open the event under **Ramili settings → Alerts**. Check [Android → Speech](recipients.md#voice-on-android), per-phone exclusions, text-to-speech support and the selected audio stream volume. With the recipient’s permission run **More → Checks and tests → Test voice**. Alarm volume can be audible in vibrate mode.

**Wrong language.** Check [Speech language](recipients.md#speech-language) for this phone, its installed voice and language support. **Auto** uses the server language. Existing Tuya Local entities may retain their original names.

**Message opens only the dashboard.** Choose a specific camera event in **Test notification**. Plain text tests have no camera link. Verify the [destination view](recipients.md#notification-appearance), camera permissions and unique phone names in Companion.

**Duplicate alerts.** Check for a [custom automation](recipients.md#avoid-duplicates) using the same event and phone. The dashboard selector affects built-in messages only. Review the automation trace separately.

**No VRC400 battery warning.** Enable [Low battery on VRC400](recipients.md#low-battery-on-vrc400). The level must drop through the configured threshold or 10% while unplugged. Removing the cable with a low charge produces no alert.

## Updates and recovery

### Update Ramili

1. End talkback, wait for the motor to stop and back up HA. Keep the parent monitor available.
2. Open **Settings → Marketplace → Installed → Ramili Baby Monitor** and install the update. Keep the existing integration entry in **Devices & services**. Deleting it resets talkback pairing.
3. Check configuration under **Developer tools → YAML**. If valid, restart HA and refresh your dashboard.
4. Check video and recipients. If the dashboard path changed, [select it again](recipients.md#notification-appearance).

### Tuya Local updates

Updates may replace the Tuya Local `devices` directory. Keep custom profile edits separately.

With Ramili and at least one linked Tuya Local camera enabled, Ramili checks the RV100 and VRC400 profiles when HA starts and after a detected Tuya Local Marketplace update.

- Missing profiles are restored after verifying the bundled copy’s checksum. Existing files are preserved.
- If a camera could not load due to the missing profile, Ramili attempts to reload its Tuya Local entry.
- Check sensor readings and HA notifications. Successful recovery is silent.

| Warning | Action |
|---|---|
| File differs | Back up the custom copy. Compare the file in `custom_components/tuya_local/devices/` with the matching file in `custom_components/ramili_talk/bundled/en/profiles/` for English or `custom_components/ramili_talk/profiles/` for Russian |
| Recovery copy missing or damaged | Download Ramili Baby Monitor again in Marketplace |
| No file access | Check HA permissions on `custom_components/tuya_local/devices/` |
| Profile restored but camera unavailable | Under **Settings → Devices & services → Tuya Local** use **⋮ → Reload** for that camera. Verify readings and [call events](profiles.md#verify-the-call-button) |

## Remove Ramili

1. End talkback and wait for the motor to stop. Select **Alerts and calls → Off**. Remove the cards and disable Ramili automations and scripts.
2. Remove **Ramili Baby Monitor** under **Settings → Devices & services**. To remove integration files use **Settings → Marketplace → Installed → Ramili Baby Monitor → Remove**.
3. Check Smart Life authorizations. Keep Tuya Local entries and profiles for sensors or ONVIF for video as needed. Remove only unused blueprints and profiles.
4. Verify alerts on the parent monitor. Removing the integration leaves camera detection settings in place.
