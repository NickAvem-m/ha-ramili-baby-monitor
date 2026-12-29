# Picture-in-picture on Android

**English** · [Русский](../pip.md) · [All guides](../../README.md) · [Install](install.md) · [ONVIF video](start.md) · [Dashboard](dashboard.md) · [Talkback](talk.md)

## Enable PiP

1. Search for **Picture-in-picture** in Android settings. Allow it for Home Assistant.
2. Reopen Home Assistant Companion. End talkback and wait for the camera motor to stop.

## Open a small player

Tap the dashboard video, then tap the picture in the player to reveal the PiP icon beside fullscreen.

| Gesture | Result |
|---|---|
| Tap PiP | The player enters fullscreen and requests a return to the home screen with video floating over other apps. Use the Home gesture if video stays fullscreen |
| Hold PiP for about half a second | A mini-player opens inside Home Assistant. Drag to move, pinch to resize or tap the cross to close |
| Swipe down on fullscreen video | Return to the regular camera window. Reset zoom and start the gesture away from buttons |

Android controls the size of the system window. In the mini-player, tap the video to reopen the larger view or the speaker to toggle sound. Opening another camera closes the mini-player.

![Mini-player inside Home Assistant](../../assets/en/mini-player.jpg)

System icons may hide while the mini-player is open. The Home gesture lets Companion request system PiP. Swiping directly between apps may skip the transition. Tap PiP briefly for video over other apps.

## If the button is missing

- Open the standard camera player in Companion on Android. The dashboard tile has no PiP button. In browsers, use built-in PiP when available.
- Under **Ramili Baby Monitor → Configure → Checks and tests**, verify the camera. The user needs permission to view and control it.
- Check live playback and fullscreen. Availability depends on Companion, Android WebView, device firmware and the HA player.
