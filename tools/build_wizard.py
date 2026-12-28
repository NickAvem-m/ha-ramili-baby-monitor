"""Build the self-contained HTML installer from the ZIP builder's exact file list.

    python tools/build_wizard.py --output ../setup.html
"""

import argparse
import base64
import hashlib
from html import escape
import json
from pathlib import Path

if __package__:
    from .build_install import ROOT, _check_path, install_files
else:
    from build_install import ROOT, _check_path, install_files


def build_wizard(output, *, root=ROOT):
    """Embed the reviewed artifacts in a new file without copying a source tree."""
    output = Path(output).absolute()
    _check_path(output)
    if output.suffix.lower() != ".html":
        raise ValueError("Output must have an .html extension")

    template = (root / "tools" / "install.html").read_text(encoding="utf-8")
    marker = '<script id="kit" type="application/json">{}</script>'
    license_marker = "<!-- LICENSE -->"
    if template.count(marker) != 1 or template.count(license_marker) != 1:
        raise ValueError("Unexpected installer template")

    license_path = root / "LICENSE"
    _check_path(license_path)
    license_text = license_path.read_text(encoding="utf-8")
    if not license_text.strip():
        raise ValueError("Empty LICENSE")
    template = template.replace(license_marker, escape(license_text, quote=False))

    files = {}
    for name, path in install_files(root).items():
        raw = path.read_bytes()
        if not raw:
            raise ValueError(f"Empty source: {name}")
        files[name] = {
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": base64.b64encode(raw).decode("ascii"),
        }
    payload = json.dumps(files, separators=(",", ":"), sort_keys=True).replace("<", "\\u003c")
    html = template.replace(marker, marker.replace("{}", payload))
    with output.open("xb") as target:
        target.write(html.encode("utf-8"))
    return list(files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New HTML file in an existing folder")
    args = parser.parse_args()
    try:
        names = build_wizard(args.output)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"{args.output} ({len(names)} files)")
