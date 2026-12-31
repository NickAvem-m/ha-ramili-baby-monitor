# Checks after installation

**English** · [Русский](../testing.md) · [All guides](../../README.md) · [Install](install.md) · [Troubleshooting](help.md) · [Safety](../../SECURITY.en.md)

Check each camera separately. Keep another way to monitor your child. Before using sound or the call button, make sure the signal will not disturb anyone.

## Cameras and cards

| Check | Expected result |
|---|---|
| Open **Ramili Baby Monitor → Configure → Checks and tests** | ONVIF, Tuya Local and Profile show checks. Smart Life shows a check if paired. Verify live video and talkback separately |
| At the bottom of the **Settings** card, open **[Ramili settings](dashboard.md#ramili-settings) → Alerts**, tap **Motion** and compare the [selected buttons](alerts-settings.md#snapshots-and-actions) to **Preview** | The preview shows the button choices for each selected camera without sending an alert |
| Under **Cameras**, select a camera and tap **Timers** | The timer page opens directly with the camera name or model in the title |
| Inspect **⋮ → Reconfigure → Edit assignment** and close without saving | The video and speaker refer to the same camera |
| [Open and close the video](start.md) twice | Frames update both times |
| The next time the camera reconnects, compare **Monitor** and [your cards](dashboard.md#automatic-video-selection) | After a verified source change the cards show the same room. Confirm that frames update. There is no need to drain the battery for this check |
| [Open the Settings card](dashboard.md#camera-settings) | Temperature, humidity, night light and music controls appear. VRC400 power status matches its cable |
| With music off, compare **Talk and lullabies → Timer** with **Cameras → selected camera → Timers** | Both show the same [duration](monitoring.md#sleep-timers) without starting playback |
| Change one detection switch, then restore it | The change reaches the parent monitor. Changes there also appear in HA |
| Compare the card names with **Cameras → Names and view** | Cards show the saved names. A blank name uses the model |
| As an administrator, choose **Talkback volume** below speaker volume | The saved selection survives a refresh. Volume stays unchanged until a call |
| Enable graphs on the Settings card | The last 24 hours appear where history exists |
| While music plays, set 15 minutes then tap **Cancel** | The countdown disappears and playback continues |

## Phones

| Check | Expected result |
|---|---|
| Inspect **Alerts and calls** | One entry per phone and an option for all selected phones |
| Check home-only delivery | HA shows correct presence under **People** and the intended owner is linked to each phone |
| Choose an event and camera under **Alerts → Who gets it?** | Each phone shows a delivery estimate. No alerts are sent |
| Open **More → Checks and tests → Who would receive an alert now?** | Recipients and speech match the selected events. This sends nothing |
| Under **Ramili settings → More → Checks and tests → Test notification**, tap **Overview** | The main screen opens without sending the test |
| [Send one agreed test](recipients.md#test-one-phone) | Only the chosen phone receives it, even with automatic delivery off |
| With permission, [test speech on Android](recipients.md#speech-language) | The phone speaks in the chosen language. Alarm volume may be audible on vibrate. Written messages follow the server language |
| [Choose one phone](recipients.md) and press the physical call button | One alert names the right camera. If speech is enabled HA sends speech first. Ending the call produces no second alert |
| On Android or iPhone, tap the call alert | The camera opens over the [selected dashboard](recipients.md#notification-appearance). The microphone stays off. For a test with a link, choose a camera event instead of plain text |
| As an administrator, open **Event log** at the bottom of **Settings** | The log shows recent events for the displayed cameras, up to 50 since startup. Check actual delivery on the phone |
| At the next discharge, compare VRC400 warnings with [the thresholds](recipients.md#low-battery-on-vrc400) | Each threshold has independent recipients and speech. Crossing both levels in the same reading uses only the critical rule |

Restore your usual delivery mode and [check for duplicates](recipients.md#avoid-duplicates). With [automation blueprints](notifications.md), compare the event, automation trace and message on the phone.

## Movement, talkback and PiP

| Check | Expected result |
|---|---|
| Open **Monitor → All cameras** | Each RV100 has one directional pad and **Swipes**. VRC400 has no arrows |
| [Test Stop before tapping an RV100 arrow](ptz.md#check-motor-stop) | Only the intended camera moves briefly. Keep the Tuya Local PTZ stop button accessible. **If movement continues, stop it immediately and end the test** |
| [Try talkback](talk.md) away from a sleeping child | Speech reaches the intended camera. Minimum 0 leaves volume unchanged. After the call the microphone indicator goes off. Check the original volume and resumed Tuya Local updates |
| [Tap PiP](pip.md), return to the player and hold PiP | On compatible devices a short tap opens system PiP. Holding opens the in-app player |

## After a Tuya Local update

Check the Ramili entry is enabled and cameras remain assigned. Inspect HA notifications and sensor readings. Profile warnings appear only in HA. [Check recovery](help.md#tuya-local-updates) if readings disappear or a warning appears.

[Developer tests](../../CONTRIBUTING.en.md#project-checks) · [Report an issue](../../CONTRIBUTING.en.md)
