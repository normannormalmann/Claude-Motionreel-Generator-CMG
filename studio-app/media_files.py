"""Dateien im Studio-Ordner: Auflisten, sichere Namen, Uploads, Byte-Bereiche."""

import json
import math
import os
import re
from pathlib import Path
from urllib.parse import quote, unquote

# Bewusst ohne SVG/HTML: Diese könnten im Browser Skripte ausführen.
MEDIA_TYPES = {
    ".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
    ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".aac": "audio/aac",
    ".ttf": "font/ttf", ".otf": "font/otf", ".woff2": "font/woff2",
}
MEDIA_ROOTS = ("exports", "assets", "Marken")
# Arbeitsdateien der KI in einem Markenprojekt (HTML, Ton, Texturen) gehören nicht in die Galerie.
HIDDEN_SUBFOLDERS = ("quellen",)
MAX_MEDIA_FILES = 80
MAX_NAME_LENGTH = 120
CHUNK_SIZE = 64 * 1024
# Offene Bereiche ("bytes=0-") liefern wir nur stückweise. Safari liest bei Videos nur die Kopfdaten und lässt
# die Verbindung danach offen; mit ganzen Dateien wären so schnell alle Verbindungen zum Studio belegt.
MAX_OPEN_RANGE_BYTES = 2 * 1024 * 1024
UNSAFE_CHARACTERS = re.compile(r"[^\w.\- ]")
WINDOWS_DEVICE_NAMES = {"CON", "PRN", "AUX", "NUL"} | {"{}{}".format(p, n) for p in ("COM", "LPT") for n in range(1, 10)}
RANGE_PATTERN = re.compile(r"bytes=(\d*)-(\d*)$")
# Szenen eines Videos für die Zeitleiste: tools/rendern.py legt sie als <name>.szenen.json neben das Video.
SCENES_SUFFIX = ".szenen.json"
MAX_SCENES_BYTES = 200 * 1024
MAX_SCENES = 60
MAX_SCENE_NAME = 80
MAX_SCENE_SPOKEN = 400
MAX_SCENE_TEXTS = 12
MAX_SCENE_TEXT = 80
MAX_VIDEO_SECONDS = 3600


class UploadError(Exception):
    """Upload konnte nicht vollständig gespeichert werden."""


def _number(value):
    """Eine endliche Zahl oder None – auch für NaN, Unendlich und Zahlen, die nicht in eine Kommazahl passen."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def _strings(values, limit, count):
    values = values if isinstance(values, list) else []
    return [value[:limit] for value in values if isinstance(value, str) and value][:count]


def read_scenes(video_path):
    """Szenen eines Videos: (Länge, [{name, start, end, spoken, texts}]) – oder None ohne brauchbare Szenendatei.

    Die Datei schreibt die KI über tools/rendern.py; ihr Inhalt wird deshalb wie fremde Eingabe geprüft und gekürzt.
    """
    path = video_path.with_name(video_path.stem + SCENES_SUFFIX)
    try:
        if path.stat().st_size > MAX_SCENES_BYTES:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    data = data if isinstance(data, dict) else {}
    duration = _number(data.get("dauer"))
    if duration is None or not 0 < duration <= MAX_VIDEO_SECONDS or not isinstance(data.get("szenen"), list):
        return None
    scenes = []
    for entry in data["szenen"][:MAX_SCENES]:
        entry = entry if isinstance(entry, dict) else {}
        start, end = _number(entry.get("start")), _number(entry.get("ende"))
        if not isinstance(entry.get("name"), str) or not entry["name"].strip() or start is None or end is None:
            continue
        start, end = max(0.0, start), min(end, duration)
        if end <= start or (scenes and start < scenes[-1]["end"]):
            continue
        scenes.append({"name": entry["name"][:MAX_SCENE_NAME], "start": start, "end": end,
                       "spoken": _strings(entry.get("sprechertext"), MAX_SCENE_SPOKEN, MAX_SCENES),
                       "texts": _strings(entry.get("texte"), MAX_SCENE_TEXT, MAX_SCENE_TEXTS)})
    return (duration, scenes) if scenes else None


def list_media(studio_dir, root, subdir=None, top_level_only=False, hidden=()):
    """Neueste Mediendateien in root – oder nur in dessen Unterordner subdir (z. B. eines Gesprächs).

    hidden: Unterordner, die nicht erscheinen (z. B. die Arbeitsdateien eines Markenprojekts)."""
    base = Path(studio_dir) / root
    url_prefix = root
    if subdir:
        base = base / subdir
        url_prefix = "{}/{}".format(root, quote(subdir))
    if not base.is_dir():
        return []
    candidates = base.glob("*") if top_level_only else base.rglob("*")
    files = [p for p in candidates if p.is_file() and p.suffix.lower() in MEDIA_TYPES
             and p.relative_to(base).parts[0] not in hidden]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    result = []
    for path in files[:MAX_MEDIA_FILES]:
        relative = path.relative_to(base).as_posix()
        stat = path.stat()
        entry = {
            "name": relative,
            "url": "/media/{}/{}".format(url_prefix, quote(relative)),
            "type": MEDIA_TYPES[path.suffix.lower()].split("/")[0],
            "size": stat.st_size,
            "modified": stat.st_mtime,
        }
        scenes = read_scenes(path) if entry["type"] == "video" else None
        if scenes:
            entry["duration"], entry["scenes"] = scenes
        result.append(entry)
    return result


def safe_upload_name(raw_name):
    """Nur der reine Dateiname, ohne Pfade, versteckte Dateien oder Windows-Gerätenamen."""
    name = UNSAFE_CHARACTERS.sub("_", Path(unquote(raw_name or "")).name).strip()
    if not name or name.startswith("."):
        return None
    if name.split(".")[0].strip().upper() in WINDOWS_DEVICE_NAMES:
        return None
    return name[:MAX_NAME_LENGTH]


def resolve_media(studio_dir, url_path):
    """Löst /media/<root>/<datei> auf – nur innerhalb des jeweiligen Ordners."""
    parts = url_path.split("/", 3)  # ["", "media", root, rest]
    if len(parts) != 4 or parts[2] not in MEDIA_ROOTS:
        return None
    base = (Path(studio_dir) / parts[2]).resolve()
    candidate = (base / unquote(parts[3])).resolve()
    try:
        candidate.relative_to(base)
    except ValueError:
        return None
    if not candidate.is_file() or candidate.suffix.lower() not in MEDIA_TYPES:
        return None
    return candidate


def parse_range(header, size):
    """Gibt (start, ende, teilweise) zurück oder None, wenn der Bereich ungültig ist."""
    match = RANGE_PATTERN.match(header or "")
    if not match or not (match.group(1) or match.group(2)):
        return 0, size - 1, False
    if match.group(1):
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else start + MAX_OPEN_RANGE_BYTES - 1
        end = min(end, size - 1)
    else:
        start, end = max(0, size - int(match.group(2))), size - 1
    if start > end:
        return None
    return start, end, True


def save_upload(stream, length, target):
    """Schreibt erst in eine temporäre Datei; bei Abbruch bleibt die alte Datei unverändert."""
    temp = target.with_name(target.name + ".upload")
    remaining = length
    try:
        with open(temp, "wb") as handle:
            while remaining > 0:
                chunk = stream.read(min(CHUNK_SIZE, remaining))
                if not chunk:
                    break
                handle.write(chunk)
                remaining -= len(chunk)
        if remaining > 0:
            raise UploadError("Upload unvollständig")
        os.replace(temp, target)
    finally:
        if temp.exists():
            temp.unlink()
