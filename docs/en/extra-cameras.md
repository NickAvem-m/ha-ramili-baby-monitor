# Add, replace or remove cameras

**English** · [Русский](../extra-cameras.md) · [All guides](../../README.md) · [Install](install.md) · [Dashboard](dashboard.md) · [Talkback](talk.md) · [Pan and tilt](ptz.md) · [Alerts](recipients.md)

Each RV100 or VRC400 needs its own [ONVIF](start.md) and [Tuya Local](profiles.md) connections. Use the same IPv4 address in both.

## Add another camera

1. End any call or Smart Life pairing and wait for the motor to stop.
2. At the bottom of the **Settings** card, tap **[Ramili settings](dashboard.md#ramili-settings) → Cameras → Camera assignments → Add another camera**. Without a card, open **Settings → Devices & services → Ramili Baby Monitor → ⋮ → Reconfigure** and choose the same action.
3. Under **Camera and speaker**, check the model, video and volume. A single matching pair is preselected.
4. If needed, select **Choose manually**. When no pair matches, **Model**, **ONVIF camera** and **Tuya Local speaker volume** appear immediately. Use all three from the same device. The speaker range is 1–10. VRC400 has another number for low battery.
5. In the Ramili window, tap **Apply to list**. Repeat for each additional camera, then choose **Save list**.

![Available camera and speaker pairs](../../assets/en/add-camera.png)

Under **Ramili settings → More → Checks and tests**, check ONVIF, Tuya Local and the Smart Life link for [talkback](talk.md). Refresh the dashboard and match each video to the correct room. On RV100 [check motor stop](ptz.md#check-motor-stop).

Changing assignments **turns phone delivery off**. Check **Ramili settings → Cameras → Names and view** for camera names, then select a [delivery mode](recipients.md#delivery-mode) again.

## One card per camera

Choose the camera in the **Ramili · Baby monitors** card editor. Add cards to separate views as needed.

For `custom:ramili-panel` and `custom:ramili-talk` YAML, use the identifier from the camera list. Each model has its own numbering. Removing a camera preserves other numbers.

| Model | Example identifiers |
|---|---|
| RV100 | `RV100`, `RV100_2`, `RV100_3` |
| VRC400 | `VRC400`, `VRC400_2`, `VRC400_3` |

For the second portable camera use this card.

```yaml
type: custom:ramili-panel
view: monitor
model: VRC400_2
```

## Replace or remove

Under **Ramili settings → Cameras → Camera assignments**, choose **Edit assignment** or **Remove from list** and select the camera. For a replacement, choose the new pair and tap **Apply to list**. For removal, confirm **Remove from list**. Tap **Save list** to finish. Its ONVIF and Tuya Local entries remain available.

Keep at least one camera. To replace your only camera with a different model, add the new one first. Dismiss old phone notifications before reusing a camera number. They could open the replacement camera. Verify video, Smart Life pairing and delivery mode.
