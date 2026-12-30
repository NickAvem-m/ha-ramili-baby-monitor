# Talk through a camera

**English** · [Русский](../talk.md) · [All guides](../../README.md) · [Install](install.md) · [Dashboard](dashboard.md) · [Phone alerts](recipients.md) · [Help](help.md)

Talkback sends your microphone audio to the selected camera’s speaker. Use the video player to hear the room. Pressing the camera’s physical button triggers a [call event](recipients.md#check-a-call) and leaves the phone microphone off.

## Before the first call

- [Set up Ramili](install.md) and add a monitor card. Check the ONVIF video and [Tuya Local speaker](profiles.md) for each camera. Use matching IPv4 addresses and Tuya protocol **3.5**.
- Connect the phone or computer to the local network with direct camera access. Open HA over **HTTPS** for microphone access.
- Check that all selected cameras appear under one Smart Life account. You need internet access to sign in.

## Link to Smart Life

1. On a computer, sign in to HA as an administrator. Under **[Ramili settings](dashboard.md#ramili-settings) → More → Talkback and volume**, expand the camera’s controls. Pairing is also available under **Talk and lullabies** below the video and on the [standalone card](#standalone-card). The microphone over the video cannot display the QR code. If **Talk** is active, skip pairing.
2. Select your account region, **Europe · EU** or **Europe · WE**. Choose **Link to Smart Life** and leave the page open.
3. On the phone, use **Smart Life → + → Scan**. Scan the code on the computer, check the sign-in request and confirm. Keep the code private and request a new one if it expires.
4. Wait for **Talk** to become available. Refresh other open HA views.

![Choose a Smart Life region and link the cameras](../../assets/en/enroll.png)

Open **Ramili settings → More → Checks and tests**. A check beside **Smart Life** means HA has saved the talkback settings for that camera. Repeat pairing from the dashboard if needed.

## Talkback volume

As an administrator, open the [Settings card](dashboard.md#camera-settings). Under each camera’s speaker volume, choose **Talkback volume**. A minimum of **1–10** applies to the next call. The default is **7**. The setting saves immediately. Select **0** to leave speaker volume unchanged.

![Minimum volume for talkback](../../assets/en/volume.png)

With a minimum of 7, HA tries to raise level 2 to 7, then restore 2 at the end of the call. It leaves 7 or higher alone. If you manually change the volume during the call, HA tries to keep that change. Automatic adjustment requires a known current level and permission to control the speaker.

## Make a call

> [!WARNING]
> Check the minimum volume before testing and choose a time when sound will not disturb anyone. Tuya Local controls, sensor updates and HA alerts may pause during talkback. Keep the parent monitor available.

1. Wait for [RV100 movement](ptz.md) to stop. Confirm from the picture that you selected the correct room. Keep the camera still during the call.
2. Tap **Talk** once and allow microphone access. Wait for **Speak now**. A session lasts up to 25 seconds.
3. Tap **Stop** to end it. Hiding the page or reaching the time limit also ends the session. Only one camera can use talkback at a time.
4. Check the microphone indicator, speaker level and Tuya Local sensor updates after the call.

![Talking from the dashboard](../../assets/en/active.png)

Use the microphone icon to talk from the player. End talkback before switching to [PiP](pip.md).

## Connection problems

| Status | Check |
|---|---|
| Set up talk | Open the card under the video. An administrator must link Smart Life |
| Camera unavailable | Confirm the video, profile, address, volume and HA camera control permission |
| No direct connection | Check the home network and local access from the phone. Remote access to HA alone cannot establish this connection |
| Microphone unavailable | Check HTTPS and microphone permission in the app or browser |
| Busy or Ending | Wait for the previous call to end. Tap **Refresh** if offered |

Talkback needs direct IPv4 WebRTC with PCMU audio. Fallback mode also requires H.264. There is no cloud relay. Keep camera ports closed to the internet.

HA pauses the Tuya Local connection for this camera during talkback. Check the entry and volume after a connection loss.

## Audio and lullabies

Under **Audio settings → Packet duration**, start with **20 ms · default**. To check delay, hold the phone near the camera speaker and choose **Measure latency**. The speaker emits two beeps and the phone microphone detects them.

1. Expand **Talk and lullabies**. Choose **Melody** and **Mode**, then check **Volume**. The melodies are built into the camera.
2. Under **Play**, set **Timer** for every start or select **No timer**. Choosing a duration leaves playback off.
3. Tap **Play**. During playback you can [change the current countdown](monitoring.md#sleep-timers). **Cancel** clears the countdown. **Stop** ends playback.

![Select a duration before playing](../../assets/en/timer-start.png)

## Standalone card

Choose **Edit → Add card → Ramili · Talk**. Select a camera. In YAML use its [camera identifier](extra-cameras.md#one-card-per-camera). Optionally set `camera` to verify the configured ONVIF entity before transmitting. A mismatch blocks talkback. Update this field if you rename the entity.

```yaml
type: custom:ramili-talk
model: RV100
camera: camera.nursery
```

## Access and removal

Limit camera control permissions to users you trust with the speaker. For viewing alone use [ONVIF video](start.md).

The Smart Life session is used only while linking. HA saves talkback settings in private storage and may include them in backups. Keep both private.

End talkback before [removing the integration entry](help.md#remove-ramili). Removing it deletes the pairing file for all cameras. Backups remain. Revoke Smart Life permissions separately if needed.
