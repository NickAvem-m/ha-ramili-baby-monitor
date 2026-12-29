# Уведомления на телефонах

[Выбор телефонов](recipients.md) · [Проверка доставки](recipients.md#проверка-одного-телефона) · [English](#mobile-alerts)

Откройте **Настройки → Устройства и службы → Видеоняни Ramili → Настроить → Уведомления**. Меняйте параметры между сеансами рации. Для выхода без сохранения в поле **Что сделать** внизу выберите **← Назад** или **← Ко всем настройкам** и нажмите **Продолжить**.

Откройте **Настроить → Проверка и тесты → Кому придёт сейчас?** Предпросмотр учитывает присутствие, исключения и паузы. Значок 🔊 обозначает озвучку на Android. Для проверки доставки [отправьте тест на один телефон](recipients.md#проверка-одного-телефона).

## Снимки и кнопки

Откройте **Уведомления → Снимки и кнопки**. Если камер несколько, выберите нужную. Включите **Снимок в уведомлениях**, **Кнопки в уведомлениях** или оба параметра. Сохраните изменения. Оба параметра изначально выключены и действуют для вызова, движения, плача и звука на Android и iOS.

![Снимок и действия в уведомлении выбранной камеры](../assets/attachments.png)

**Снимок.** Companion запрашивает у HA текущий кадр при загрузке сообщения. Он может отличаться от начала события. Интеграция не сохраняет снимок в файл. Телефону нужен доступ к серверу HA. Снимок может появиться на экране блокировки.

**Кнопки.** Разверните сообщение на телефоне. Для выполнения действия может понадобиться разблокировка.

| Кнопка | Результат |
| --- | --- |
| Камера и рация | Откроется нужная камера с управлением рацией. Микрофон останется выключенным |
| Включить ночник | Включится ночник этой камеры. Кнопка доступна, когда свет выключен и есть права на управление. Во время разговора команда не выполняется |
| Движение и звук · пауза 15 мин | На этом телефоне приостанавливаются сообщения о движении и звуке со всех камер. Вызовы и плач остаются активны. Более длинная пауза сохраняется |

Кнопки ночника и паузы действуют по одному разу в течение 10 минут. После перезапуска HA или перезагрузки интеграции в старом сообщении остаётся только переход к камере. Для снимков и кнопок HA проверяет регистрацию Companion, права пользователя, режим доставки и приватность камеры.

## Журнал событий

Войдите как администратор. Внизу [карточки «Настройки»](dashboard.md) на панели нажмите **Журнал событий**. Кнопка **Обновить** загружает последние записи.

![Журнал событий на панели](../assets/journal.png)

Журнал хранит в памяти до 50 событий с момента запуска HA. Для каждого видны время, камера и событие. Запись означает, что HA принял событие. Доставку проверяйте на телефоне.

## Android

В **Каналы Android** можно отдельно назначить канал и важность для вызова, движения, плача, звука и заряда. Для вызова по умолчанию используется `alarm_stream`, для остальных событий — «Видеоняни» или «Baby monitors» в зависимости от языка HA. Чтобы вернуть исходный канал, очистите поле.

Например, для плача введите **Ramili · Плач** и выберите высокую важность. Отправьте тест плача. Затем в настройках уведомлений Home Assistant на телефоне откройте появившуюся категорию и выберите мелодию. Повторите на каждом Android.

Список содержит подсказки и ранее сохранённые названия. Приложение не передаёт серверу список каналов телефона. Можно вписать существующее название точно как на телефоне. Несколько событий с одинаковым названием используют один канал. Android задаёт важность при первом создании канала. Меняйте параметры существующей категории в системе. Смена названия не удалит старый канал.

В [**Голос на Android**](recipients.md#голос-на-android) выберите события и источник громкости «Мультимедиа» или «Будильник». Команда синтеза речи независима от мелодии канала. Режим вибрации может заглушить мелодию, даже если голос слышен. Интеграция не меняет системную громкость.

## iPhone и iPad

В **Звуки и приоритеты iPhone** задайте параметры отдельно для каждого события. Оставьте мелодию пустой для настроек телефона, выберите `default` для стандартной мелодии, `none` для тишины либо введите точное имя доступного в Companion файла звука с расширением `.caf`, `.wav` или `.aiff`. Файл должен быть на каждом устройстве. Сервер его не копирует.

| Приоритет | Поведение iOS |
| --- | --- |
| Автоматически | Остаются настройки Companion |
| Тихое | Без звука и включения экрана |
| Обычное | Учитывает системный режим и фокусирование |
| Срочное | Может пройти через фокусирование, если пользователь это разрешил |
| Критическое | Может прозвучать при фокусировании и в беззвучном режиме |

Критические оповещения требуют подтверждения в интеграции и разрешения в настройках уведомлений Home Assistant на каждом iPhone. Это относится и к тестам выбранного события. Озвучка доступна только на Android.

## Исключения и паузы

- В **Настройки одного телефона** выберите получателя. Отметьте только события, которые нужно отключить. Можно выключить уведомление вместе с голосом или убрать только озвучку на Android. Если список пуст, действуют общие настройки.
- Пауза на 15, 30 или 60 минут отключает на этом телефоне движение и звук вместе с озвучкой. Для досрочного возобновления выберите **Завершить паузу**. Пауза сохраняется при перезапуске HA.
- В **Ночной режим и повторы** можно отключить движение и звук на всех телефонах по местному времени Home Assistant. Допустим переход через полночь, например с 22:00 до 07:00.
- Интервалы движения и звука задаются в секундах от 0 до 3600 и работают круглосуточно отдельно для каждой камеры, события и телефона. Ноль оставляет стандартную защиту от повторов в течение пяти секунд. После перезагрузки интеграции отсчёт дополнительных интервалов начинается заново.
- Вызов, плач и заряд не зависят от паузы, расписания и дополнительных интервалов. Для них сохраняются выбор получателей и явные исключения. Оповещения о связи, питании и климате идут по общему выбору получателей без озвучки.

Если текст приходит без перехода к камере, проверьте, что у телефонов разные имена в Companion, и откройте вкладку вручную под учётной записью получателя. Если HA не может подтвердить маршрут устройства, обычное событие придёт простым текстом. Тест с переходом в этом случае завершится ошибкой. Успешная отправка из HA сама по себе не подтверждает доставку.

---

# Mobile alerts

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Notifications**.

## Quick start

1. Open **Phones and names**. Select Companion phones and give each a name. For home-only delivery, link each phone to a person.
2. On first setup, choose your events after naming the last phone. To change the selection later, open **Notifications → Events**.
3. In **Notification appearance**, select a dashboard and view each recipient can access. Enter camera names if needed.
4. On the [monitor card](english.md#5-add-the-dashboard-and-check-delivery), select everyone, people at home or one recipient. Changing phones, names or owners switches delivery and voice off. Select a mode and any spoken events again.
5. Under **Configure → Checks and tests**, open **Who would receive an alert now?** to preview recipients. 🔊 indicates Android speech. [Test one phone](english.md#test-one-phone) to verify delivery.

To leave a form without saving, choose **← Back** or **← All settings** under **Action**, then **Continue**.

## Snapshots and actions

Open **Notifications → Snapshots and buttons**. If prompted, choose a camera. Enable **Snapshot in notifications**, **Notification buttons** or both. These settings start off and apply to regular call, motion, crying and sound alerts on Android and iOS. HA checks the Companion registration, user permissions, camera privacy and current recipients.

Companion fetches the current image from `/api/camera_proxy/<entity_id>` on the HA server when it loads the notification. The image may differ from the start of the event. The integration saves no image files. The phone needs access to HA and the image may appear on the lock screen.

Expand the notification to see available buttons. The phone may ask you to unlock it.

- **Camera & talk** opens the camera and talkback controls with the microphone off.
- **Night light on** appears when the light is off and the user has permission to control it. The command will not run during talkback.
- **Mute motion & sound 15 min** pauses those alerts from all cameras on this phone only. Call and crying alerts keep their settings. An existing longer pause remains in effect.

The light and pause actions are single-use and must reach HA within 10 minutes. After HA restarts or the integration reloads, only the camera link remains usable in an old notification.

## Event log

As an administrator, click **Event log** at the bottom of the dashboard’s **Настройки** (settings) card. Click **Refresh** for new events. The log shows up to 50 recent events with their time and camera. It stays in memory until HA restarts and contains no photos or phone details. An entry confirms that HA received an event. Check delivery on the phone itself.

## Android channels

Choose a separate channel and importance for calls, motion, crying, sound and battery alerts. By default calls use `alarm_stream`. Other events use “Baby monitors” or “Видеоняни” depending on the HA language. Clear a channel field to restore its default.

For example, enter **Ramili · Crying** for crying, choose high importance and send a crying test. Open Home Assistant notification settings on that phone and pick a sound for the new channel. Repeat on each Android phone.

The list offers suggestions and previously saved names. Companion does not expose a list of channels to the server. Enter an existing name exactly as it appears on the phone to reuse that channel. Events assigned to the same channel share its settings. Android sets importance when it first creates a channel. Adjust existing channels on the phone. Changing the name leaves the old channel in place.

**Voice on Android** selects events to announce and uses the media or alarm volume. Speech is independent of the channel melody. A phone in vibrate mode may play the voice and suppress the melody. The integration leaves phone volume unchanged.

## iPhone and iPad

Use **iPhone sounds and priorities** for each event. Leave sound blank to use phone settings, choose `default` for the default tone or `none` for silence, or enter a sound filename ending in `.caf`, `.wav` or `.aiff`. The file must already be available to Companion on each phone. The integration does not upload it.

| Priority | What iOS does |
| --- | --- |
| Automatic | Keeps Companion defaults |
| Passive | Delivers silently without waking the screen |
| Active | Follows system sound and Focus settings |
| Time sensitive | May bypass Focus if allowed |
| Critical | May sound in Silent mode and during Focus |

Critical alerts require a separate confirmation in the integration and permission in Home Assistant notification settings on each iPhone. This applies to tests of those events too. iOS never receives the Android speech command.

## Exceptions and pauses

- Under **Individual phone settings**, pick a phone and check only the exceptions. Disable notifications and voice together or turn off speech alone on Android. Leave all boxes clear to use the shared settings.
- Pause motion and sound alerts including speech for 15, 30 or 60 minutes. Choose **End pause** to resume early. Pauses survive HA restarts.
- **Quiet hours and repeats** can pause motion and sound for every phone daily in HA local time. Overnight schedules such as 22:00 to 07:00 are supported.
- Motion and sound intervals apply all day per camera, event and phone. Enter 0–3600 seconds. Zero keeps the built-in five-second deduplication. Reloading the integration resets the additional cooldown counters.
- Pauses, schedules and cooldowns leave calls, crying and battery alerts alone. Recipient selection and explicit exclusions still apply. Connection, power and climate alerts use the shared recipient mode without speech.

If you receive text without a link, check for duplicate Companion device names and verify dashboard access with the recipient’s account. When HA cannot verify a route, regular events fall back to plain text. A link test fails in this case. Acceptance by HA does not prove phone delivery.
