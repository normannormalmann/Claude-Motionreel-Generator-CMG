"""Einstellungen für die Sprecherstimme: Dienst, Sprache und der Google-Schlüssel.

Der Schlüssel liegt nur auf diesem Rechner in einer Datei, die allein der eigene Benutzer
lesen darf. Er wird nie an den Browser zurückgegeben – nur, ob einer hinterlegt ist.
"""

import json
import os
import re
import threading
from pathlib import Path

FILE_NAME = "voice.json"
SERVICES = ("edge", "google")
DEFAULT_SERVICE = "edge"
SERVICE_VARIABLE = "CMG_TTS_DIENST"
GOOGLE_KEY_VARIABLE = "GEMINI_API_KEY"
LANGUAGE_VARIABLE = "CMG_TTS_SPRACHE"
VOICE_VARIABLE = "CMG_TTS_STIMME"
# Leer bedeutet: Die Stimme richtet sich nach der Sprache des Sprechertexts.
LANGUAGES = ("", "de-DE", "en-US")
# Leer bedeutet: die Standardstimme des Dienstes. Namen landen als Argument im Aufruf – nur harmlose Zeichen.
VOICE_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,79}")
# Google-Schlüssel bestehen aus Buchstaben, Ziffern, "-" und "_". Alles andere ist ein Tippfehler.
KEY_PATTERN = re.compile(r"[A-Za-z0-9_-]{20,200}")


class VoiceSettingsError(ValueError):
    """Ungültige Eingabe, mit einer Meldung für die Oberfläche."""


class VoiceSettings:
    def __init__(self, data_dir, system_environment=None):
        self.path = Path(data_dir) / FILE_NAME
        self._system = os.environ if system_environment is None else system_environment
        self._lock = threading.Lock()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        data = data if isinstance(data, dict) else {}
        service = data.get("service") if data.get("service") in SERVICES else DEFAULT_SERVICE
        key = data.get("google_key")
        key = key if isinstance(key, str) and KEY_PATTERN.fullmatch(key) else ""
        language = data.get("language") if data.get("language") in LANGUAGES else ""
        voice = data.get("voice")
        voice = voice if isinstance(voice, str) and VOICE_PATTERN.fullmatch(voice) else ""
        return {"service": service, "google_key": key, "language": language, "voice": voice}

    def _save(self, data):
        """Legt die Datei gleich mit engen Rechten an, damit der Schlüssel nie für andere lesbar ist."""
        temp = self.path.with_suffix(".tmp")
        descriptor = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as target:
            json.dump(data, target)
        os.replace(temp, self.path)

    def _key_source(self, data):
        if data["google_key"]:
            return "studio"
        return "system" if self._system.get(GOOGLE_KEY_VARIABLE) else None

    def status(self):
        """Was die Oberfläche wissen darf – ohne den Schlüssel selbst."""
        with self._lock:
            data = self._load()
        source = self._key_source(data)
        return {"service": data["service"], "language": data["language"], "voice": data["voice"],
                "has_key": source is not None, "key_source": source}

    def update(self, service=None, google_key=None, language=None, voice=None):
        """Ändert Dienst, Sprache, Stimme und/oder Schlüssel. Ein leerer Schlüssel löscht den hinterlegten."""
        with self._lock:
            data = self._load()
            if google_key is not None:
                key = google_key.strip() if isinstance(google_key, str) else None
                if key is None or (key and not KEY_PATTERN.fullmatch(key)):
                    raise VoiceSettingsError("Das sieht nicht nach einem Google-Schlüssel aus. Bitte den "
                                             "Schlüssel vollständig und ohne Leerzeichen einfügen.")
                data["google_key"] = key
            if language is not None:
                if language not in LANGUAGES:
                    raise VoiceSettingsError("Unbekannte Sprache für die Sprecherstimme.")
                if language != data["language"]:
                    data["voice"] = ""  # Stimmen gehören zu einer Sprache
                data["language"] = language
            if service is not None:
                if service not in SERVICES:
                    raise VoiceSettingsError("Unbekannter Dienst für die Sprecherstimme.")
                if service != data["service"]:
                    data["voice"] = ""  # jeder Dienst hat eigene Stimmen
                data["service"] = service
            if voice is not None:
                if not isinstance(voice, str) or (voice and not VOICE_PATTERN.fullmatch(voice)):
                    raise VoiceSettingsError("Unbekannte Stimme.")
                data["voice"] = voice
            if data["service"] == "google" and self._key_source(data) is None:
                raise VoiceSettingsError("Für die Google-Stimme wird ein API-Schlüssel gebraucht. "
                                         "Bitte zuerst den Schlüssel eintragen.")
            try:
                self._save(data)
            except OSError:
                raise VoiceSettingsError("Die Einstellung ließ sich nicht speichern. Bitte erneut versuchen.")
        return self.status()

    def environment(self):
        """Umgebungsvariablen für die KI-Werkzeuge (tools/sprecher.py liest sie)."""
        with self._lock:
            data = self._load()
        variables = {SERVICE_VARIABLE: data["service"]}
        if data["language"]:
            variables[LANGUAGE_VARIABLE] = data["language"]
        if data["voice"]:
            variables[VOICE_VARIABLE] = data["voice"]
        if data["google_key"]:
            variables[GOOGLE_KEY_VARIABLE] = data["google_key"]
        return variables
