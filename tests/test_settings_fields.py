"""Offline checks for HA camera and alert form submissions."""

from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "Node.js is optional for the card test")
class SettingsFields(unittest.TestCase):
    def test_round_trip(self):
        subprocess.run(["node", str(Path(__file__).with_name("settings_fields.mjs"))],
                       check=True, timeout=15)

    def test_editor_navigation(self):
        subprocess.run(["node", str(Path(__file__).with_name("settings_window.mjs"))],
                       check=True, timeout=15)
