"""Fortschritt eines Auftrags: Arbeitsschritte der KI einer Phase zuordnen, Render-Fortschritt mitlesen."""

import json
import re
import time
from pathlib import Path

# Reihenfolge der Phasen, wie die Oberfläche sie zeigt. "plan" gilt ab dem Start eines Auftrags.
PHASES = ("plan", "stimme", "bauen", "pruefen", "rendern")
PROGRESS_VARIABLE = "CMG_FORTSCHRITT"  # tools/rendern.py schreibt seinen Fortschritt in diese Datei
PROGRESS_FILE = "fortschritt.json"
# Ältere Meldungen stammen von einem abgebrochenen Lauf. Beim Kodieren und Mischen meldet sich
# tools/rendern.py nicht mehr; das darf bei einer finalen Version einige Minuten dauern.
FRESH_SECONDS = {"bilder": 20, "kodieren": 600}
MAX_FRAMES = 10_000_000
STUDIO_TOOL = re.compile(r"\b(sprecher|pruefen|rendern)\.py[\"']?(?:\s+(\w+))?")
COMMAND_PARTS = re.compile(r"&&|\|\||[;|\n]")
# Wer ein Werkzeug nur liest oder nach seiner Hilfe fragt, führt es nicht aus.
READ_ONLY = re.compile(r"^\s*(cat|type|grep|rg|head|tail|sed|less|more|ls|wc|Get-Content|Select-String)\b|\s(--help|-h)\b",
                       re.IGNORECASE)
# (Werkzeug, Befehl) → (verständliche Zeile, Phase). None als Befehl gilt für jeden Aufruf des Werkzeugs.
TOOL_STEPS = {
    ("sprecher", "pruefen"): ("Prüft den Sprechertext", "stimme"),
    ("sprecher", "sprechen"): ("Erzeugt die Sprecherstimme", "stimme"),
    ("sprecher", "stimmen"): ("Sucht eine passende Stimme", "stimme"),
    ("sprecher", "mischen"): ("Unterlegt den Ton", "rendern"),
    ("pruefen", "code"): ("Prüft den Quelltext der Animation", "pruefen"),
    ("pruefen", "bild"): ("Prüft die Bilder der Animation", "pruefen"),
    ("pruefen", "video"): ("Prüft das fertige Video", "pruefen"),
    ("rendern", None): ("Rendert das Video", "rendern"),
}
BUILD_SUFFIXES = (".html", ".css", ".js", ".svg")
SCRIPT_NAME = "sprechertext.txt"


def describe_command(command):
    """Erkennt Aufrufe der Studio-Werkzeuge. Gibt (Zeile, Phase) zurück – oder None bei anderen Befehlen."""
    found = None
    # Bei verketteten Befehlen zählt der letzte – außer es wird gerendert: Das dauert am längsten,
    # auch wenn davor oder danach noch geprüft wird.
    for part in COMMAND_PARTS.split(str(command)):
        match = None if READ_ONLY.search(part) else STUDIO_TOOL.search(part)
        if not match:
            continue
        step = TOOL_STEPS.get((match.group(1), match.group(2))) or TOOL_STEPS.get((match.group(1), None))
        if match.group(1) == "rendern":
            return step
        found = step or found
    return found


def file_phase(path):
    """Phase, zu der das Schreiben einer Datei gehört (oder None)."""
    name = Path(str(path)).name.lower()
    if name == SCRIPT_NAME:
        return "stimme"
    return "bauen" if name.endswith(BUILD_SUFFIXES) else None


def step_item(label, detail, phase=None):
    """Eintrag für einen Arbeitsschritt im Gespräch; die Phase steuert die Fortschrittsanzeige."""
    item = {"kind": "tool", "text": label, "detail": detail}
    return dict(item, phase=phase) if phase in PHASES else item


class RenderProgress:
    """Liest mit, wie weit tools/rendern.py ist. Die Datei liegt bei den Daten der App, nicht im Studio-Ordner."""

    def __init__(self, data_dir, clock=time.time):
        self.path = Path(data_dir) / PROGRESS_FILE
        self.clock = clock

    def environment(self):
        return {PROGRESS_VARIABLE: str(self.path)}

    def clear(self):
        try:
            self.path.unlink()
        except OSError:
            pass

    def read(self):
        """Aktueller Stand als {"step", "done", "total"} – oder None, wenn gerade nichts rendert."""
        try:
            age = self.clock() - self.path.stat().st_mtime
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        step, done, total = data.get("schritt"), data.get("fertig"), data.get("gesamt")
        numbers_ok = all(isinstance(value, int) and not isinstance(value, bool) for value in (done, total))
        if step not in FRESH_SECONDS or not numbers_ok or not 0 <= done <= total <= MAX_FRAMES or total == 0:
            return None
        if age > FRESH_SECONDS[step]:
            return None
        return {"step": step, "done": done, "total": total}
