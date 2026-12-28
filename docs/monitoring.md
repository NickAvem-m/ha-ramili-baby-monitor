# Контроль и таймеры

[Установка](install.md) · [Телефоны](recipients.md) · [Панель](dashboard.md) · [English](#monitoring-and-timers)

Откройте **Настройки → Устройства и службы → Видеоняни Ramili → Настроить → Контроль и таймеры**. Выберите камеру, откройте нужный раздел и сохраните изменения. У каждой камеры свои настройки. После установки дополнительные проверки и таймеры выключены.

Для сообщений [добавьте телефоны и выберите получателей](recipients.md). Оповещения о связи и климате приходят без озвучки. Таймеры работают и без телефонов.

## Связь и питание

| Настройка | Как работает |
| --- | --- |
| ONVIF | HA проверяет доступность выбранной сущности камеры. Проверка не открывает поток и не выявляет зависший кадр. |
| Tuya Local | HA проверяет доступность регулятора громкости этой камеры. Состояние видео учитывается отдельно. |
| Внешнее питание VRC400 | Включите, чтобы узнать об отключении и возврате внешнего питания. Проверка начинается после первого подтверждения питания. Если камера запустилась на аккумуляторе или связь пропала, ложного отключения не будет. |
| Задержка | От 15 секунд до 30 минут. По умолчанию 2 минуты. Потеря и восстановление связи или питания должны продлиться указанное время. |
| Порог разряда VRC400 | Чтобы получить напоминание, например при 30 %, укажите 30 и включите низкий заряд в **Телефоны и события**. Допустимо 10–50 %. Очистите поле, чтобы снова использовать порог камеры. |

При разряде учитывается только снижение заряда через порог без внешнего питания. При 10 % сохраняется критическое напоминание. Если заряд сразу пересёк обе отметки, придёт одно сообщение. Настройка в HA не меняет порог на устройстве.

В первую минуту после запуска интеграции, в приватном режиме и во время рации контроль связи и климата приостановлен. После рации HA даёт камере время на переподключение. Если при старте нет связи, проверка начнётся через минуту и применит обычную задержку.

## Температура и влажность

Включите нужную проверку и задайте границы. Можно взять показания с камеры или выбрать отдельный датчик HA для каждого показателя. Например, оставьте влажность с камеры и выберите датчик температуры у кроватки. Если выбранный датчик недоступен, HA прервёт отсчёт и дождётся его показаний. Источник сам не переключится.

Пример для диапазона **18–26 °C** и задержки **5 минут**. Если температура выше 26 °C все пять минут, HA отправит сообщение. Повторных сообщений при каждом обновлении нет. Для отбоя температура должна держаться в диапазоне от 18 до 25 °C ещё пять минут. После выхода ниже минимума для отбоя потребуется хотя бы 19 °C.

Для влажности запас до границы составляет **3 процентных пункта**. При верхней границе 65 % сообщение о нормализации придёт после устойчивого снижения до 62 % или ниже в пределах диапазона. Время ожидания настраивается от 1 до 120 минут.

## Таймеры

Укажите время работы ночника и колыбельной в минутах. Ноль отключает соответствующий таймер. Например, задайте ночнику **30 минут**, затемнению **5 минут**, колыбельной **15 минут**. Если включить их одновременно, музыка остановится через 15 минут. На 25-й минуте яркость начнёт постепенно снижаться, а через 30 минут ночник выключится.

- Отсчёт начинается, когда HA видит переход из выключенного состояния во включённое. Уже включённые при запуске устройства останутся как есть.
- Выключение вручную отменяет отсчёт. Повторное включение начинает новый. Отсчёты также отменяются при перезапуске HA, перезагрузке интеграции, приватном режиме или потере связи с управляющей сущностью. Во время рации отправка команд отложена.
- Затемнение работает при постоянном свете, когда камера сообщает яркость. Ручная смена яркости во время снижения останавливает затемнение. Выключение по таймеру остаётся. Камера может запомнить уменьшенную яркость.
- Команды выполняет HA с шагом около пяти секунд. Камера должна быть доступна.

# Monitoring and timers

[Installation](english.md) · [Русский](#контроль-и-таймеры)

Open **Settings → Devices & services → Ramili Baby Monitor → Configure → Monitoring and timers**, choose a camera, then open a section and save. Each camera has independent settings. New checks and timers start disabled. Set up phones and choose recipients for alerts. Connection and room alerts have no voice announcement. Timers also work without phones.

## Connection and power

HA monitors the ONVIF camera entity and Tuya Local speaker volume separately. It checks HA availability without opening a stream. A frozen picture can go undetected. Both loss and recovery must last for the selected delay, from 15 seconds to 30 minutes. The default is two minutes. Connection and room checks pause during the first minute after startup, in privacy mode and during talkback. HA allows reconnection time after talkback.

On the VRC400, turn on **Monitor external power** to report a sustained disconnection and recovery with the same delay. Monitoring starts once HA sees the camera on external power. An unplugged start or missing Tuya data alone does not trigger an alert.

For battery alerts, enable low battery in **Phones and events**. Set a threshold of 10–50% or leave the field blank for the camera threshold. HA only alerts on a downward crossing while unplugged. A separate critical alert remains at 10%. Crossing both levels in a single update produces one alert. The device setting stays unchanged.

## Temperature and humidity

Enable each check separately. Choose a registered HA sensor or leave the field blank to use the camera. If the selected sensor stops reporting valid values, the pending delay resets and HA waits for that sensor. Temperatures use °C. Both the alert and recovery require a sustained reading for the selected delay of 1–120 minutes.

For example, with limits of 18–26 °C and a five-minute delay, HA reports a reading above 26 °C after five minutes. It reports recovery after five more minutes within 18–25 °C. Recovery requires a margin of 1 °C or three percentage points of humidity from the crossed limit.

## Sleep timers

Set the night light and lullaby durations in minutes. Zero disables a timer. A 30-minute light timer with a five-minute fade starts dimming after 25 minutes. Dimming needs a steady light and a reported brightness. Adjusting brightness during the fade stops dimming but keeps the switch-off time. The camera may remember the reduced brightness.

The countdown starts on a real off-to-on transition. Switching off manually cancels it. Turning the device back on starts a fresh countdown. Restarting HA, reloading the integration, entering privacy mode or losing the controlled entity cancels active countdowns. Talkback defers commands. HA checks the deadline about every five seconds and needs a reachable camera to act.
