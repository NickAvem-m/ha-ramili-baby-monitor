# Авторство и сторонние компоненты

**Русский** · [English](THIRD_PARTY_NOTICES.en.md) · [К началу проекта](README.ru.md) · [MIT](LICENSE)

Код, примеры, тексты и иллюстрации проекта распространяются на условиях [MIT](LICENSE) в пределах принадлежащих авторам прав. Поддержка конкретной версии устройства зависит от прошивки.

Обозначения Ramili, Home Assistant, Android, Tuya и Smart Life используются для описания совместимости. Проект создан независимо, не аффилирован с производителями и не одобрен ими. Права на товарные знаки остаются у их владельцев. Иллюстрации в `assets` созданы для руководства. Фотографии производителя и кадры с домашних камер в комплект не входят.

## Зависимости устанавливаются отдельно

| Компонент | Для чего нужен | Условия |
|---|---|---|
| [Home Assistant Core](https://www.home-assistant.io/) | Сервер, ONVIF, шаблоны | [Apache-2.0](https://github.com/home-assistant/core/blob/dev/LICENSE.md) |
| [Tuya Local](https://github.com/make-all/tuya-local) | Чтение профилей устройств | [MIT](https://github.com/make-all/tuya-local/blob/main/LICENSE.md) |
| [Home Assistant Companion](https://companion.home-assistant.io/) | Уведомления и опциональный PiP | Условия версии приложения и платформы |
| [PyYAML](https://pyyaml.org/) | Локальные тесты разработчиков | [MIT](https://github.com/yaml/pyyaml/blob/main/LICENSE) |

Исходные деревья этих компонентов, их дистрибутивы и прошивки устройств в пакет не включены. Визуальный модуль взаимодействует с плеером штатного интерфейса Home Assistant. Облачные сервисы и мобильные приложения работают на условиях их правообладателей.

## Tuya Local

Для справки приводим уведомление о лицензии Tuya Local, с чьим форматом совместимы два профиля.

```text
Copyright 2018 Nik Rolls, 2026 Jason Rumney, 2022-2026 other contributors as listed in ACKNOWLEDGEMENTS.md

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

## Фотографии и интерфейс

Условия MIT проекта не распространяются на фотографии, интерфейс Home Assistant и сторонние компоненты. В галерее использованы две фотографии, для которых на страницах Wikimedia Commons указана лицензия [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

- RV100 в демонстрации — Laura Lee Moreau, 2016, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Laura_Lee_Moreau_2016_%28Unsplash%29.jpg) · [Unsplash](https://unsplash.com/photos/-FpPX9bvcN4).
- VRC400 в демонстрации — Wayne Evans, 2016, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Adult-baby-bed-225744.jpg) · [Pexels](https://www.pexels.com/photo/baby-holding-human-finger-225744/).

CC0 касается авторских и смежных прав. Отдельные согласия на использование изображения людей не проверялись. Для повторного использования оцените права на изображение и применимое законодательство. Люди на фотографиях не связаны с проектом.

На скриншотах показан [интерфейс Home Assistant](https://github.com/home-assistant/frontend) (Apache-2.0) с демонстрационными данными и карточками проекта. Некоторые элементы показаны со стилями card-mod. Код card-mod в проект не входит.

Интеграция «Видеоняни Ramili» использует Segno 1.6.6 (Lars Heuer, BSD-3-Clause) для QR-кода, а также доступные в окружении HA библиотеки aiohttp и cryptography. Их код в проект не включён. Привязка зависит от веб-портала Smart Life. Поддержка этого способа третьими сторонами и его доступность в будущем не гарантируются. Встроенные мелодии проигрывает сама камера. Аудиофайлы и прошивки не распространяются.
