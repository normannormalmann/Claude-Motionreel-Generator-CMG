"""Stimmenliste und Hörprobe für die Einstellungen: ruft tools/sprecher.py aus dem Studio-Ordner auf."""

import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import platform_support as ps

TOOL = ("tools", "sprecher.py")
LIST_TIMEOUT_SECONDS = 30
SAMPLE_TIMEOUT_SECONDS = 90
LIST_CACHE_SECONDS = 3600
MAX_VOICES = 400
MAX_SAMPLE_BYTES = 5 * 1024 * 1024
VOICE_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,79}")
# Sprache der Oberfläche → Sprache der Stimme, wenn im Studio keine feste Sprache gewählt ist.
UI_LANGUAGES = {"de": "de-DE", "en": "en-US"}
ERROR_PREFIX = "FEHLER "


class VoiceToolError(Exception):
    """Stimmenliste oder Hörprobe hat nicht geklappt; die Meldung ist für die Oberfläche gedacht."""


class SampleBusyError(Exception):
    """Es wird gerade schon eine Hörprobe erzeugt."""


def spoken_language(setting, ui_language):
    """Feste Sprache aus den Einstellungen, sonst die Sprache der Oberfläche."""
    return setting or UI_LANGUAGES.get(ui_language if isinstance(ui_language, str) else "", UI_LANGUAGES["de"])


def valid_voice(name):
    return isinstance(name, str) and bool(VOICE_PATTERN.fullmatch(name))


class VoiceTools:
    def __init__(self, studio_dir, run=subprocess.run, clock=time.time):
        self.tool = Path(studio_dir).joinpath(*TOOL)
        self._run = run
        self._clock = clock
        self._lists = {}
        self._sample_lock = threading.Lock()

    def _call(self, arguments, environment, timeout):
        if not self.tool.is_file():
            raise VoiceToolError("Das Werkzeug für die Sprecherstimme fehlt. Bitte den Installer erneut starten.")
        try:
            result = self._run([sys.executable, str(self.tool)] + arguments, capture_output=True, timeout=timeout,
                               env=dict(ps.tool_environment(), **environment), stdin=subprocess.DEVNULL,
                               **ps.hidden_process_flags())
        except subprocess.TimeoutExpired:
            raise VoiceToolError("Der Dienst für die Sprecherstimme antwortet nicht. Bitte später erneut versuchen.")
        except OSError:
            raise VoiceToolError("Das Werkzeug für die Sprecherstimme ließ sich nicht starten.")
        output = result.stdout.decode("utf-8", "replace")
        if result.returncode != 0:
            errors = [line[len(ERROR_PREFIX):] for line in output.splitlines() if line.startswith(ERROR_PREFIX)]
            raise VoiceToolError(errors[-1][:400] if errors else "Die Sprecherstimme meldet einen Fehler.")
        return output

    def voices(self, service, language, environment):
        """Stimmen des Dienstes für eine Sprache: [{"name", "gender"}]. Die Liste wird eine Stunde gemerkt."""
        key = (service, language.split("-")[0].lower())
        cached = self._lists.get(key)
        if cached and self._clock() - cached[0] < LIST_CACHE_SECONDS:
            return cached[1]
        output = self._call(["stimmen", "--json", "--dienst", service, "--sprache", language], environment,
                            LIST_TIMEOUT_SECONDS)
        try:
            entries = json.loads(output)
        except ValueError:
            raise VoiceToolError("Die Stimmenliste ließ sich nicht lesen.")
        voices = [{"name": entry["name"], "gender": str(entry.get("gender", ""))[:20]}
                  for entry in (entries if isinstance(entries, list) else [])
                  if isinstance(entry, dict) and valid_voice(entry.get("name"))][:MAX_VOICES]
        if voices:  # eine leere Liste ist ein Aussetzer, kein Stand, den man sich eine Stunde merkt
            self._lists[key] = (self._clock(), voices)
        return voices

    def sample(self, service, voice, language, environment):
        """Ein kurzer Satz mit der gewählten Stimme als WAV-Daten."""
        if voice and not valid_voice(voice):
            raise VoiceToolError("Unbekannte Stimme.")
        if not self._sample_lock.acquire(blocking=False):
            raise SampleBusyError()
        try:
            with tempfile.TemporaryDirectory(prefix="cmg-probe-") as folder:
                target = Path(folder) / "probe.wav"
                arguments = ["probe", "--out", str(target), "--dienst", service, "--sprache", language]
                self._call(arguments + (["--stimme", voice] if voice else []), environment, SAMPLE_TIMEOUT_SECONDS)
                if not target.is_file() or not 0 < target.stat().st_size <= MAX_SAMPLE_BYTES:
                    raise VoiceToolError("Die Hörprobe ließ sich nicht erzeugen.")
                return target.read_bytes()
        finally:
            self._sample_lock.release()
