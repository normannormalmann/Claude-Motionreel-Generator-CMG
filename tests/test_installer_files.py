"""Die Installer müssen jede Datei der Studio-App mitliefern – sonst startet ein frisch installiertes Studio nicht."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "studio-app"
IGNORED_DIRS = {"__pycache__"}


def app_files():
    return {path.relative_to(APP_DIR).as_posix() for path in APP_DIR.rglob("*")
            if path.is_file() and not IGNORED_DIRS.intersection(path.relative_to(APP_DIR).parts)}


def listed_files(script, pattern, separator):
    text = (ROOT / script).read_text(encoding="utf-8")
    match = re.search(pattern, text, re.MULTILINE)
    if not match:
        raise AssertionError("Dateiliste in {} nicht gefunden".format(script))
    return {entry.strip(" '\"") for entry in match.group(1).split(separator) if entry.strip(" '\"")}


class InstallerFileTests(unittest.TestCase):
    def test_windows_installer_ships_every_app_file(self):
        self.assertEqual(listed_files("install.ps1", r"^\$AppFiles = @\((.*)\)$", ","), app_files())

    def test_unix_installer_ships_every_app_file(self):
        self.assertEqual(listed_files("install.sh", r"^APP_FILES=\((.*)\)$", None), app_files())

    def test_installers_ship_every_studio_tool(self):
        # CLAUDE.md und BEISPIEL-PROMPTS.md landen im Studio-Ordner selbst und werden eigens behandelt.
        tools = {path.name for path in (ROOT / "studio-vorlage").iterdir()
                 if path.is_file() and path.name not in ("CLAUDE.md", "BEISPIEL-PROMPTS.md")}
        self.assertEqual(listed_files("install.ps1", r"^\$ToolFiles = @\((.*)\)$", ","), tools)
        self.assertEqual(listed_files("install.sh", r"^TOOL_FILES=\((.*)\)$", None), tools)

    def test_every_installed_python_package_has_a_checked_version(self):
        # Nur Pakete aus versions.json erfasst der wöchentliche Versions-Check.
        import json
        checked = set(json.loads((ROOT / "versions.json").read_text(encoding="utf-8"))["python_packages"])
        windows = (listed_files("install.ps1", r"^\$PythonPackages = @\((.*)\)$", ",")
                   | listed_files("install.ps1", r"^\$VoicePackages = @\((.*)\)$", ","))
        unix = (listed_files("install.sh", r"^PYTHON_PACKAGES=\((.*)\)$", None)
                | listed_files("install.sh", r"^VOICE_PACKAGES=\((.*)\)$", None))
        self.assertEqual(windows, checked)
        self.assertEqual(unix, checked)

    def test_page_only_loads_scripts_that_exist(self):
        page = (APP_DIR / "static" / "index.html").read_text(encoding="utf-8")
        scripts = re.findall(r'<script src="/static/([^"]+)"', page)
        self.assertTrue(scripts)
        for name in scripts:
            self.assertIn("static/" + name, app_files())


if __name__ == "__main__":
    unittest.main()
