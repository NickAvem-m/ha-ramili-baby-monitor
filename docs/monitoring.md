# Контроль и таймеры

[Установка](install.md) · [Телефоны](recipients.md) · [Панель](dashboard.md) · [English](#monitoring-and-timers)

Откройте **Настройки → Устройства и службы → Видеоняни Ramili → Настроить → Контроль и таймеры**. Выберите камеру, откройте нужный раздел и сохраните изменения. У каждой камеры свои настройки. По умолчанию проверки и таймеры выключены.

Для сообщений [добавьте телефоны и выберите получателей](recipients.md). Оповещения о связи, питании и климате приходят без озвучки. Таймеры работают и без телефонов.

## Связь и питание

После выбора камеры откройте **Связь, питание и уведомления**. Здесь также включаются [снимки и кнопки в уведомлениях](alerts-settings.md#снимки-и-кнопки).

| Настройка | Как работает |
| --- | --- |
| ONVIF | HA проверяет доступность выбранной сущности камеры. Проверка не открывает поток и не выявляет зависший кадр. |
| Tuya Local | HA проверяет доступность регулятора громкости этой камеры. Состояние видео учитывается отдельно. |
| Внешнее питание VRC400 | Включите, чтобы узнать об отключении и возврате внешнего питания. Проверка начинается после первого подтверждения питания. Запуск на аккумуляторе и потеря связи сами по себе не считаются отключением питания. |
| Задержка | От 15 секунд до 30 минут. По умолчанию 2 минуты. Потеря и восстановление связи или питания должны продлиться указанное время. |
| Порог разряда VRC400 | Чтобы получить напоминание, например при 30 %, укажите 30 и включите низкий заряд в **Телефоны и события**. Допустимо 10–50 %. Очистите поле, чтобы снова использовать порог камеры. |

При разряде учитывается только снижение заряда через порог без внешнего питания. При 10 % HA отправляет критическое предупреждение. Если заряд сразу пересёк обе отметки, придёт одно сообщение. Настройка в HA не меняет порог на устройстве.

В первую минуту после запуска интеграции, в приватном режиме и во время рации контроль связи и климата приостановлен. После рации HA даёт камере время на переподключение.

### Проверка кадров

Опция **Проверять кадры раз в минуту** запрашивает у камеры по одному снимку, даже когда панель закрыта. Для VRC400 на аккумуляторе лучше оставить её выключенной, чтобы не ускорять разряд.

- Три одинаковых снимка подряд вызывают предупреждение о возможном зависании. Три ошибки подряд означают, что получить кадр не удалось.
- Когда два соседних снимка снова различаются, HA отмечает восстановление. Историю можно посмотреть в **Настроить → Журнал событий**. Чтобы получать сообщения на телефон, выберите получателей.
- Сравниваются файлы целиком. Неподвижная сцена иногда даёт одинаковые снимки, а меняющаяся метка времени может скрыть зависание изображения. При предупреждении откройте видео и проверьте его сами.

Интеграция запоминает результат сравнения без сохранения снимков. Во время рации, в приватном режиме и при недоступности управления проверка прерывается.

## Температура и влажность

Включите нужную проверку и задайте границы. Для каждого показателя можно выбрать отдельный датчик HA. Пустое поле означает датчик камеры. Если выбранный датчик недоступен, HA прервёт отсчёт и дождётся его показаний.

| Показатель | Допустимые границы | Минимальная разница между границами | Запас для возврата в норму |
| --- | --- | --- | --- |
| Температура | от −40 до 60 °C | 2 °C | 1 °C |
| Влажность | от 0 до 100 % | 6 п. п. | 3 п. п. |

Задержка уведомления от 1 до 120 минут действует и для выхода за пределы, и для возврата в норму.

Пример для диапазона **18–26 °C** и задержки **5 минут**. Если температура выше 26 °C все пять минут, HA отправит сообщение. Повторных сообщений при каждом обновлении нет. Для отбоя температура должна держаться в диапазоне от 18 до 25 °C ещё пять минут. После выхода ниже минимума для отбоя потребуется хотя бы 19 °C.

Для влажности с верхней границей 65 % сообщение о нормализации придёт после устойчивого снижения до 62 % или ниже в пределах диапазона.

Чтобы видеть историю, откройте редактор карточки **Ramili · Видеоняни**, выберите **Вид → Настройки** и включите **Графики температуры и влажности**. Карточка покажет данные за последние 24 часа. По умолчанию это датчики камеры. Если для показателя выбран отдельный доступный датчик HA, график строится по нему. Графикам нужна история этих сущностей в HA.

## Таймеры

**До запуска колыбельной.** Под видео нужной камеры раскройте **Рация и колыбельные**. Строка **Таймер** находится прямо под кнопкой **Включить**. В карточке **Настройки** ищите её под переключателем колыбельной.

1. Выберите **15 мин**, **30 мин**, **60 мин** или **Свой**. Для своего времени введите от 1 до 720 минут и нажмите **Задать**. Настройка действует при каждом включении колыбельной на этой камере и общая для всех пользователей. Чтобы отключить автовыключение, выберите **Без таймера**.
2. Нажмите **Включить**. Отсчёт начинается вместе с музыкой.

![Таймер в раскрытом меню «Рация и колыбельные»](../assets/timer-start.png)

**Пока музыка играет.** При активном таймере в строке **Осталось** видно время до выключения. Выберите новую длительность от 1 до 180 минут, чтобы запустить отсчёт заново. **Отменить** снимает таймер и оставляет музыку включённой. Оба действия касаются только текущего воспроизведения.

![Оставшееся время и отмена таймера](../assets/timer.png)

**Настройки интеграции.** В **Настроить → Контроль и таймеры** выберите камеру и откройте **Таймеры колыбельной и ночника**. Для колыбельной здесь указана та же длительность, которую вы выбираете на панели до запуска.

Задайте от 1 до 720 минут отдельно для ночника и колыбельной. Ноль отключает соответствующий автотаймер. Для ночника можно задать до 60 минут затемнения в пределах времени работы. Например, при таймере на 30 минут и затемнении на 5 минут яркость начнёт снижаться через 25 минут.

- Автотаймер запускается при переходе из «Выключено» во «Включено». Если музыка уже играет, воспользуйтесь разовым таймером. При изменении длительности автотаймера текущий автоматический отсчёт этой функции отменяется.
- Ручное выключение, переход в приватный режим и потеря связи с управляемой сущностью отменяют отсчёт. Во время рации HA откладывает команды.
- Затемнение работает при постоянном свете, когда камера сообщает яркость. Ручная смена яркости во время снижения останавливает затемнение. Выключение по таймеру остаётся. Камера может запомнить уменьшенную яркость.
- Команды выполняет HA с шагом около пяти секунд. Камера должна быть доступна.

### После перезапуска

При перезапуске HA и перезагрузке интеграции таймер сохраняет время выключения. HA ждёт до двух минут, пока та же камера подтвердит, что свет или музыка включены. Затемнение не возобновляется.

Если срок истёк во время перезапуска, HA попробует выполнить выключение с опозданием до пяти минут. При большей задержке, замене устройства или отсутствии данных по истечении ожидания HA отменяет таймер.

# Monitoring and timers

[Installation](english.md) · [Русский](#контроль-и-таймеры)

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Monitoring and timers**, choose a camera, then open a section and save. Each camera has independent settings. Checks and timers are off by default. Set up phones and choose recipients for alerts. Connection, power and climate alerts have no voice announcement. Timers also work without phones.

## Connection and power

Open **Connection, power and alerts**. This section also has separate switches for [snapshots and notification buttons](alerts-settings.md#snapshots-and-actions). HA monitors the ONVIF camera entity and Tuya Local speaker volume separately. It checks HA availability without opening a stream. A frozen picture can go undetected. Both loss and recovery must last for the selected delay, from 15 seconds to 30 minutes. The default is two minutes. Connection and room checks pause during the first minute after startup, in privacy mode and during talkback. HA allows reconnection time after talkback.

On the VRC400, turn on **Monitor external power** to report a sustained disconnection and recovery with the same delay. Monitoring starts once HA sees the camera on external power. An unplugged start or missing Tuya data alone does not trigger an alert.

For battery alerts, enable low battery in **Phones and events**. Set a threshold of 10–50% or leave the field blank for the camera threshold. HA only alerts on a downward crossing while unplugged. The critical battery alert triggers at 10%. Crossing both levels in a single update produces one alert. The device setting stays unchanged.

### Frame checks

**Check frames once a minute** requests a still image even when the dashboard is closed. Leave it off on a battery-powered VRC400 to conserve power. Three identical images in a row suggest a frozen picture. Three consecutive failures mean HA could not check the video. A change between consecutive images indicates recovery. The check pauses during talkback, in privacy mode or if camera controls are unavailable.

The integration compares complete image files and keeps no snapshot archive. A still scene can produce identical files. A changing timestamp can hide a frozen picture. Check live video yourself if you receive an alert. See **Configure → Event log** for recent results.

## Temperature and humidity

Enable each check separately. Choose a registered HA sensor or leave the field blank to use the camera. If the selected sensor stops reporting valid values, the pending delay resets and HA waits for that sensor. Temperature limits range from −40 to 60 °C and must be at least 2 °C apart. Humidity limits range from 0 to 100% and must be at least six percentage points apart. Both the alert and recovery require a sustained reading for the selected delay of 1–120 minutes.

For example, with limits of 18–26 °C and a five-minute delay, HA reports a reading above 26 °C after five minutes. It reports recovery after five more minutes within 18–25 °C. Recovery requires a margin of 1 °C or three percentage points of humidity from the crossed limit.

For 24-hour graphs, open the **Ramili · Видеоняни** card editor, choose **Вид → Настройки** and enable **Temperature and humidity graphs**. Each graph uses the selected HA sensor when available, otherwise the camera sensor. HA must record the sensor history.

## Sleep timers

**Before playback.** Expand **Рация и колыбельные** below the camera video. Find **Timer** just below **Включить** (Play) or under the lullaby switch on the settings card.

1. Choose **15 min**, **30 min**, **60 min** or **Custom**. For a custom duration, enter 1–720 minutes and tap **Set timer**. The duration applies to all users each time a lullaby starts on this camera. Choose **No timer** to disable automatic shutoff.
2. Tap **Включить** to start playback and the countdown.

![Selecting a duration before playback](../assets/timer-start.png)

**During playback.** An active timer shows the time remaining. Choose 1–180 minutes to start a new countdown from now. **Cancel** clears the countdown and keeps the music playing. Both changes apply only to the current session.

![One-off timer with a countdown](../assets/timer.png)

**Integration settings.** Under **Configure → Monitoring and timers**, choose the camera and open **Lullaby and night light timers**. The lullaby duration here is the same setting you change on the dashboard before playback.

Set the night light and lullaby durations independently from 1 to 720 minutes. Zero disables a timer. The night light fade lasts up to 60 minutes and must fit within the timer. A 30-minute timer with a five-minute fade starts dimming after 25 minutes. Dimming needs a steady light and a reported brightness. Adjusting brightness during the fade stops dimming but keeps the switch-off time. The camera may remember the reduced brightness.

An automatic countdown starts when HA sees the device switch from off to on. Switching off manually, entering privacy mode or losing the controlled entity cancels the countdown. Changing an automatic duration cancels the corresponding active automatic countdown. Talkback defers commands. HA checks the deadline about every five seconds.

**After a restart.** One-off and automatic timers keep their original deadline across HA restarts and integration reloads. HA waits up to two minutes for the same device to report that the light or music is still on. If the deadline passed during the restart, HA can turn it off up to five minutes late. Older deadlines are discarded. Recovery never starts playback, turns on the light or resumes dimming.
