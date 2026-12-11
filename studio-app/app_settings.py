"""Allgemeine Einstellungen des Studios, die auf diesem Rechner gespeichert werden.

Bisher eine: ob die KI das Internet benutzen darf (Links öffnen, im Web suchen). Standard ist aus.
"""

import json
import os
import threading
from pathlib import Path

FILE_NAME = "settings.json"


class AppSettingsError(ValueError):
    """Ungültige Eingabe, mit einer Meldung für die Oberfläche."""


class AppSettings:
    def __init__(self, data_dir):
        self.path = Path(data_dir) / FILE_NAME
        self._lock = threading.Lock()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        data = data if isinstance(data, dict) else {}
        # Nur ein ausdrückliches true schaltet ein: Eine kaputte Datei darf den Zugriff nie öffnen.
        return {"internet": data.get("internet") is True}

    def status(self):
        with self._lock:
            return self._load()

    def internet(self):
        return self.status()["internet"]

    def update(self, internet):
        if not isinstance(internet, bool):
            raise AppSettingsError("Unbekannte Einstellung für den Internetzugriff.")
        with self._lock:
            data = dict(self._load(), internet=internet)
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(data), encoding="utf-8")
            os.replace(temp, self.path)
            return data
