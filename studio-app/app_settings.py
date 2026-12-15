"""Allgemeine Einstellungen des Studios, die auf diesem Rechner gespeichert werden.

Zwei Schalter, beide standardmäßig aus: ob die KI das Internet benutzen darf (Links öffnen, im Web suchen)
und ob sie 3D-Szenen mit three.js bauen darf.
"""

import json
import os
import threading
from pathlib import Path

FILE_NAME = "settings.json"
SWITCHES = ("internet", "drei_d")
THREE_FILE = Path("tools") / "three.js"  # legt der Installer über tools/drei_d.py an


class AppSettingsError(ValueError):
    """Ungültige Eingabe, mit einer Meldung für die Oberfläche."""


class AppSettings:
    def __init__(self, data_dir, studio_dir=None):
        self.path = Path(data_dir) / FILE_NAME
        self.studio_dir = Path(studio_dir) if studio_dir else None
        self._lock = threading.Lock()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        data = data if isinstance(data, dict) else {}
        # Nur ein ausdrückliches true schaltet ein: Eine kaputte Datei darf nie etwas freigeben.
        return {name: data.get(name) is True for name in SWITCHES}

    def _shown(self, data):
        """3D gilt nur, solange der Baustein auch da ist – etwa nach einem Umzug des Studio-Ordners."""
        return dict(data, drei_d=data["drei_d"] and self.three_ready())

    def three_ready(self):
        """Liegt three.js im Studio-Ordner? Ohne die Datei kann kein 3D-Video entstehen."""
        return bool(self.studio_dir) and (self.studio_dir / THREE_FILE).is_file()

    def status(self):
        with self._lock:
            return self._shown(self._load())

    def internet(self):
        return self.status()["internet"]

    def three_d(self):
        return self.status()["drei_d"]

    def update(self, internet=None, drei_d=None):
        if internet is None and drei_d is None:
            raise AppSettingsError("Keine Einstellung angegeben.")
        if internet is not None and not isinstance(internet, bool):
            raise AppSettingsError("Unbekannte Einstellung für den Internetzugriff.")
        if drei_d is not None and not isinstance(drei_d, bool):
            raise AppSettingsError("Unbekannte Einstellung für 3D.")
        if drei_d and not self.three_ready():
            raise AppSettingsError("Der 3D-Baustein fehlt. Starte den Installer des Motion Studios erneut, "
                                   "dann lässt sich 3D einschalten.")
        changes = {name: value for name, value in (("internet", internet), ("drei_d", drei_d)) if value is not None}
        with self._lock:
            data = dict(self._load(), **changes)
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(data), encoding="utf-8")
            os.replace(temp, self.path)
            return self._shown(data)
