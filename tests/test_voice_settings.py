"""Tests für die Einstellungen der Sprecherstimme (Dienst und Google-Schlüssel)."""

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "studio-app"))

from voice_settings import VoiceSettings, VoiceSettingsError  # noqa: E402

KEY = "AIza" + "x" * 35


class VoiceSettingsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.settings = VoiceSettings(self.dir, system_environment={})

    def test_default_is_the_free_service_without_key(self):
        self.assertEqual(self.settings.status(), {"service": "edge", "language": "", "voice": "", "has_key": False, "key_source": None})
        self.assertEqual(self.settings.environment(), {"CMG_TTS_DIENST": "edge"})

    def test_key_is_stored_but_never_reported(self):
        status = self.settings.update(service="google", google_key="  " + KEY + "\n")
        self.assertEqual(status, {"service": "google", "language": "", "voice": "", "has_key": True, "key_source": "studio"})
        self.assertNotIn(KEY, json.dumps(status))
        self.assertEqual(self.settings.environment(), {"CMG_TTS_DIENST": "google", "GEMINI_API_KEY": KEY})
        # Ein neu gestartetes Studio liest dieselbe Datei.
        self.assertTrue(VoiceSettings(self.dir, system_environment={}).status()["has_key"])

    @unittest.skipIf(os.name == "nt", "Dateirechte gibt es so nur unter macOS und Linux")
    def test_key_file_is_private(self):
        self.settings.update(google_key=KEY)
        self.assertEqual(stat.S_IMODE((self.dir / "voice.json").stat().st_mode), 0o600)

    def test_google_needs_a_key(self):
        with self.assertRaises(VoiceSettingsError):
            self.settings.update(service="google")
        self.assertEqual(self.settings.status()["service"], "edge")

    def test_key_from_the_computer_settings_counts(self):
        settings = VoiceSettings(self.dir, system_environment={"GEMINI_API_KEY": KEY})
        self.assertEqual(settings.update(service="google")["key_source"], "system")
        # Der Schlüssel des Computers wird nicht kopiert; die KI erbt ihn ohnehin aus der Umgebung.
        self.assertEqual(settings.environment(), {"CMG_TTS_DIENST": "google"})

    def test_invalid_input_is_rejected_and_changes_nothing(self):
        self.settings.update(google_key=KEY)
        for bad in ("kurz", KEY + " mit Leerzeichen", "x" * 300, 12345, KEY + "\nZeile"):
            with self.assertRaises(VoiceSettingsError):
                self.settings.update(google_key=bad)
        with self.assertRaises(VoiceSettingsError):
            self.settings.update(service="unbekannt")
        self.assertEqual(self.settings.environment()["GEMINI_API_KEY"], KEY)

    def test_removing_the_key_while_google_is_selected_needs_another_service(self):
        self.settings.update(service="google", google_key=KEY)
        with self.assertRaises(VoiceSettingsError):
            self.settings.update(google_key="")
        status = self.settings.update(service="edge", google_key="")
        self.assertEqual(status, {"service": "edge", "language": "", "voice": "", "has_key": False, "key_source": None})
        self.assertNotIn(KEY, (self.dir / "voice.json").read_text(encoding="utf-8"))

    def test_language_is_stored_and_passed_to_the_tools(self):
        self.assertEqual(self.settings.update(language="en-US")["language"], "en-US")
        self.assertEqual(VoiceSettings(self.dir, system_environment={}).environment(),
                         {"CMG_TTS_DIENST": "edge", "CMG_TTS_SPRACHE": "en-US"})
        self.assertEqual(self.settings.update(language="")["language"], "")
        self.assertEqual(self.settings.environment(), {"CMG_TTS_DIENST": "edge"})
        with self.assertRaises(VoiceSettingsError):
            self.settings.update(language="fr-FR")

    def test_failed_save_is_reported_as_a_clear_message(self):
        from unittest import mock
        with mock.patch("voice_settings.os.replace", side_effect=PermissionError("gesperrt")):
            with self.assertRaises(VoiceSettingsError):
                self.settings.update(service="edge")

    def test_damaged_file_falls_back_to_defaults(self):
        (self.dir / "voice.json").write_text('{"service": "x", "google_key": ["a"]}', encoding="utf-8")
        self.assertEqual(self.settings.status(), {"service": "edge", "language": "", "voice": "", "has_key": False, "key_source": None})
        (self.dir / "voice.json").write_text("kein json", encoding="utf-8")
        self.assertEqual(self.settings.status()["service"], "edge")


    def test_voice_is_stored_passed_on_and_reset_with_service_or_language(self):
        self.assertEqual(self.settings.update(voice="de-DE-ConradNeural")["voice"], "de-DE-ConradNeural")
        self.assertEqual(self.settings.environment()["CMG_TTS_STIMME"], "de-DE-ConradNeural")
        self.assertEqual(self.settings.update(language="en-US")["voice"], "", "Stimmen gehören zu einer Sprache")
        self.settings.update(voice="en-US-GuyNeural")
        self.assertEqual(self.settings.update(language="en-US")["voice"], "en-US-GuyNeural", "gleiche Sprache")
        self.assertEqual(self.settings.update(service="google", google_key=KEY)["voice"], "")
        self.assertNotIn("CMG_TTS_STIMME", self.settings.environment())
        self.assertEqual(self.settings.update(service="google", voice="Kore")["voice"], "Kore")
        self.assertEqual(self.settings.update(voice="")["voice"], "")

    def test_voice_names_with_odd_characters_are_rejected(self):
        for wrong in ("--out", "a b", "x;rm", "ä", "a" * 81, 5):
            with self.assertRaises(VoiceSettingsError):
                self.settings.update(voice=wrong)
        self.assertEqual(self.settings.status()["voice"], "")


if __name__ == "__main__":
    unittest.main()
