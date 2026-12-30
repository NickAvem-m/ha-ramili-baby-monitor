# Choose phones and events

**English** · [Русский](../recipients.md) · [All guides](../../README.md) · [Install](install.md) · [Dashboard](dashboard.md) · [Appearance](#notification-appearance) · [Phone settings](alerts-settings.md) · [Speech](#voice-on-android) · [Tests](#test-one-phone) · [Custom actions](notifications.md)

After adding cameras, choose phones in Ramili Baby Monitor. The recipient selector appears above the video on the **Monitor** card.

## Connect phones

1. On each phone, sign in to the same server with [Home Assistant Companion](https://companion.home-assistant.io/docs/notifications/notifications-basic/) and allow notifications.
2. In HA open **Settings → Devices & services → Mobile App**. Check each phone has an enabled `notify` entity. Give each device a unique name in Companion.
3. For home-only delivery, open **Settings → People**. Link each person to their tracker and confirm that HA shows the correct presence. Skip this step if you do not need presence filtering.

## Select devices

End talkback or pairing. As an administrator, open **[Ramili settings](dashboard.md#ramili-settings) → More → Phones and owners** at the bottom of the **Settings** card. Select the devices and tap **Next**. The screenshots below show the built-in HA forms under **Settings → Devices & services → Ramili Baby Monitor → Configure → Notifications**.

![Select Companion devices](../../assets/en/phones.png)

For each phone set **Display name** to a unique short label of 1–32 characters. Under **Person for home-only delivery**, select the owner. Phones with **No presence check** are skipped in home-only mode.

On first setup, **Events** opens after the last phone. Choose at least one event for all cameras. To receive calls alone, select only **Call button**. Tap **Save** and [enable delivery](#delivery-mode). In the built-in HA form, leave **Action** at **Save** and press **Continue**.

| Phone and owner | Events |
|---|---|
| ![Name and presence](../../assets/en/owner.png) | ![Events for all cameras](../../assets/en/events.png) |

To change recipients or sound, open **Ramili settings → Alerts** and [choose an event](alerts-settings.md#choose-an-event). For the shared checklist, open **Alerts → Edit multiple events → Events**.

> [!IMPORTANT]
> **Motion, Crying and Sound** on the camera card also control detection and alerts on the parent monitor. Changes sync in both directions. To silence one event on phones alone, open that event and turn off **Send notifications**.

## Notification appearance

Under **Ramili settings → Cameras → Names and view**, enter camera names. In the built-in HA form, use the pencil to edit **Camera names**. Use up to 40 letters, digits, spaces or hyphens. The dashboard, messages and speech use this name or the model if blank.

Select **Dashboard and view**. All recipients need access to this view and the camera. The list refreshes when the form opens. The default is `/lovelace/0`.

If missing, choose **Enter a path manually…**. Enter only the path, such as `/dashboard-cameras/monitor`. Omit the server address and anything starting with `?` or `#`.

Tap a camera alert on Android or iPhone to open the standard player above that view. The microphone stays off until you start [talkback](talk.md). If HA cannot identify the device unambiguously, a regular event may arrive as plain text without speech or a camera link.

[Android and iPhone options](alerts-settings.md) · [Snapshots and buttons](alerts-settings.md#snapshots-and-actions)

## Delivery mode

Open **Ramili settings → Alerts → Recipients** and choose a mode. The same choice is available above the video on the **Monitor** card.

![Recipient selection](../../assets/en/recipients.png)

| Choice | Who receives automatic messages |
|---|---|
| Off | No phones. Tests and parent monitor alerts still work |
| Home only | Selected phones whose linked person has the HA state `home` |
| All | All selected phones regardless of location |
| Only … | One named phone regardless of location |

One mode applies across cameras and users. **Recipients** can narrow the list for an event. For example, if you select one phone for crying alerts, **All** still sends those alerts only to that phone. Home-only mode skips unlinked phones and unknown presence. A delayed tracker update may affect delivery.

For automations, check the exact mode in **Developer tools → States**. New installations use the server language for these values. The dashboard translates the labels for each user. Existing values stay in their original language.

Tap **Alerts → Who gets it?** and select an event and a camera. This checks delivery rules without sending anything. Open **More → Checks and tests → Who would receive an alert now?** for the detailed report. 🔊 marks speech on Android.

In the **Alerts** table, tap a phone’s column heading. Choose **Language and exceptions** to exclude events or speech. If the phone is available and its name is unique, its settings open directly. If a list appears, choose the phone.

Under **Modes**, choose **Pause alerts** to pause motion and sound for 15, 30 or 60 minutes. Use **Quiet hours** to set a shared schedule and repeat intervals. [How exceptions work](alerts-settings.md#exceptions-and-pauses)

## Voice on Android

1. Open **Ramili settings → Alerts** and choose an event.
2. Under **Android → Speech**, choose **Off**, **Media** or **Alarm**. Speech starts off. HA uses the phone’s current level for that audio stream without changing it.
3. Tap **Save**. Repeat for other events. For example, announce calls but use an ordinary notification for battery alerts.

**Alerts → Edit multiple events → Android speech** applies one stream to selected camera alerts and turns off speech for the other camera alerts. Saving that form replaces individual stream choices for camera alerts. Connection and climate speech rules stay separate.

> [!WARNING]
> **Alarm** may be audible in vibrate mode. Check with recipients before testing. Firmware, Do Not Disturb and text-to-speech settings affect playback.

Companion receives a separate [text-to-speech command](https://companion.home-assistant.io/docs/notifications/notifications-basic/#text-to-speech-notifications) for enabled events. For calls, HA sends speech first and the notification three seconds later. If HA rejects the speech command, it sends the message immediately. For other events the text comes first. The `alarm_stream` notification channel has separate sound settings.

### Speech language

In the **Alerts** table, tap the Android phone’s column heading and choose **Language and exceptions**. Check the selected phone and set **Speech language**. The default **Auto (HA server language)** follows the server. Choose **English** or **Russian** for that phone, even before enabling speech.

The selection applies to all spoken events and **Test voice**. Camera names remain as entered. The phone’s text-to-speech engine controls the voice and pronunciation. Check that the selected language is installed.

Written notifications use the HA server language. Cards follow each user’s interface language. Russian and its regional variants use Russian. Other languages use English.

## Test one phone

Leave **Alerts and calls** off if you wish. Tests bypass delivery mode, presence, event selection, exclusions and pauses. They leave settings unchanged and do not call the parent monitor.

1. Open **Ramili settings → More → Checks and tests**. Select **Test notification** for a message or **Test voice** for one spoken phrase on Android. The voice test uses the shared stream shown on the test screen, which may differ from an event’s stream. The notification test omits snapshots, buttons and speech.
2. Choose **one** saved phone. Under **Test case**, select a camera event to verify its link or **Plain text** to check delivery alone.
3. Check that a signal will not disturb anyone. Tests may sound in Silent mode. Tick the confirmation box and tap **Send test**.
4. Check the selected phone. HA can confirm it accepted the command. Verify sound and delivery on the phone and tap the event alert to test the camera link.

![Test a camera event on one phone](../../assets/en/test.png)

## Check a call

Select only your phone on the monitor card and enable **Call button**. When safe, press the physical camera button once. The parent monitor may ring. Check the camera name on the phone, then tap the alert to confirm the correct video opens. Restore your usual delivery mode.

## Low battery on VRC400

Under **Ramili settings → Alerts**, open and save each of these alerts to choose [separate recipients, channels and speech](alerts-settings.md#choose-an-event).

- **Low battery** uses the camera’s 10–50% threshold. Set an HA override under [Cameras → VRC400 → Connection and power](monitoring.md#connection-and-power). The fallback is 20% if both values are missing or invalid.
- **Critical battery · 10%** applies when the level drops to 10% or less. If both thresholds are crossed in one reading or set to 10%, only the critical rule applies. Disabling the critical alert suppresses the message in this case.

For an unplugged camera with a 20% threshold, a drop from 21% to 20% triggers the first event and 11% to 10% triggers the second. A drop from 21% to 9% triggers only the second event. Startup or unplugging at an already low charge does not trigger a message.

## Avoid duplicates

[Custom automations](notifications.md) run independently of built-in delivery. Under **Settings → Automations & scenes**, check for messages or speech to the same phones. Use one delivery method per event. If an automation handles an event, open it under **Alerts** and turn off **Send notifications**. Select **Off** on the dashboard if automations handle every event.

## Change the phone list

Reopen **More → Phones and owners**. Clear all phones and confirm to remove the selector. Select a phone again after a replacement or new Companion registration.

- Renaming or reordering phones keeps the delivery mode and speech settings. If you selected a single phone, it stays selected under its new name.
- Adding, removing or replacing a phone or changing its owner switches **delivery and speech off**. Check recipients and enable your delivery mode and spoken events again.
- Changing camera assignments requires selecting a delivery mode again.
- Changing events keeps the delivery mode. Review **Recipients** and **Android → Speech** for each event. A new phone may still be excluded from events that have a limited recipient list.

If a phone is missing from voice tests, check Android Companion registration and unique device names. Compare the [event log](alerts-settings.md#event-log) with [phone delivery checks](help.md#missing-notifications).
