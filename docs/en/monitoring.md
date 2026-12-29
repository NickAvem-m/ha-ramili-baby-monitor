# Monitoring and timers

**English** · [Русский](../monitoring.md) · [All guides](../../README.md) · [Install](install.md) · [Dashboard](dashboard.md) · [Phone alerts](recipients.md)

Open **[Ramili settings](dashboard.md#ramili-settings) → Cameras and timers**. Choose a camera if prompted, then open a section and save. Each camera has independent settings. Checks and timers are off by default.

For alerts, [add phones and select a delivery mode](recipients.md). In **Notifications**, open **Connection, video and power** or **Temperature and humidity**. Each group has separate [recipients, channel and speech settings](alerts-settings.md#choose-an-event). Speech starts off for both. Only cameras with the relevant checks enabled generate events. Timers also work without phones.

## Connection and power

Open **Connection and power**. HA monitors the ONVIF camera entity and Tuya Local speaker volume separately. It checks HA availability without opening a stream. A frozen picture can go undetected. Both loss and recovery must last for the selected delay, from 15 seconds to 30 minutes. The default is two minutes. Connection and room checks pause during the first minute after startup, in privacy mode and during talkback. HA allows reconnection time after talkback.

On the VRC400, turn on **Monitor external power** to report a sustained disconnection and recovery with the same delay. Monitoring starts once HA sees the camera on external power. An unplugged start or missing Tuya data alone does not trigger an alert.

For battery alerts, enable **Notifications → Low battery** and configure the [10% alert](recipients.md#low-battery-on-vrc400) separately. Set a threshold of 10–50% or leave the field blank for the camera threshold. HA only alerts on a downward crossing while unplugged. If a reading crosses both levels, only the critical rule applies. The device setting stays unchanged.

![Connection and power settings](../../assets/en/power.png)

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

**Integration settings.** Under **Cameras and timers**, open **Lullaby and night light timers**. The lullaby duration here is the same setting you change on the dashboard before playback.

Set the night light and lullaby durations independently from 1 to 720 minutes. Zero disables a timer. The night light fade lasts up to 60 minutes and must fit within the timer. A 30-minute timer with a five-minute fade starts dimming after 25 minutes. Dimming needs a steady light and a reported brightness. Adjusting brightness during the fade stops dimming but keeps the switch-off time. The camera may remember the reduced brightness.

An automatic countdown starts when HA sees the device switch from off to on. Switching off manually, entering privacy mode or losing the controlled entity cancels the countdown. Changing an automatic duration cancels the corresponding active automatic countdown. Talkback defers commands. HA checks the deadline about every five seconds.

![Automatic shutoff and dimming](../../assets/en/timers.png)

### After a restart

One-off and automatic timers keep their original deadline across HA restarts and integration reloads. HA waits up to two minutes for the same device to report that the light or music is still on. If the deadline passed during the restart, HA can turn it off up to five minutes late. Older deadlines are discarded. Recovery never starts playback, turns on the light or resumes dimming.
