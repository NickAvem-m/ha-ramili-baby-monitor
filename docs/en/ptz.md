# RV100 pan and tilt

**English** · [Русский](../ptz.md) · [All guides](../../README.md) · [Install](install.md) · [Camera controls](profiles.md) · [Dashboard](dashboard.md) · [Talkback](talk.md)

The **Ramili · Baby monitors** card supports directional buttons, joystick and swipes on RV100. VRC400 has no motor.

> [!WARNING]
> Check clearance and cable slack. Keep power accessible. A network failure or HA restart may prevent the stop command from reaching the camera. Avoid individual direction buttons on the Tuya Local device page. End talkback before moving the camera. During talkback Tuya Local and the PTZ stop button may be unavailable.

## Select the camera

1. [Connect the ONVIF video and Tuya Local speaker](install.md#match-video-and-speaker). [Add a card](dashboard.md#video-and-controls) or edit an existing one.
2. Choose **View → Monitor** and select the RV100 or **All cameras**. Save and leave edit mode.
3. Check for four arrows, **Stop** and **Swipes** under each RV100 video.

![Directional pad and stop button](../../assets/en/thin.png)

## Locate the stop button

Go to **Settings → Devices & services → Tuya Local** and open the same RV100 in a separate tab. Locate the PTZ stop button in case you need to stop the motor directly.

Ramili finds the four direction buttons, stop button and privacy switch on this device. Leave their default icons in place. The integration checks them before allowing movement.

## Check motor stop

Choose a time when movement is safe. End talkback. For the first check turn off privacy and tracking.

1. Press **Stop** below the video. The camera should remain still.
2. Briefly tap one arrow. Watch the physical camera and confirm that it stops after a single step.
3. **If it continues moving**, press **Stop**, then the stop button in Tuya Local if needed. If the camera does not respond, safely disconnect power. Resolve the cause before trying again.

## Joystick and swipes

- Tap an arrow for a step or hold to move farther. Release to stop. A single gesture lasts up to four seconds.
- Tap **Swipes**, then swipe horizontally or vertically on the picture or move the joystick. Use **Done** to return. The mode ends after 20 seconds of inactivity.
- A directional pad also appears in the standard camera window and fullscreen while the dashboard is loaded and the HA player is compatible. Tap the four-arrow button to expand a hidden pad.

![Joystick over the video](../../assets/en/swipes.png)

For a tap HA sends stop after 60 ms. During a hold the panel renews movement about every 450 ms. Release sends stop. If renewals cease, HA attempts to stop the motor 900 ms after the last hold command. Actual travel depends on the network and camera.

HA warns if both stop attempts fail. **Check the motor immediately.** Any phone with control permissions can use **Stop**.

## ONVIF presets

When the selected ONVIF video profile reports saved positions, the monitor shows numbered preset buttons. Check the camera and preset code in the confirmation dialog. Confirming sends `GotoPreset`.

You need camera control permission and privacy mode off. Refresh the dashboard if you disabled privacy after opening it. A motorized camera may report no presets.

## Troubleshooting

| Symptom | Check |
|---|---|
| No arrows | Select RV100 in **Monitor**. Check [video and speaker](install.md) and [all six controls](#locate-the-stop-button) on one device. Reload the page or reopen Companion |
| Permission denied | Check read and control permissions for the ONVIF entity, five buttons and privacy switch |
| Busy | Wait for movement on another device or end talkback and wait for Tuya Local to return |
| Movement unavailable | Confirm that controls are available and direction icons are `mdi:arrow-up`, `mdi:arrow-left`, `mdi:arrow-down` and `mdi:arrow-right` |
| Camera or joystick mismatch | Refresh after reassignment. Video, stop and privacy must match across controls |
| Stop or privacy warning | Check availability and the default icons `mdi:stop-circle-outline` and `mdi:incognito`. Stop may show `unknown` until first used |
| Privacy mode or unavailable video | Movement is blocked. Check privacy and the [ONVIF stream](start.md) |
| Script warning | Check `mdi:pan`, `restart` mode, five distinct buttons and privacy on one camera |

## Optional scripts

**Monitor** has built-in controls. If you supply a script, it handles all movement for that camera. To switch to built-in controls, wait until the motor stops, clear the script field, save and [check stop](#check-motor-stop).

For a custom dashboard open **Settings → Automations & scenes → Scripts → Create script**. Select matching entities from a single RV100 and keep the default icons.

| Task | Blueprint | Card |
|---|---|---|
| One step per tap | [Short step](../../custom_components/ramili_talk/bundled/en/blueprints/script/ramili/ptz_step.yaml) | [HA buttons](../../dashboard/ptz.yaml). Set the arrows to your script and the center button to the camera’s PTZ stop |
| Hold, joystick and swipes | [Joystick and swipes](../../custom_components/ramili_talk/bundled/en/blueprints/script/ramili/ptz_pad.yaml) | [Example section](../../dashboard/monitor.yaml). Replace sample IDs. Use the same script, camera, stop and privacy entities in `custom:ramili-ptz-controls` and `custom:ramili-ptz-overlay` |

On `custom:ramili-panel`, YAML fields `ptz_script` and `ptz_script_2` assign joystick scripts to `RV100` and `RV100_2` respectively. Other RV100 cameras on that card use built-in controls.
