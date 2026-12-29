# Custom actions with blueprints

**English** · [Русский](../notifications.md) · [All guides](../../README.md) · [Install](install.md) · [Built-in phone alerts](recipients.md) · [Event blueprint](../../custom_components/ramili_talk/bundled/en/blueprints/automation/ramili/event-alert.yaml) · [Battery blueprint](../../custom_components/ramili_talk/bundled/en/blueprints/automation/ramili/low-battery.yaml)

Use blueprints to trigger custom HA actions on camera events and VRC400 battery changes. For ordinary phone notifications and speech, [select phones](recipients.md) in the integration.

If an automation sends to the same phones, open [the event](alerts-settings.md#choose-an-event) under **Ramili settings → Notifications** and turn off **Send notifications**. The **Alerts and calls** selector controls only [built-in delivery](recipients.md#avoid-duplicates).

## First call

1. Under **Settings → Devices & services → Tuya Local** open a [Ramili camera](profiles.md) and find **Call button** in the `event` domain.
2. Open **Settings → Automations & scenes → Blueprints → Ramili · Baby monitor event**. Create an automation. [Preparing the cameras](install.md#prepare-the-cameras) installs the blueprints.
3. Choose that event, type `ring` and a camera name. Under **Event actions**, try `persistent_notification.create` with message `{{ alert_message }}`. It creates a notification inside HA only.
4. Save. When ringing is safe, press the physical camera button once. Inspect the automation trace and HA notifications. Ending the call or receiving `missed` should not create a second alert.

**Run actions** in the editor provides no real camera event. The blueprint stops that run.

## Choose a source

Create one automation per event per camera. Select the `event` entity with a matching `event_type`. The corresponding `switch` controls detection. Enable detection for motion, crying or sound on the camera.

| Tuya Local entity | Type | Maximum event age |
|---|---|---|
| Call button | `ring` | 20 seconds |
| Motion detected | `motion` | 45 seconds |
| Crying detected | `cry` | 45 seconds |
| Sound detected | `sound` | 45 seconds |

### Timestamps and repeats

The camera may replay an old message after reconnecting with a new HA timestamp. For calls and motion, the blueprint uses the camera time from `clock_0` through `clock_4`. For crying and sound it uses `reported_at` in seconds. Invalid times are skipped. The camera can be up to five seconds ahead.

A repeated timestamp or one at or before the last automation run is ignored. The minimum interval defaults to five seconds. Choose 0–600 seconds per automation. Zero retains timestamp checks. Two events in the same second may merge. A slow camera clock can also suppress nearby events. Keep actions short because `single` mode ignores a new event while the previous action is running.

## Android example

Sign in with [Home Assistant Companion](https://companion.home-assistant.io/docs/notifications/notifications-basic/) and allow notifications. Under **Developer tools → Actions**, search `notify.mobile_app_` for the phone’s action.

Use this complete example in the YAML editor for one automation. Avoid creating a second copy if you used the form. Replace the event, phone action and dashboard path. Remove `clickAction` if you want no dashboard link. The recipient needs access to that view. Use [built-in delivery](recipients.md#notification-appearance) to open the specific camera automatically.

```yaml
alias: Nursery call
use_blueprint:
  path: ramili/event-alert.yaml
  input:
    source: event.nursery_call
    kind: ring
    label: Nursery
    cooldown: 5
    deliver:
      - action: notify.mobile_app_your_phone
        data:
          title: "{{ alert_title }}"
          message: "{{ alert_message }}"
          data:
            tag: "{{ alert_tag }}"
            channel: Baby monitor
            clickAction: /dashboard-nursery/main
            priority: high
            ttl: 0
```

`alert_tag` groups repeat messages from the same entity and event type. `ttl: 0` asks the service to discard an alert if the phone is offline. Android channel settings control the sound. This example leaves phone volume unchanged.

### Only people at home

Use an independent **If-then** action per person so that every eligible phone can receive the alert. Check for the state `home`. Stale location data can affect delivery. Replace the `deliver` action list with the following and use your own person and phone IDs.

```yaml
- if:
    - condition: state
      entity_id: person.parent_one
      state: home
  then:
    - action: notify.mobile_app_first_phone
      continue_on_error: true
      data:
        title: "{{ alert_title }}"
        message: "{{ alert_message }}"
        data:
          tag: "{{ alert_tag }}"
- if:
    - condition: state
      entity_id: person.parent_two
      state: home
  then:
    - action: notify.mobile_app_second_phone
      data:
        title: "{{ alert_title }}"
        message: "{{ alert_message }}"
        data:
          tag: "{{ alert_tag }}"
```

### Optional spoken camera name

> [!WARNING]
> Alarm volume can be loud on vibrate. Check with the recipient and confirm alarm volume first. Skip this step if the integration already announces the call.

Append this to the call actions after the visible alert. With a presence condition, put it inside the intended phone’s `then` block. Companion uses [Android text-to-speech](https://companion.home-assistant.io/docs/notifications/notifications-basic/#text-to-speech-notifications) at alarm volume. Playback depends on firmware, Do Not Disturb and phone settings. The example uses its own text. [Per-phone language](recipients.md#speech-language) applies to built-in speech.

```yaml
- if:
    - condition: template
      value_template: "{{ alert_type == 'ring' }}"
  then:
    - action: notify.mobile_app_your_phone
      data:
        message: TTS
        data:
          tts_text: "Call. {{ camera_name }}."
          media_stream: alarm_stream
          priority: high
          ttl: 0
```

## VRC400 low battery

Create an automation from **Ramili · VRC400 battery**. Choose the percentage sensor and external power entity of the same camera. Set the threshold and add an action with `{{ alert_title }}` and `{{ alert_message }}`. Also available are `{{ alert_tag }}`, `{{ camera_name }}` and `{{ battery_level }}`.

With a 20% threshold and no external power, a fall from 21% to 20% or 17% triggers the action. Continuing from 20% to 19% does not. Charging, unknown power, startup with an already low battery and unplugging below the threshold produce no alert. This threshold belongs to the automation. [Built-in delivery](recipients.md#low-battery-on-vrc400) has an extra warning at 10%.

## Check delivery

1. Check the latest HA entity state. For a missing event, verify the profile, availability and detection settings.
2. Check the trace for event type, camera time, HA clock and interval. A call needs `ring`.
3. If actions ran, check Companion history, permissions and the Android channel on the phone.
4. For duplicate runs, inspect other automations. With speech enabled, HA sends a notification and a separate TTS command.

Keep an independent way to monitor your child. Connectivity and camera detection can fail.
