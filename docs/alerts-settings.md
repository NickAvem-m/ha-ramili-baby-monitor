# Уведомления на телефонах

[English](#mobile-alerts)

В Home Assistant откройте **Настройки → Устройства и службы → Видеоняни Ramili → Настроить**. При обновлении сохраняются телефоны, события, режим доставки, голоса и названия камер. Паузы, расписание, дополнительные интервалы повторов и критические сигналы iOS изначально выключены.

## Быстрый старт

1. В **Телефоны и события** отметьте телефоны с приложением Home Assistant Companion и нужные события. Для режима «Только дома» укажите человека для каждого телефона. В этом режиме оповещения придут только при статусе «Дома».
2. На панели в **Уведомления и вызов** выберите «Все», «Только дома» или одного получателя. При изменении списка телефонов, подписей или владельцев заново выберите режим и при необходимости включите голос.
3. В **Оформление уведомлений** выберите панель и вкладку с карточками камер. У получателя должен быть доступ к панели. При желании задайте короткие названия камер.
4. Откройте **Кому придёт сейчас?** Здесь видно, для каких телефонов и камер разрешена отправка и где включён голос 🔊. Предпросмотр учитывает выбранные события камеры и контроль связи, питания и климата. Она не включает распознавание в камере и ничего не отправляет. Связь, питание и климат настраиваются отдельно в **Контроль и таймеры**.
5. Для проверки на устройстве откройте **Тест уведомления**. Выберите один телефон и событие нужной камеры, подтвердите отправку и нажмите на полученное сообщение. «Обычный текст» проверяет только доставку. **Тест голоса** произносит одну фразу на выбранном Android. Тесты обходят режим доставки, персональные исключения и паузы. Телефон может зазвучать даже в беззвучном режиме.

В настройках каждой камеры включите нужные реакции на движение, звук и плач. После сохранения параметров интеграция перезагружается. Делайте это между сеансами рации и по возможности вне работы таймеров.

## Android

В **Каналы Android** можно отдельно назначить канал и важность для вызова, движения, плача, звука и заряда. Для вызова по умолчанию используется `alarm_stream`, для остальных событий — «Видеоняни» или «Baby monitors» в зависимости от языка HA. Чтобы вернуть исходный канал, очистите поле.

Например, для плача введите **Ramili · Плач** и выберите высокую важность. Отправьте тест плача. Затем в настройках уведомлений Home Assistant на телефоне откройте появившуюся категорию и выберите мелодию. Повторите на каждом Android.

Список содержит подсказки и ранее сохранённые названия. Приложение не передаёт серверу список каналов телефона. Можно вписать существующее название точно как на телефоне. Несколько событий с одинаковым названием используют один канал. Android задаёт важность при первом создании канала. Меняйте параметры существующей категории в системе. Смена названия не удалит старый канал.

В **Голос на Android** выберите события и громкость «Мультимедиа» или «Будильник». Команда синтеза речи независима от мелодии канала. Режим вибрации может заглушить мелодию, даже если голос слышен. Интеграция не меняет системную громкость.

## iPhone и iPad

В **Звуки и приоритеты iPhone** задайте параметры отдельно для каждого события. Оставьте мелодию пустой для настроек телефона, выберите `default` для стандартной мелодии, `none` для тишины либо введите точное имя доступного в Companion файла звука с расширением `.caf`, `.wav` или `.aiff`. Файл должен быть на каждом устройстве. Сервер его не копирует.

| Приоритет | Поведение iOS |
| --- | --- |
| Автоматически | Остаются настройки Companion |
| Тихое | Без звука и включения экрана |
| Обычное | Учитывает системный режим и фокусирование |
| Срочное | Может пройти через фокусирование, если пользователь это разрешил |
| Критическое | Может прозвучать при фокусировании и в беззвучном режиме |

Критические оповещения включаются только после дополнительного подтверждения в интеграции и требуют разрешения в настройках уведомлений Home Assistant на каждом iPhone. Они действуют и для тестов выбранного события. Голосовая команда Android на iOS не отправляется.

## Исключения и паузы

- В **Настройки одного телефона** выберите получателя. Отметьте только события, которые нужно отключить. Можно выключить уведомление вместе с голосом или убрать только озвучку на Android. Если список пуст, действуют общие настройки.
- Пауза на 15, 30 или 60 минут отключает на этом телефоне движение и звук вместе с озвучкой. Для досрочного возобновления выберите **Завершить паузу**. Пауза сохраняется при перезапуске HA.
- В **Ночной режим и повторы** можно отключить движение и звук на всех телефонах по местному времени Home Assistant. Допустим переход через полночь, например с 22:00 до 07:00.
- Интервалы движения и звука задаются в секундах от 0 до 3600 и работают круглосуточно отдельно для каждой камеры, события и телефона. Ноль оставляет стандартную защиту от повторов в течение пяти секунд. После перезагрузки интеграции отсчёт дополнительных интервалов начинается заново.
- Вызов, плач и заряд не зависят от паузы, расписания и дополнительных интервалов. Для них сохраняются выбор получателей и явные исключения. Оповещения о связи, питании и климате идут по общему выбору получателей без озвучки.

Если текст приходит без перехода к камере, проверьте, что у телефонов разные имена в Companion, и откройте вкладку вручную под учётной записью получателя. Если HA не может подтвердить маршрут устройства, обычное событие придёт простым текстом. Тест с переходом в этом случае завершится ошибкой. Успешная отправка из HA сама по себе не подтверждает доставку.

---

# Mobile alerts

Open **Settings → Devices & services → Ramili Baby Monitor → Configure**. An update keeps the existing phones, events, recipient mode, voice and camera names. Pauses, quiet hours, extra cooldowns and iOS critical alerts start disabled.

## Quick start

1. In **Phones and events**, choose phones running Home Assistant Companion and select events. For home-only delivery, link each phone to a person. Only a confirmed home state qualifies.
2. On the dashboard select everyone, people at home or one recipient. Choose the delivery mode again and restore voice if you change the phones, labels or owners.
3. In **Notification appearance**, select a dashboard and view containing the camera cards. Recipients need access to that dashboard. Optionally enter short camera names.
4. **Who would receive an alert now?** previews camera events, connection, power and climate alerts and shows which phones have speech enabled 🔊. This check sends nothing. It does not enable camera detection. Connection, power and climate alerts use **Monitoring and timers**.
5. Use **Test notification** to choose a single phone and a specific camera event. Confirm, then tap the notification to test its link. Plain text checks delivery only. **Test voice** speaks a single phrase on the selected Android phone. Tests bypass recipient selection, per-phone exclusions and pauses, and may sound even in Silent mode.

Enable the desired motion, crying and sound detection on each camera. Saving settings reloads the integration. Make changes between talkback sessions and when timers are idle.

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
