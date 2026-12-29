# Ramili dashboard cards

**English** · [Русский](../dashboard.md) · [All guides](../../README.md) · [Install](install.md) · [Gallery](gallery.md) · [Recipients](recipients.md) · [Help](help.md)

The **Ramili · Baby monitors** card offers **Monitor** for video and controls and **Settings** for camera preferences and diagnostics. Place them together or on different dashboard views.

## Create a blank dashboard

Already have an editable dashboard? [Add a monitor card](#video-and-controls).

1. As an administrator, open **Settings → Dashboards → Add dashboard**.
2. Choose a blank dashboard and give it a name. If asked for a path, enter an unused name containing a hyphen, such as `dashboard-ramili`.
3. Enable the sidebar entry, save and open the dashboard. On a Sections view, add a section if needed.

## Video and controls

1. Select **Edit → Add card** and search for **Ramili · Baby monitors**.
2. Choose **View → Monitor** and select one camera or **All cameras**.
3. Save, leave edit mode and verify the picture.

![Choose a view and camera](../../assets/en/editor.png)

| Task | Control |
|---|---|
| Sound, fullscreen and [PiP on Android](pip.md) | Tap the video |
| Move an RV100 | Directional pad and **Swipes** under the video. [Check motor stop](ptz.md#check-motor-stop) before use |
| Speak through the camera | Open **Talk and lullabies** and [link Smart Life](talk.md) |
| Set a lullaby duration | Under **Talk and lullabies → Play**, set **Timer** before playback for every start or during playback for [this session only](monitoring.md#sleep-timers) |
| Choose who receives alerts | [Add phones](recipients.md) to show **Alerts and calls** above the video. This choice applies to every camera |
| Change detection | **Sound**, **Crying** and **Motion** also change alerts on the parent monitor. Changes on that monitor appear in HA |

![Choosing the timer before playback](../../assets/en/timer-start.png)

Choose **Alerts and calls → Off** to pause built-in phone alerts. Removing the card leaves delivery active. If you change the view path, [select it again](recipients.md#notification-appearance).

## Camera settings

Add another **Ramili · Baby monitors** card with **View → Settings**. Select the camera and save.

Choose the melody, volume, night light color, night vision and detection sensitivity. The timer sits under the lullaby switch. Check the memory card status, RV100 tracking and VRC400 battery, external power and low battery threshold.

![Camera settings and diagnostics](../../assets/en/settings.png)

Administrators can set [Talkback volume](talk.md#talkback-volume) below each camera’s volume slider. Enable **Temperature and humidity graphs** in the editor for [24 hours of sensor history](monitoring.md#temperature-and-humidity).

## Ramili settings

Sign in as an administrator. Finish talkback and Smart Life pairing and wait for the motor to stop. Tap **Ramili settings** at the bottom of the **Settings** card. The window covers all cameras even on a single-camera card.

![Ramili settings menu](../../assets/en/settings-window.png)

| Task | Section |
|---|---|
| Check connection, power, temperature or humidity and set the night light and lullaby timers | [Cameras and timers](monitoring.md) → choose a camera |
| Link Smart Life, check audio or set a minimum speaker level | [Talkback](talk.md) → expand the camera’s controls |
| Add phones, name cameras, configure an event or pause alerts | [Notifications](alerts-settings.md) |
| Check camera connections, preview recipients or test a single phone | [Checks and tests](recipients.md#test-one-phone) |
| See which camera reported an event and when | [Event log](alerts-settings.md#event-log) |
| Add, replace or remove a camera | [Camera assignments](extra-cameras.md) |

Use **Back** for the previous step or **All settings** for this menu. Tap **Save** to apply a form. Talkback volume saves immediately. Camera assignments take effect when you choose **Save list**.

The **Event log** button next to **Ramili settings** shows events for the cameras on the card. The log inside the settings window covers all cameras.

The standard menu is available under **Settings → Devices & services → Ramili Baby Monitor → Configure**. To review a single alert, open **Notifications → By event**. Both interfaces share the same settings. After saving in one, reopen the section in the other.

## Edit a card

Turn off **Show live video** in the monitor editor to display still images when available. Tap a still to open live video. Server-side stream preloading has a separate setting.

[Add or replace cameras](extra-cameras.md) in the integration and refresh the dashboard. If controls are missing, [check Tuya Local entities and user permissions](help.md).

## YAML examples

Choose **Edit → Add card → Manual**. This monitor card shows all connected cameras.

```yaml
type: custom:ramili-panel
view: monitor
```

| Option | Value |
|---|---|
| `view` | `monitor` for video or `settings` for camera settings |
| `model` | [Camera identifier](extra-cameras.md#one-card-per-camera), such as `VRC400_2`. Omit for all cameras |
| `climate_graphs: true` | Show 24-hour graphs in `settings` |
| `live: false` | Use HA `auto` mode in `monitor` |

### Separate timer card

The monitor and [talkback](talk.md#standalone-card) cards include a timer. For a separate timer use your camera identifier, ONVIF entity and Tuya Local lullaby switch.

```yaml
type: custom:ramili-lullaby-timer
model: RV100
camera: camera.nursery
entity: switch.nursery_lullaby
```

The timer schedules shutoff. Use the lullaby switch to start music.

### Separate volume and event log cards

The **Settings** view includes both administrator controls. For a custom layout, add each YAML block as a separate card. Replace `model` and `camera` with the appropriate identifier and ONVIF entity.

```yaml
type: custom:ramili-talk-volume
model: RV100
camera: camera.nursery
```

Add this card once to show **Ramili settings** and **Event log** for all cameras.

```yaml
type: custom:ramili-event-log
```

To show a single camera in the log, add the same `model` and `camera` fields as in the volume example.
