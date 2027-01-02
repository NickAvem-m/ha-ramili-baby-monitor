# Monitoring and timers

**English** · [Русский](../monitoring.md) · [All guides](../../README.md) · [Install](install.md) · [Dashboard](dashboard.md) · [Phone alerts](recipients.md)

Open **[Ramili settings](dashboard.md#ramili-settings)**. Under **Cameras**, tap a camera. Below the cards, choose **Connection and power**, **Climate** or **Timers**. Save your changes. Each camera has independent settings. Checks and timers are off by default.

In the built-in HA form, open **Ramili Baby Monitor → Configure → Cameras and timers**.

For alerts, [add phones and select a delivery mode](recipients.md). Under **Alerts**, open **Connection** or **Climate**. Each group has separate [recipients, channel and speech settings](alerts-settings.md#choose-an-event). Speech starts off for both. Only cameras with the relevant checks enabled generate events. Timers also work without phones.

## Connection and power

Open **Connection and power**. HA checks video and controls separately using the ONVIF camera entity and the Tuya Local speaker volume entity. ONVIF can take time to report a disconnection. This check does not open the video stream or detect frozen images. The delay for both loss and recovery is 15 seconds to 30 minutes, with a default of two minutes.

**Baby monitors · camera name** is the title of a connection alert. If both video and controls are unavailable, HA sends one alert per selected phone. If only one is unavailable, the alert identifies which one. Restarting HA does not repeat the same outage alert on that phone.

If the VRC400 reported 0% while unplugged shortly before controls went offline, HA sends a single alert that the battery may have run out.

Connection and room checks pause during the first minute after startup, in privacy mode and during talkback. HA allows reconnection time after talkback.

On the VRC400, turn on **Monitor external power** to report a sustained disconnection and recovery with the same delay. Monitoring starts once HA sees the camera on external power. An unplugged start or missing Tuya data alone does not trigger an alert.

For battery alerts, enable **Alerts → Low battery** and configure the [10% alert](recipients.md#low-battery-on-vrc400) separately. Set a threshold of 10–50% or leave the field blank for the camera threshold. HA only alerts on a downward crossing while unplugged. If a reading crosses both levels, only the critical rule applies. The device setting stays unchanged.

![Connection and power settings](../../assets/en/power.png)

### If video stops

Ramili checks the connection and the first frames in the background. A message appears only if there is a problem. If new frames stop arriving, Ramili covers the picture with a warning within a few seconds. Video returns automatically once the stream and playback resume. The time shown is when Ramili detected the interruption. The VRC400 battery warning requires a confirmed 0% reading on battery power shortly before the connection was lost.

This applies to Ramili cards, the camera dialog and the in-app mini player. A video-only browser picture-in-picture window may close. While the warning is visible, check on the child in person or use another working monitor.

The check uses the existing stream and playback counters. You can leave preloading and periodic snapshots off. If the camera keeps sending the same picture with advancing timestamps, this check may miss the problem.

### Frame checks

**Check frames once a minute** requests a still image even when the dashboard is closed. Leave it off on a battery-powered VRC400 to conserve power. Three identical images in a row suggest a frozen picture. Three consecutive failures mean HA could not check the video. A change between consecutive images indicates recovery. The check pauses during talkback, in privacy mode or if camera controls are unavailable.

The integration compares complete image files and keeps no snapshot archive. A still scene can produce identical files. A changing timestamp can hide a frozen picture. Check live video yourself if you receive an alert. See the [event log](alerts-settings.md#event-log) for recent results.

## Temperature and humidity

Enable each check separately. Choose a registered HA sensor or leave the field blank to use the camera. If the selected sensor stops reporting valid values, the pending delay resets and HA waits for that sensor. Temperature limits range from −40 to 60 °C and must be at least 2 °C apart. Humidity limits range from 0 to 100% and must be at least six percentage points apart. Both the alert and recovery require a sustained reading for the selected delay of 1–120 minutes.

For example, with limits of 18–26 °C and a five-minute delay, HA reports a reading above 26 °C after five minutes. It reports recovery after five more minutes within 18–25 °C. Recovery requires a margin of 1 °C or three percentage points of humidity from the crossed limit.

For 24-hour graphs, open the **Ramili · Baby monitors** card editor, choose **View → Settings** and enable **Temperature and humidity graphs**. Each graph uses the selected HA sensor when available, otherwise the camera sensor. HA must record the sensor history.

![Climate limits and sensor selection](../../assets/en/climate.png)

## Sleep timers

**Before playback.** Expand **Talk and lullabies** below the camera video. Find **Timer** just below **Play** or under the lullaby switch on the settings card.

1. Choose **15 min**, **30 min**, **60 min** or **Custom**. For a custom duration, enter 1–720 minutes and tap **Set timer**. The duration applies to all users each time a lullaby starts on this camera. Choose **No timer** to disable automatic shutoff.
2. Tap **Play** to start playback and the countdown.

![Selecting a duration before playback](../../assets/en/timer-start.png)

**During playback.** An active timer shows the time remaining. Choose 1–180 minutes to start a new countdown from now. **Cancel** clears the countdown and keeps the music playing. Both changes apply only to the current session.

![One-off timer with a countdown](../../assets/en/timer.png)

**Integration settings.** Under **Cameras**, select a camera and tap **Timers**. The lullaby duration here is the same setting you change on the dashboard before playback.

Set the night light and lullaby durations independently from 1 to 720 minutes. Zero disables a timer. For example, you can set the same camera to turn off its night light after 30 minutes and stop its lullaby after 15 minutes.

An automatic countdown starts when HA sees the device switch from off to on. Switching off manually, entering privacy mode or losing the controlled entity cancels the countdown. Changing an automatic duration cancels the corresponding active automatic countdown. Talkback defers commands. HA checks the deadline about every five seconds.

![Night light and lullaby timers](../../assets/en/timers.png)

### After a restart

One-off and automatic timers keep their original deadline across HA restarts and integration reloads. HA waits up to two minutes for the same device to report that the light or music is still on. If the deadline passed during the restart, HA can turn it off up to five minutes late. Older deadlines are discarded. Recovery never starts playback or turns on the light.
