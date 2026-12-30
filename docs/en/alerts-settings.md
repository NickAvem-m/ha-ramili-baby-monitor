# Mobile alerts

**English** · [Русский](../alerts-settings.md) · [All guides](../../README.md) · [Install](install.md) · [Recipients](recipients.md)

On the **Settings** card, open **[Ramili settings](dashboard.md#ramili-settings) → Alerts**. First [add phones](recipients.md) and choose a delivery mode under **Recipients**. Without a card, open **Settings → Devices & services → Ramili Baby Monitor → Configure → Notifications → By event**.

## Choose an event

| Event | Trigger |
|---|---|
| Call | Someone presses the button on the camera |
| Crying, Motion or Sound | The camera detects the event. Check its detection switch under the video |
| Low battery, Critical battery · 10% | An unplugged VRC400 reaches its [warning threshold](recipients.md#low-battery-on-vrc400) or 10% |
| Connection | Connectivity or frame checks report a problem or recovery, or VRC400 external power changes |
| Climate | Temperature or humidity leaves the selected range or returns to normal |

For connection and climate alerts, select a camera under **Cameras**. Open **Connection and power** or **Climate** below its card, enable the relevant [checks](monitoring.md) and set limits and delays. Choose recipients and sounds for each group under **Alerts**. Speech starts off for both.

If there are no phones yet, tap **Add a phone**. Once you save the first phone, **Edit multiple events** appears under **Alerts**. Choose **Events**, **Android channels**, **iPhone sounds and priorities** or **Android speech**.

![Edit multiple events in the overview](../../assets/en/alert-events.png)

1. Tap the event name in the **Alerts** table. Enable **Send notifications** and choose **Recipients**. Only phones selected here and allowed by the shared mode can receive this alert. For example, **Home only** skips phones without a linked person.
2. Expand **Android** for the channel, importance and speech or **iPhone** for sound and priority. Motion and sound also offer **Quiet hours and repeats**.
3. Tap **Preview** to check the draft without sending anything. Tap **Save**. Critical iPhone alerts require another confirmation.
4. On the overview, tap **Alerts → Who gets it?** Select an event and a camera. This estimate uses saved settings, presence, exclusions and pauses. Tap **Detailed routing** to check recipients and Android speech. [Test one phone](recipients.md#test-one-phone) to verify delivery.

**VRC400 example.** For **Low battery**, enter “Ramili · Battery” as the channel, select normal importance and set **Speech → Off**. For **Critical battery · 10%**, choose a separate channel and enable **Speech → Alarm** if needed. Leave speech off for both events if you want sound to follow the phone and channel settings alone.

## Snapshots and actions

1. Under **Alerts**, tap **Call**, **Crying**, **Motion** or **Sound**. Make sure the event includes the camera you want.
2. In **Snapshots and buttons**, select the snapshot and any combination of the three buttons for each camera. You can keep just the snapshot or turn everything off.
3. Tap **Preview** to check the draft without sending it. Tap **Save**.

For example, to hide the pause button in motion alerts from one camera, open **Motion** and clear **Pause 15 min** for that camera only. Tapping the notification body still opens the regular camera player even if you hide all the buttons.

![Motion alert snapshot and button choices for each camera](../../assets/en/attachments.png)

Companion fetches the current image from `/api/camera_proxy/<entity_id>` on the HA server when it loads the notification. The image may differ from the start of the event. The integration saves no image files. The phone needs access to HA and the image may appear on the lock screen.

Expand the notification to see available buttons. On Android, **PiP** replaces **Camera**. On iPhone, **Camera & talk** stays the same. Your existing choices for each event and camera carry over. The phone may ask you to unlock it. HA checks the Companion registration, user permissions, camera privacy and current recipients.

- **PiP on Android** is experimental. Companion opens the camera and tries once to float the video over other apps. [Allow PiP and end any talkback session](pip.md#from-a-notification) first.
- **Camera & talk on iPhone** opens the camera and talkback controls with the microphone off.
- **Night light** appears when the light is off and the user has permission to control it. The command will not run during talkback.
- **Pause 15 min** pauses motion and sound alerts from all cameras on this phone only. Call and crying alerts keep their settings. An existing longer pause remains in effect.

The light and pause actions are single-use and must reach HA within 10 minutes. After HA restarts or the integration reloads, these two actions stop working in old notifications.

## Event log

As an administrator, click **Event log** at the bottom of the dashboard’s **Settings** card. Click **Refresh** for new events. The log shows up to 50 recent events with their time and camera. It stays in memory until HA restarts and contains no photos or phone details. An entry confirms that HA received an event. Check delivery on the phone itself.

![Event log on the settings card](../../assets/en/journal.png)

## Android channels

Open an event and expand **Android**. To set up several alerts together, open **Alerts → Edit multiple events → Android channels**. By default calls use `alarm_stream`. Other events use the default baby monitor channel in the HA server language. Clear a channel field to restore its default.

For example, enter **Ramili · Crying** for crying, choose high importance and send a crying test. Open Home Assistant notification settings on that phone and pick a sound for the new channel. Repeat on each Android phone.

The list offers suggestions and previously saved names. Companion does not expose a list of channels to the server. Enter an existing name exactly as it appears on the phone to reuse that channel. Events assigned to the same channel share its settings. With **Automatic** importance, Ramili requests high importance for calls. Other events follow the channel settings. Android sets importance when it first creates a channel. Adjust existing channels on the phone. Changing the name leaves the old channel in place.

Under [Speech](recipients.md#voice-on-android), choose **Off**, **Media** or **Alarm**. Speech is independent of the channel melody. A phone in vibrate mode may play the voice and suppress the melody. The integration leaves phone volume unchanged.

![Android channels and importance](../../assets/en/channels.png)

## iPhone and iPad

Open an event and expand **iPhone**. For multiple alerts, open **Alerts → Edit multiple events → iPhone sounds and priorities**. Leave sound blank to use phone settings, choose `default` for the default tone or `none` for silence, or enter a sound filename ending in `.caf`, `.wav` or `.aiff`. The file must already be available to Companion on each phone. The integration does not upload it.

| Priority | What iOS does |
| --- | --- |
| Automatic | Ramili leaves the priority unset. Your iPhone notification and Focus settings apply |
| Passive | Delivers silently without waking the screen |
| Active | Follows system sound and Focus settings |
| Time sensitive | May bypass Focus if allowed |
| Critical | May sound in Silent mode and during Focus |

Critical alerts require a separate confirmation in the integration and permission in Home Assistant notification settings on each iPhone. This applies to tests of those events too. iOS never receives the Android speech command.

![Sound and priority on iOS](../../assets/en/ios.png)

## Exceptions and pauses

- In **Alerts**, tap a phone’s column heading and choose **Language and exceptions**. Check only the exceptions. Disable notifications and voice together or turn off speech alone on Android. Excluding a phone here clears it in the event’s recipient list and vice versa. On Android you can also [choose the speech language](recipients.md#speech-language).
- Open **Modes → Pause alerts**, select a phone and pause motion and sound alerts including speech for 15, 30 or 60 minutes. Choose **End pause** to resume early. Pauses survive HA restarts.
- **Modes → Quiet hours** can pause motion and sound for every phone daily in HA local time. Overnight schedules such as 22:00 to 07:00 are supported. To keep motion alerts overnight, go to **Motion → Quiet hours and repeats** and clear **Respect quiet hours**. A manual pause on an individual phone still applies.
- Motion and sound intervals apply all day per camera, event and phone. Enter 0–3600 seconds. Zero keeps the built-in five-second deduplication. Reloading the integration resets the additional cooldown counters.
- Pauses, schedules and cooldowns leave calls, crying and battery alerts alone. Recipient selection and explicit exclusions still apply. Connection, power and climate alerts have their own recipients and speech settings.

![Quiet hours and intervals](../../assets/en/quiet.png)

If you receive text without a link, check for duplicate Companion device names and verify dashboard access with the recipient’s account. When HA cannot verify a route, regular events fall back to plain text. A link test fails in this case. Acceptance by HA does not prove phone delivery.
