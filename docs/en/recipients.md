# Choose phones and events

**English** · [Русский](../recipients.md) · [All guides](../../README.md) · [Install](install.md) · [Dashboard](dashboard.md) · [Appearance](#notification-appearance) · [Phone settings](alerts-settings.md) · [Speech](#voice-on-android) · [Tests](#test-one-phone) · [Custom actions](notifications.md)

After adding cameras, choose phones in Ramili Baby Monitor. The recipient selector appears above the video on the **Monitor** card.

## Connect phones

1. On each phone, sign in to the same server with [Home Assistant Companion](https://companion.home-assistant.io/docs/notifications/notifications-basic/) and allow notifications.
2. In HA open **Settings → Devices & services → Mobile App**. Check each phone has an enabled `notify` entity. Give each device a unique name in Companion.
3. For home-only delivery, open **Settings → People**. Link each person to their tracker and confirm that HA shows the correct presence. Skip this step if you do not need presence filtering.

## Select devices

End talkback or pairing. As an administrator open **Settings → Devices & services → Ramili Baby Monitor → Configure → Notifications → Phones and names**. Select the devices and choose **Continue**.

| Notifications | Phones and names |
|---|---|
| ![Notification options](../../assets/en/notifications.png) | ![Select Companion devices](../../assets/en/phones.png) |

For each phone set **Display name** to a unique short label of 1–32 characters. Under **Person for home-only delivery**, select the owner. Phones with **No presence check** are skipped in home-only mode.

On first setup, **Events** opens after the last phone. Choose at least one event for all cameras. To receive calls alone, select only **Call button**. Leave **Action** at **Save**, press **Continue** and [enable delivery on the dashboard](#delivery-mode).

| Phone and owner | Events |
|---|---|
| ![Name and presence](../../assets/en/owner.png) | ![Events for all cameras](../../assets/en/events.png) |

Change events later under **Notifications → Events** without re-entering the phones. Clearing an event also disables speech for that event.

> [!IMPORTANT]
> **Motion, Crying and Sound** on the camera card also control detection and alerts on the parent monitor. Changes sync in both directions. To silence one event on phones alone, clear it under **Notifications → Events**.

## Notification appearance

Under **Configure → Notifications → Notification appearance**, enter camera names. Use the pencil if **Camera names** appears. Use up to 40 letters, digits, spaces or hyphens. The dashboard, messages and speech use this name or the model if blank.

Select **Dashboard and view**. All recipients need access to this view and the camera. The list refreshes when the form opens. The default is `/lovelace/0`.

![Destination dashboard and view](../../assets/en/dashboard-picker.png)

If missing, choose **Enter a path manually…**. Enter only the path, such as `/dashboard-cameras/monitor`. Omit the server address and anything starting with `?` or `#`.

Tap a camera alert on Android or iPhone to open the standard player above that view. The microphone stays off until you start [talkback](talk.md). If HA cannot identify the device unambiguously, a regular event may arrive as plain text without speech or a camera link.

[Android and iPhone options](alerts-settings.md) · [Snapshots and buttons](alerts-settings.md#snapshots-and-actions)

## Delivery mode

Refresh the dashboard and open **Alerts and calls** above the video.

![Recipient selection](../../assets/en/recipients.png)

| Choice | Who receives automatic messages |
|---|---|
| Off | No phones. Tests and parent monitor alerts still work |
| Home only | Selected phones whose linked person has the HA state `home` |
| All | All selected phones regardless of location |
| Only … | One named phone regardless of location |

One mode applies across cameras and users. Home-only mode skips unlinked phones and unknown presence. A delayed tracker update may affect delivery.

For automations, check the exact mode in **Developer tools → States**. New installations use the server language for these values. The dashboard translates the labels for each user. Existing values stay in their original language.

Open **Configure → Checks and tests → Who would receive an alert now?** for a preview without sending anything. 🔊 marks speech on Android.

**Individual phone settings** can exclude events or speech, or pause motion and sound for 15, 30 or 60 minutes. **Quiet hours and repeats** sets a shared schedule and repeat intervals. [How exceptions work](alerts-settings.md#exceptions-and-pauses)

## Voice on Android

Open **Configure → Notifications → Voice on Android**. Speech starts off.

1. Under **Events to announce**, choose from the enabled events. For spoken calls and ordinary motion messages, select only **Call button**.
2. Set **Phone volume** to **Media** or **Alarm**. HA uses the phone’s current level for that audio stream without changing it.
3. Save. To turn speech off, clear all events to announce and save again.

> [!WARNING]
> **Alarm** may be audible in vibrate mode. Check with recipients before testing. Firmware, Do Not Disturb and text-to-speech settings affect playback.

Companion receives a separate [text-to-speech command](https://companion.home-assistant.io/docs/notifications/notifications-basic/#text-to-speech-notifications) for enabled events. For calls, HA sends speech first and the notification three seconds later. If HA rejects the speech command, it sends the message immediately. For other events the text comes first. The `alarm_stream` notification channel has separate sound settings.

### Speech language

Open **Configure → Notifications → Individual phone settings**, choose an Android phone and set **Speech language**. The default **Auto (HA server language)** follows the server. Choose **English** or **Russian** for that phone, even before enabling speech.

The selection applies to all five spoken event types and **Test voice**. Camera names remain as entered. The phone’s text-to-speech engine controls the voice and pronunciation. Check that the selected language is installed.

![Speech language and settings for one phone](../../assets/en/phone-settings.png)

Written notifications use the HA server language. Cards follow each user’s interface language. Russian and its regional variants use Russian. Other languages use English.

## Test one phone

Leave **Alerts and calls** off if you wish. Tests bypass delivery mode, presence, event selection, exclusions and pauses. They leave settings unchanged and do not call the parent monitor.

1. Open **Configure → Checks and tests**. Select **Test notification** for a message or **Test voice** for one spoken phrase on Android. The latter uses the selected audio stream and speech language even with spoken events off.
2. Choose **one** saved phone. Under **Test case**, select a camera event to verify its link or **Plain text** to check delivery alone.
3. Check that a signal will not disturb anyone. Tests may sound in Silent mode. Tick the confirmation box, choose **Action → Send test** and press **Continue**.
4. Check the selected phone. HA can confirm it accepted the command. Verify sound and delivery on the phone and tap the event alert to test the camera link.

![Test a camera event on one phone](../../assets/en/test.png)

## Check a call

Select only your phone on the monitor card and enable **Call button**. When safe, press the physical camera button once. The parent monitor may ring. Check the camera name on the phone, then tap the alert to confirm the correct video opens. Restore your usual delivery mode.

## Low battery on VRC400

Enable **Low battery on VRC400**. While unplugged, a drop through the camera’s 10–50% threshold triggers one alert. [Connection and power](monitoring.md#connection-and-power) lets you override the threshold in HA. The fallback is 20% if both values are missing or invalid. A second warning applies at 10%.

For a 20% threshold, a drop from 21% to 20% triggers a warning and 11% to 10% triggers another. A drop from 21% to 9% produces one message. Equal thresholds also produce one. Startup or unplugging at an already low charge does not trigger a message.

## Avoid duplicates

[Custom automations](notifications.md) run independently of built-in delivery. Under **Settings → Automations & scenes**, check for messages or speech to the same phones. Use one delivery method per event. Clear that event under **Notifications → Events** if an automation handles it. Select **Off** on the dashboard if automations handle every event.

## Change the phone list

Reopen **Notifications → Phones and names**. Clear all phones and confirm to remove the selector. Select a phone again after a replacement or new Companion registration.

- Adding, removing or renaming phones or changing owners switches **delivery and speech off**. Check recipients and enable your delivery mode and spoken events again.
- Changing camera assignments requires selecting a delivery mode again.
- Reordering phones or changing events keeps delivery mode. Select new spoken events in **Voice on Android**.

If a phone is missing from voice tests, check Android Companion registration and unique device names. Compare the [event log](alerts-settings.md#event-log) with [phone delivery checks](help.md#missing-notifications).
