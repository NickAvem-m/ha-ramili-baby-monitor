# Get the first video stream

**English** · [Русский](../start.md) · [All guides](../../README.md) · [Install](install.md) · [Camera controls](profiles.md) · [Help](help.md)

Home Assistant (HA) uses its built-in [ONVIF integration](https://www.home-assistant.io/integrations/onvif/) for video. If your camera is already connected, [check the stream](#check-the-stream).

You need HA administrator access and at least one **H.264** stream. If the camera only offers H.265, check its settings for an H.264 option.

## Find the address and ONVIF credentials

1. Confirm the camera is online in Smart Life or Tuya Smart.
2. Find its local IPv4 address in your router’s device list. Reserve that address in DHCP if possible. HA must be able to reach it. Guest Wi-Fi often isolates devices.
3. In the app, open **camera settings → ONVIF**. The location depends on firmware. If the option is missing, check the manual for your specific camera.
4. Enable ONVIF. Note its username, password and port. Set a unique password if the camera allows it. Keep working ONVIF settings if you already use them.

ONVIF has its own credentials, separate from the Smart Life password and Tuya Local key. Its port may differ from the RTSP stream port. Keep camera ports closed to the internet.

## Add ONVIF

1. Open **Settings → Devices & services → Add integration → ONVIF**. If HA discovered the camera, select it by address.
2. For manual setup, enter the camera IPv4 address and ONVIF port. Sign in with the ONVIF username and password.
3. Give each device a recognizable name. Repeat for each camera using its own address and credentials.

## Check the stream

Open **Settings → Devices & services → ONVIF**, choose the device and open the camera. Move a hand in view to check that frames update. Close the player and reopen it. [Troubleshoot video](help.md#video-and-controls) if necessary.

If you need a lower resolution, check disabled entities on the ONVIF device and enable the desired stream if available. The gear icon in the camera window shows the entity ID. Use it to identify the stream under **Camera and speaker** in Ramili.

If the same camera gains a second record **for the same stream** after a restart, keep both enabled. Even with a fixed IP, the previous record may be needed on the next connection. [How Ramili selects video](dashboard.md#automatic-video-selection).

[Continue with Marketplace](install.md). Use the same IPv4 address in Tuya Local. Preloading and continuous playback consume extra battery on VRC400.
