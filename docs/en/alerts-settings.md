# Mobile alerts

**English** · [Русский](../alerts-settings.md) · [All guides](../../README.md) · [Install](install.md) · [Recipients](recipients.md)

On the **Settings** card, open **[Ramili settings](dashboard.md#ramili-settings) → Notifications**. First [add phones](recipients.md) and choose a delivery mode under **Alerts and calls**. Without a card, open **Settings → Devices & services → Ramili Baby Monitor → Configure → Notifications → By event**.

## Choose an event

| Event | Trigger |
|---|---|
| Call button | Someone presses the button on the camera |
| Crying, Motion or Sound | The camera detects the event. Check its detection switch under the video |
| Low battery, Critical battery · 10% | An unplugged VRC400 reaches its [warning threshold](recipients.md#low-battery-on-vrc400) or 10% |
| Connection, video and power | Connectivity or frame checks report a problem or recovery, or VRC400 external power changes |
| Temperature and humidity | Temperature or humidity leaves the selected range or returns to normal |

For connection and climate alerts, enable the relevant [checks](monitoring.md) under **Cameras and timers** for each camera. Set limits and delays there. Choose recipients and sounds separately for these two groups in **Notifications**. Speech starts off for both.

| Event list | Alert settings |
|---|---|
| ![Choose an event](../../assets/en/alert-events.png) | ![Low battery options](../../assets/en/battery-alert.png) |

1. Open an event. Enable **Send notifications** and choose **Recipients**. Only phones selected here and allowed by the shared mode can receive this alert. For example, **Home only** skips phones without a linked person.
2. Expand **Android** for the channel, importance and speech or **iPhone** for sound and priority. Motion and sound also offer **Quiet hours and repeats**.
3. Tap **Preview** to check the draft without sending anything. Tap **Save**. Critical iPhone alerts require another confirmation.
4. Open **All settings → Checks and tests → Who would receive an alert now?** to check saved rules against current presence, exclusions and pauses. 🔊 marks speech on Android. [Test one phone](recipients.md#test-one-phone) to verify delivery.

**VRC400 example.** For **Low battery**, enter “Ramili · Battery” as the channel, select normal importance and set **Speech → Off**. For **Critical battery · 10%**, choose a separate channel and enable **Speech → Alarm** if needed. Leave speech off for both events if you want sound to follow the phone and channel settings alone.

## Snapshots and actions

In **Notifications**, choose calls, crying, motion or sound. Expand **Snapshots and actions**. Select cameras separately under **Include snapshots from** and **Show buttons for**. Save. Both options start off and work on Android and iOS. HA checks the Companion registration, user permissions, camera privacy and current recipients.

For camera defaults, open **Edit multiple events → Snapshots and buttons**. Individual event settings take priority. If there are exceptions, check **Apply these two settings to all four events** to replace them with the camera defaults.

![Camera snapshots and notification actions](../../assets/en/attachments.png)

Companion fetches the current image from `/api/camera_proxy/<entity_id>` on the HA server when it loads the notification. The image may differ from the start of the event. The integration saves no image files. The phone needs access to HA and the image may appear on the lock screen.

Expand the notification to see available buttons. The phone may ask you to unlock it.

- **Camera & talk** opens the camera and talkback controls with the microphone off.
- **Night light on** appears when the light is off and the user has permission to control it. The command will not run during talkback.
- **Mute motion & sound 15 min** pauses those alerts from all cameras on this phone only. Call and crying alerts keep their settings. An existing longer pause remains in effect.

The light and pause actions are single-use and must reach HA within 10 minutes. After HA restarts or the integration reloads, only the camera link remains usable in an old notification.

## Event log

As an administrator, click **Event log** at the bottom of the dashboard’s **Settings** card. Click **Refresh** for new events. The log shows up to 50 recent events with their time and camera. It stays in memory until HA restarts and contains no photos or phone details. An entry confirms that HA received an event. Check delivery on the phone itself.

![Event log on the settings card](../../assets/en/journal.png)

## Android channels

Open an event and expand **Android**. To set up several alerts together, open **Edit multiple events → Android channels**. By default calls use `alarm_stream`. Other events use the default baby monitor channel in the HA server language. Clear a channel field to restore its default.

For example, enter **Ramili · Crying** for crying, choose high importance and send a crying test. Open Home Assistant notification settings on that phone and pick a sound for the new channel. Repeat on each Android phone.

The list offers suggestions and previously saved names. Companion does not expose a list of channels to the server. Enter an existing name exactly as it appears on the phone to reuse that channel. Events assigned to the same channel share its settings. Android sets importance when it first creates a channel. Adjust existing channels on the phone. Changing the name leaves the old channel in place.

Under [Speech](recipients.md#voice-on-android), choose **Off**, **Media** or **Alarm**. Speech is independent of the channel melody. A phone in vibrate mode may play the voice and suppress the melody. The integration leaves phone volume unchanged.

![Android channels and importance](../../assets/en/channels.png)

## iPhone and iPad

Open an event and expand **iPhone**. Leave sound blank to use phone settings, choose `default` for the default tone or `none` for silence, or enter a sound filename ending in `.caf`, `.wav` or `.aiff`. The file must already be available to Companion on each phone. The integration does not upload it.

| Priority | What iOS does |
| --- | --- |
| Automatic | Keeps Companion defaults |
| Passive | Delivers silently without waking the screen |
| Active | Follows system sound and Focus settings |
| Time sensitive | May bypass Focus if allowed |
| Critical | May sound in Silent mode and during Focus |

Critical alerts require a separate confirmation in the integration and permission in Home Assistant notification settings on each iPhone. This applies to tests of those events too. iOS never receives the Android speech command.

![Sound and priority on iOS](../../assets/en/ios.png)

## Exceptions and pauses

- Under **Individual phone settings**, pick a phone and check only the exceptions. Disable notifications and voice together or turn off speech alone on Android. Excluding a phone here clears it in the event’s recipient list and vice versa. On Android you can also [choose the speech language](recipients.md#speech-language).
- Pause motion and sound alerts including speech for 15, 30 or 60 minutes. Choose **End pause** to resume early. Pauses survive HA restarts.
- **Quiet hours and repeats** can pause motion and sound for every phone daily in HA local time. Overnight schedules such as 22:00 to 07:00 are supported. To keep motion alerts overnight, go to **Motion → Quiet hours and repeats** and clear **Respect quiet hours**. A manual pause on an individual phone still applies.
- Motion and sound intervals apply all day per camera, event and phone. Enter 0–3600 seconds. Zero keeps the built-in five-second deduplication. Reloading the integration resets the additional cooldown counters.
- Pauses, schedules and cooldowns leave calls, crying and battery alerts alone. Recipient selection and explicit exclusions still apply. Connection, power and climate alerts have their own recipients and speech settings.

![Quiet hours and intervals](../../assets/en/quiet.png)

If you receive text without a link, check for duplicate Companion device names and verify dashboard access with the recipient’s account. When HA cannot verify a route, regular events fall back to plain text. A link test fails in this case. Acceptance by HA does not prove phone delivery.
