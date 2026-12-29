# Contributing to Ramili Baby Monitor

**English** · [Русский](CONTRIBUTING.md) · [Overview](README.md) · [Checks after installation](docs/en/testing.md) · [Privacy](SECURITY.en.md)

1. Include the camera model, Home Assistant Core and Tuya Local versions. For PiP issues include Android, Companion and WebView versions.
2. Describe the behavior and steps to reproduce it. Distinguish what you verified on the camera, in HA and on the phone. Substitute fictional values for personal data.
3. For code changes add a small reproducible test that runs without devices. Run the [project checks](#project-checks) locally. For documentation changes check links from both the project overview and the page. Update both language versions.
4. Keep each pull request focused on one task. Exclude user configurations, firmware, logs and third-party code without a compatible license. Describe the source and limitations of the change.

By contributing you confirm the right to distribute your work under the [MIT license](LICENSE). Keep real footage and secrets out of pull requests, including private ones.

## Project checks

Use Python 3.11 or later and Node.js. From the project root, run these checks in a dedicated Python environment.

```sh
python -m pip install "PyYAML>=6,<7"
python -B -m unittest discover -s tests -v
node tests/camera_slots.cjs
```

[HACS](https://github.com/NickAvem-m/ha-ramili-baby-monitor/actions/workflows/hacs.yml) validates catalog requirements. [Hassfest](https://github.com/NickAvem-m/ha-ramili-baby-monitor/actions/workflows/hassfest.yml) checks the manifest, integration structure and translations. Both workflows run on changes to `main` and pull requests.
