"""Build an offline Home Assistant overlay ZIP from a reviewed list of files.

Run python tools/build_install.py --output custom.zip
Use --model RV100 or --model VRC400 for a single camera and --without-integration
to omit Ramili Baby Monitor. Inspect existing files before extracting.
"""

import argparse
from io import BytesIO
from pathlib import Path
import stat
from zipfile import ZIP_STORED, ZipFile, ZipInfo


ROOT = Path(__file__).absolute().parents[1]
MODELS = ("RV100", "VRC400", "both")
# Review new integration files before adding them. Never package whole folders.
INTEGRATION_FILES = (
    "__init__.py",
    "alert_options.py",
    "camera_slots.py",
    "config_flow.py",
    "dashboard_views.py",
    "monitor_options.py",
    "monitoring.py",
    "presets.py",
    "readiness.py",
    "frontend.py",
    "icons/battery.png",
    "icons/cry.png",
    "icons/motion.png",
    "icons/ring.png",
    "icons/sound.png",
    "events.py",
    "select.py",
    "recipients.py",
    "manifest.json",
    "pairing.py",
    "panel.js",
    "profile_guard.py",
    "ramili-pip.js",
    "ramili-ptz.js",
    "ptz.py",
    "mobile_actions.py",
    "video_watch.py",
    "roles.py",
    "ramili-talk.js",
    "settings.py",
    "strings.json",
    "translations/en.json",
    "translations/ru.json",
    "transport.py",
)
# Keep old build scripts and command lines usable.
TALK_FILES = INTEGRATION_FILES


def _check_path(path):
    for part in (*reversed(path.parents), path):
        if part.is_symlink() or (hasattr(part, "is_junction") and part.is_junction()):
            raise ValueError(f"Refusing a linked path: {part}")


def install_files(root, model="both", without_integration=False, *, without_talk=False):
    """Return a mapping of ZIP member names to regular source files."""
    without_integration = without_integration or without_talk
    if model not in MODELS:
        raise ValueError(f"Unknown model: {model}")
    root = Path(root).absolute()
    files = {}

    def add(source, destination=None, *, optional=False):
        path = root / source
        _check_path(path)
        if optional and not path.exists():
            return
        if not path.is_file():
            raise ValueError(f"Missing regular file: {source}")
        member = destination or source
        if member in files:
            raise ValueError(f"Duplicate ZIP member: {member}")
        files[member] = path

    def add_profile(name):
        source = "profiles/" + name
        add(source, "custom_components/tuya_local/devices/" + name)
        if not without_integration:
            add(source, "custom_components/ramili_talk/" + source)

    add("blueprints/automation/ramili/event-alert.yaml")
    add("www/ramili-pip.js")
    add("www/ramili-panel.js", optional=True)
    if model in ("RV100", "both"):
        add_profile("ramili_rv100.yaml")
        add("blueprints/script/ramili/ptz_step.yaml")
        add("blueprints/script/ramili/ptz_pad.yaml")
        add("www/ramili-ptz.js", optional=True)
    if model in ("VRC400", "both"):
        add_profile("ramili_vrc400.yaml")
        add("blueprints/automation/ramili/low-battery.yaml")
    if not without_integration:
        for name in INTEGRATION_FILES:
            add("custom_components/ramili_talk/" + name)
    return dict(sorted(files.items()))


def build_install(output, model="both", without_integration=False, *, root=ROOT, without_talk=False):
    """Write a new ZIP and return its ordered member names."""
    output = Path(output).absolute()
    _check_path(output)
    if output.suffix.lower() != ".zip":
        raise ValueError("Output must have a .zip extension")
    files = install_files(root, model, without_integration or without_talk)
    # A fixed timestamp, permissions and uncompressed bytes keep the archive
    # identical across source checkouts and different compression libraries.
    buf = BytesIO()
    with ZipFile(buf, "w", compression=ZIP_STORED) as archive:
        for name, path in files.items():
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(entry, path.read_bytes())
    # Exclusive creation also rejects existing files and dangling links.
    with output.open("xb") as target:
        target.write(buf.getbuffer())
    return list(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New ZIP file in an existing folder")
    parser.add_argument("--model", choices=MODELS, default="both", help="Camera selection (default: both)")
    parser.add_argument(
        "--without-integration", "--without-talk", dest="without_integration",
        action="store_true", help="Omit the Ramili Baby Monitor integration",
    )
    args = parser.parse_args()
    try:
        names = build_install(args.output, args.model, args.without_integration)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"{args.output} ({len(names)} files)")
    print(*names, sep="\n")


if __name__ == "__main__":
    main()
