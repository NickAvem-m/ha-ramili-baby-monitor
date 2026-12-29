# Ramili in Home Assistant

**English** · [Русский](../gallery.md) · [All guides](../../README.md) · [Install](install.md) · [Dashboard](dashboard.md) · [Talkback](talk.md) · [Phone alerts](recipients.md)

The examples use RV100 and VRC400, demo readings and [CC0 photographs](../../THIRD_PARTY_NOTICES.en.md#photos-and-interface) in place of camera video.

## 1. Camera settings

The **Settings** card groups lullabies, night light, night vision, status LED, timestamp, detection and diagnostics by camera. Set the column names under [Notification appearance](recipients.md#notification-appearance).

![Settings for both cameras](../../assets/en/settings.png)

## 2. Night light and lullaby

Choose a melody and repeat mode. The color slider shows the current hue. Effects depend on firmware.

![Night light and music on](../../assets/en/light.png)

## 3. RV100 detection

**Motion**, **Crying** and **Sound** update alerts on the parent monitor. Changes made on the parent monitor also appear in HA once the camera responds.

![RV100 detection settings](../../assets/en/detection.png)

## 4. VRC400 power and diagnostics

Check charge, external power and the [low battery threshold](recipients.md#low-battery-on-vrc400). Both models show ONVIF and memory card status.

![VRC400 battery and power readings](../../assets/en/battery.png)

## 5. Two streams on the dashboard

The card shows video, temperature and humidity, VRC400 charge and [RV100 controls](ptz.md). Tap video to open the player.

![Two camera streams](../../assets/en/monitor.png)

## 6. Select phones

Go to **Ramili Baby Monitor → Configure → Notifications → Phones and names**. Select devices registered in Home Assistant Companion.

| Notifications | Phones and names |
|---|---|
| ![Notification menu](../../assets/en/notifications.png) | ![Select phones](../../assets/en/phones.png) |

## 7. Names and events

Name each phone and link the owner for home-only delivery. On first setup, choose events after naming the phones. To edit one event, open **Ramili settings → Notifications** and select [the event](#24-phone-notifications).

| Owner and display name | Events |
|---|---|
| ![Link the phone to a person](../../assets/en/owner.png) | ![Call, motion, crying, sound and low battery](../../assets/en/events.png) |

## 8. Recipients

Above the video, choose all selected phones, those whose owners are home, one named phone or off. The selector leaves parent monitor settings unchanged. [Phone tests](recipients.md#test-one-phone) remain available even with automatic delivery off.

![Choosing recipients](../../assets/en/recipients.png)

## 9. RV100 landscape fullscreen

The directional pad sits to the right. The red square stops the camera motor. The microphone below the pad controls talkback.

![Landscape player](../../assets/en/large-player.jpg)

## 10. Standard player

The directional pad and microphone appear below the picture. Sound, PiP and fullscreen are available in the player.

![Camera dialog](../../assets/en/dialog.jpg)

## 11. Portrait fullscreen

The directional pad moves below the video. On supported devices, end talkback, reset zoom and swipe down to return to the standard player.

![Portrait player](../../assets/en/portrait-player.jpg)

## 12. Collapsed pad

The corner arrow hides the directional pad. Tap the four-arrow button to restore it. The microphone remains accessible.

![Collapsed directional pad](../../assets/en/folded.jpg)

## 13. VRC400 fullscreen

The portable camera has microphone, sound and PiP controls. Directional arrows appear only on the motorized model.

![VRC400 player](../../assets/en/portable.jpg)

## 14. Joystick

Choose **Swipes** for an on-screen joystick. Tap **Done** to return. The mode ends automatically after 20 seconds of inactivity.

![RV100 joystick](../../assets/en/swipes.png)

## 15. RV100 controls

Tap an arrow to step or hold to move farther. Wait for the motor to stop before starting talkback. Tuya Local controls may pause during a call.

![Directional pad and controls](../../assets/en/thin.png)

## 16. Two videos in one view

Hold **PiP** to open the in-app mini-player shown here. Drag to move and pinch to resize. A short tap requests [system PiP on Android](pip.md).

![Movable mini-player](../../assets/en/mini-player.jpg)

## 17. Talk and lullabies

One menu contains talkback, melody, repeat mode, volume and the [sleep timer](#25-monitoring-and-timers).

![Talk and lullabies](../../assets/en/talk.png)

## 18. Active talkback

The red **Stop** button replaces **Talk**. Lullaby controls are unavailable during a call.

![Active call](../../assets/en/active.png)

## 19. Talking in fullscreen

Wait for **Speak now**. The lower red button ends the call. The red square in the directional pad stops movement.

![Fullscreen talkback](../../assets/en/speaking.jpg)

## 20. Speaker volume and latency

Administrators set [Talkback volume](talk.md#talkback-volume) under the regular volume control. The default minimum is 7 out of 10. Zero leaves volume unchanged. The latency check uses the phone microphone and camera speaker.

| Talkback volume | Audio and latency |
|---|---|
| ![Minimum during calls](../../assets/en/volume.png) | ![Audio settings](../../assets/en/audio.png) |

## 21. Prepare the cameras

[Confirm the Tuya Local profiles and blueprints](install.md). Choose the camera’s ONVIF video and Tuya Local speaker under **Camera and speaker**.

![Prepare cameras](../../assets/en/prepare.png)

![Camera and speaker](../../assets/en/add-camera.png)

## 22. Pair Smart Life

Choose the account region and select [Link to Smart Life](talk.md#link-to-smart-life).

![Link talkback](../../assets/en/enroll.png)

## 23. Checks and tests

At the bottom of the **Settings** card, tap **[Ramili settings](dashboard.md#ramili-settings) → Checks and tests**. Use **Back** for the previous step and **All settings** for the menu.

![Camera, talkback, alert and test settings](../../assets/en/settings-window.png)

Open **Ramili Baby Monitor → Configure → Checks and tests** to inspect ONVIF, Tuya Local, camera profiles and Smart Life pairing. Opening the page leaves video and phone tests idle.

| Integration settings | Checks and tests |
|---|---|
| ![Settings menu](../../assets/en/options.png) | ![Connection checks](../../assets/en/setup-check.png) |

## 24. Phone notifications

Under **Ramili settings → Notifications**, [select an event](alerts-settings.md#choose-an-event) and its recipients. Tap **Preview** to check the draft without sending anything.

| Events | VRC400 low battery |
|---|---|
| ![Select an event](../../assets/en/alert-events.png) | ![Low battery options](../../assets/en/battery-alert.png) |

Set [sounds and priorities per event](alerts-settings.md), [snapshots and buttons per camera](alerts-settings.md#snapshots-and-actions) and [speech language per Android phone](recipients.md#speech-language).

![Individual phone settings](../../assets/en/phone-settings.png)

| Android | iPhone |
|---|---|
| ![Android channels](../../assets/en/channels.png) | ![iPhone sounds and priorities](../../assets/en/ios.png) |

| Quiet hours and repeats | Test one phone |
|---|---|
| ![Motion and sound intervals](../../assets/en/quiet.png) | ![Notification test](../../assets/en/test.png) |

| Snapshots and buttons | Recipient preview |
|---|---|
| ![Optional snapshot and actions](../../assets/en/attachments.png) | ![Who would receive an alert now](../../assets/en/routing.png) |

## 25. Monitoring and timers

[Each camera](monitoring.md) has its own video, control and power checks, room sensors and timers. Set the usual lullaby duration before starting music. During playback, change or cancel only the current countdown.

| Before starting | During playback |
|---|---|
| ![Choose a duration](../../assets/en/timer-start.png) | ![Remaining time and cancellation](../../assets/en/timer.png) |

| Connection and power | Temperature and humidity | Timers |
|---|---|---|
| ![Availability checks](../../assets/en/power.png) | ![Choose sensors](../../assets/en/climate.png) | ![Automatic shutoff](../../assets/en/timers.png) |

## 26. Event log

Administrators can open **Event log** at the bottom of the **Settings** card. It shows the time, camera and event for cameras on this card. HA keeps up to 50 events since startup. [Verify delivery separately](recipients.md#test-one-phone).

![Events by camera](../../assets/en/journal.png)

[Verify motor stop](ptz.md#check-motor-stop) · [Check the setup](testing.md) · [Overview](../../README.md)
