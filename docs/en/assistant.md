# Check settings with HA MCP

**English** · [Русский](../assistant.md) · [All guides](../../README.md) · [Install](install.md) · [Verification checklist](testing.md) · [Help](help.md)

An assistant connected to [HA MCP](https://github.com/homeassistant-ai/ha-mcp) can compare camera entities and dashboard settings. Registry and integration access depends on granted permissions. The [built-in MCP Server](https://www.home-assistant.io/integrations/mcp_server/) exposes different tools.

Limit access to reading the required entities. HA data may reach the assistant provider. Keep backups, `.storage`, keys, passwords, QR codes, stream URLs and full logs private.

## Example request

> Use the [Ramili installation guide](install.md) to check my configuration. For each device identify the model, ONVIF video and Tuya Local speaker control. List the pairs you can verify and the ones I should check in the UI. Flag missing information. Omit addresses and keys.
>
> Read settings only. Do not open video, request snapshots, use audio, move cameras, send notifications or restart HA.

## What to check

| Area | Expected result |
|---|---|
| [Video](start.md) | Each device has its own ONVIF `camera` entity with H.264 |
| [Tuya Local](profiles.md) | Matching address, explicit protocol 3.5 and profile `ramili_rv100` or `ramili_vrc400` |
| [Camera and speaker](install.md#match-video-and-speaker) | The video and speaker volume number belong to the same camera. VRC400 has a separate battery threshold |
| [Dashboard](dashboard.md) | `custom:ramili-panel` with `monitor` or `settings`. Camera names match [Cameras → Names and view](recipients.md#notification-appearance) |
| [Phones](recipients.md) | Each phone has an enabled Mobile App `notify` entity and a linked person for home-only mode |
| [Notifications](alerts-settings.md) | The recipient preview matches expectations. [No duplicate automations](recipients.md#avoid-duplicates) |
| [Cameras and timers](monitoring.md) | Check sensors, limits and durations. Frame checks and snapshots can request pictures with the dashboard closed |

Complete the Smart Life sign-in and [test audio and delivery](testing.md) on your own devices. For profile warnings, see [Tuya Local recovery](help.md#tuya-local-updates).
