# Credits and third-party notices

**English** · [Русский](THIRD_PARTY_NOTICES.md) · [Overview](README.md) · [MIT](LICENSE)

The project’s code, examples, documentation and illustrations are distributed under [MIT](LICENSE) to the extent of the rights held by the authors. Device support depends on firmware.

Ramili, Home Assistant, Android, Tuya and Smart Life identify compatible products. This independent project has no affiliation with or endorsement from their manufacturers. All trademarks belong to their owners. The illustrations in `assets` were prepared for these guides. The project includes no manufacturer photographs or footage from private cameras.

## Separately installed dependencies

| Component | Purpose | Terms |
|---|---|---|
| [Home Assistant Core](https://www.home-assistant.io/) | Server, ONVIF and templates | [Apache-2.0](https://github.com/home-assistant/core/blob/dev/LICENSE.md) |
| [Tuya Local](https://github.com/make-all/tuya-local) | Device profiles | [MIT](https://github.com/make-all/tuya-local/blob/main/LICENSE.md) |
| [Home Assistant Companion](https://companion.home-assistant.io/) | Notifications and optional PiP | Applicable app and platform terms |
| [PyYAML](https://pyyaml.org/) | Developer tests | [MIT](https://github.com/yaml/pyyaml/blob/main/LICENSE) |

The package excludes these components’ source trees and distributions as well as device firmware. The frontend module interacts with the standard Home Assistant player. Cloud services and mobile apps are subject to their respective owners’ terms.

## Tuya Local

The camera profiles use the Tuya Local format. Its license notice follows.

```text
Copyright 2018 Nik Rolls, 2026 Jason Rumney, 2022-2026 other contributors as listed in ACKNOWLEDGEMENTS.md

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

## Photos and interface

The project’s MIT license excludes the photos, Home Assistant interface and third-party components. Wikimedia Commons lists both demonstration photos under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

- RV100 · Laura Lee Moreau, 2016, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Laura_Lee_Moreau_2016_%28Unsplash%29.jpg) · [Unsplash](https://unsplash.com/photos/-FpPX9bvcN4).
- VRC400 · Wayne Evans, 2016, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Adult-baby-bed-225744.jpg) · [Pexels](https://www.pexels.com/photo/baby-holding-human-finger-225744/).

CC0 addresses copyright and related rights. Separate permission to use people’s likenesses has not been verified. Assess image rights and applicable law before reuse. The people in the photographs have no affiliation with this project.

Screenshots show the [Home Assistant frontend](https://github.com/home-assistant/frontend) (Apache-2.0), sample data and project cards. Some elements use card-mod styling. The package excludes card-mod code.

Ramili Baby Monitor uses Segno 1.6.6 (Lars Heuer, BSD-3-Clause) for QR codes and the aiohttp and cryptography libraries available in HA. The package excludes their code. Linking depends on the Smart Life web portal. Third-party support and future availability of this method are not guaranteed. The camera plays its built-in melodies. The project distributes no audio files or firmware.
