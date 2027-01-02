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

![Ramili settings overview](../../assets/en/settings-window.png)

Tap an **event name** to choose recipients, sound and other settings. Tap **Save** to apply your changes.

To change one alert on one phone, tap the **icon under the phone name**. Choosing a mode saves it immediately. **No speech** keeps the notification and uses the phone’s sound settings. **Off** disables that event on the phone. An orange dot marks an alert that would currently be skipped. Tap **Who gets it?** to see why without sending a message.

Under **Cameras**, tap a camera card. A check mark identifies the selected camera. Its shortcuts appear below the cards.

| What to change | Shortcut |
|---|---|
| Night light and lullaby shutoff times | [Timers](monitoring.md#sleep-timers) |
| Temperature and humidity sensors and limits | [Climate](monitoring.md#temperature-and-humidity) |
| Video, connection and power checks | [Connection and power](monitoring.md#connection-and-power) |

Tap **Names and view** to edit [camera names and the destination view](recipients.md#notification-appearance).

If there are no phones yet, tap **Alerts → Add a phone**. After you save the first phone, the event table, **Who gets it?** and **Edit multiple events** appear.

Under **Alerts**, tap **Call**, **Crying**, **Motion** or **Sound**. Choose [snapshots and buttons](alerts-settings.md#snapshots-and-actions) for each camera on that event screen.

| Task | Where to find it on the overview |
|---|---|
| Set shared events, Android channels, iPhone sounds and priorities or speech | [Alerts → Edit multiple events](alerts-settings.md) |
| Set exclusions or speech language for one phone | **Alerts** → tap the phone’s column heading → [Language and exceptions](recipients.md#speech-language) |
| Pause alerts or set a schedule | **Modes** → [Pause alerts or Quiet hours](alerts-settings.md#exceptions-and-pauses) |
| Add, replace or remove a camera | [Cameras → Camera assignments](extra-cameras.md) |
| Link Smart Life, check audio or set a minimum speaker level | [More → Talkback and volume](talk.md) |
| Add phones or assign owners | [More → Phones and owners](recipients.md) |
| Check camera connections, preview recipients or test a single phone | [More → Checks and tests](recipients.md#test-one-phone) |
| See which camera reported an event and when | [More → Event log](alerts-settings.md#event-log) |

Use **Back** for the previous step, **Overview** for the main screen and **×** to close the window. Tap **Save** to apply a form. Talkback volume saves immediately. Camera assignments take effect when you choose **Save list**.

The **Event log** button next to **Ramili settings** shows events for the cameras on the card. The log inside the settings window covers all cameras.

If the overview is unavailable, use the built-in HA form under **Settings → Devices & services → Ramili Baby Monitor → Configure**. To review a single alert, open **Notifications → By event**. Both interfaces share the same settings. After saving in one, reopen the section in the other.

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

### Automatic video selection

After a camera reconnects, HA may show a second video entity. **Monitor** automatically selects the new entity when it can uniquely match the camera’s serial number and selected video profile on the same ONVIF connection. No setup or deletion of the old entity is needed. Ramili does not create another camera or poll the camera to find the source.

**Keep both records for the same profile enabled.** Even with a fixed IP, the camera can report a different network interface address (MAC) through ONVIF. Home Assistant may then use the other record for the same video. An unavailable record may be needed next time. You can leave additional video profiles and preloading off.

If the card says video is disabled, open **Settings → System → Repairs** as an administrator. Check the camera model and number before confirming. Enabling the entire device can also restore its controls. If you see only instructions, check the original assignment and disabled records under **Settings → Devices & services → ONVIF**. Then verify the room and make sure frames are updating.

**If you built your own card**, check its YAML. A card with a fixed ID like `camera.nursery` keeps using that ID. To follow Ramili’s selection, place the card’s configuration under `card`, enter the [camera identifier](extra-cameras.md#one-card-per-camera) in `model` and replace the camera entity ID with `'@ramili_camera'`.

```yaml
type: custom:ramili-video-source
model: VRC400
card:
  type: picture-entity
  entity: '@ramili_camera'
  camera_view: auto
```

Keep the quotes. The placeholder must fill the entire field. For a separate timer card, replace the value of `camera` and keep the lullaby switch in `entity`.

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
