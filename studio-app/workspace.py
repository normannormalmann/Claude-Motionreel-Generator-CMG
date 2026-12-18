"""Marken und Projekte im Studio-Ordner.

Ohne Marke („Allgemein“) bleibt alles wie in früheren Versionen: eigene Dateien in assets, Ergebnisse in
exports/<Projekt>, Quelldateien in projekte/<Projekt>. Eine Marke hält alles an einer Stelle:

    Marken/<Marke>/Dateien/              Logos, Bilder, Musik, Markenprofil marke.json
    Marken/<Marke>/<Projekt>/            fertige Videos
    Marken/<Marke>/<Projekt>/quellen/    Arbeitsdateien der KI (HTML, Ton, Skripte)
"""

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

BRANDS_DIR = "Marken"
FILES_DIR = "Dateien"
SOURCES_DIR = "quellen"
GENERAL_FILES, GENERAL_RESULTS, GENERAL_SOURCES = "assets", "exports", "projekte"
MAX_NAME = 40
NAME_PATTERN = re.compile(r"\w[\w -]*", re.UNICODE)
# Windows reserviert auch COM0–9, LPT0–9 und die Varianten mit hochgestellten Ziffern.
WINDOWS_DEVICE_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    "{}{}".format(prefix, digit) for prefix in ("COM", "LPT") for digit in "0123456789¹²³"}
# Feste Unterordner und der Eintrag „Allgemein“ der Markenauswahl.
RESERVED_NAMES = {FILES_DIR.casefold(), SOURCES_DIR.casefold(), "allgemein"}


def same_name(first, second):
    """Gleicher Name ohne Rücksicht auf Groß- und Kleinschreibung (auch ß/SS)."""
    return first.casefold() == second.casefold()


class WorkspaceError(Exception):
    """Ein Name, der sich nicht als Ordner eignet."""


def clean_name(raw):
    """Ein sicherer Ordnername für Marke oder Projekt – oder None.

    Erlaubt sind Buchstaben, Ziffern, Unterstrich, Bindestrich und einzelne Leerzeichen. Keine Pfade, keine
    versteckten Ordner, keine Windows-Gerätenamen und nicht die Namen der festen Unterordner.
    """
    if not isinstance(raw, str):
        return None
    name = " ".join(unicodedata.normalize("NFC", raw).split())
    if not name or len(name) > MAX_NAME or not NAME_PATTERN.fullmatch(name):
        return None
    return None if is_reserved(name) else name


def is_reserved(name):
    """Windows-Gerätename oder Name eines festen Unterordners – nie als Marke oder Projekt."""
    return name.upper() in WINDOWS_DEVICE_NAMES or name.casefold() in RESERVED_NAMES


def _folders(base):
    """Unterordner mit gültigem Namen, alphabetisch ohne Rücksicht auf Groß- und Kleinschreibung."""
    if not base.is_dir():
        return []
    names = [path.name for path in base.iterdir() if path.is_dir() and clean_name(path.name) == path.name]
    return sorted(names, key=str.casefold)


def _match(names, wanted):
    wanted = clean_name(wanted)
    if wanted is None:
        return None
    return next((name for name in names if same_name(name, wanted)), None)


def list_brands(studio_dir):
    return _folders(Path(studio_dir) / BRANDS_DIR)


def find_brand(studio_dir, name):
    """Die vorhandene Marke zu einem Namen (Groß- und Kleinschreibung egal) – oder None."""
    return _match(list_brands(studio_dir), name)


def create_brand(studio_dir, raw_name):
    """Legt eine Marke an (oder findet die vorhandene gleichen Namens) und gibt ihren Namen zurück."""
    name = clean_name(raw_name)
    if name is None:
        raise WorkspaceError("Der Name eignet sich nicht. Erlaubt sind Buchstaben, Ziffern, Leerzeichen und "
                             "Bindestriche, höchstens {} Zeichen.".format(MAX_NAME))
    name = find_brand(studio_dir, name) or name
    (Path(studio_dir) / BRANDS_DIR / name / FILES_DIR).mkdir(parents=True, exist_ok=True)
    return name


def list_projects(studio_dir, brand):
    base = Path(studio_dir) / (BRANDS_DIR + "/" + brand if brand else GENERAL_RESULTS)
    return [name for name in _folders(base) if name.lower() not in RESERVED_NAMES]


def find_project(studio_dir, brand, name):
    return _match(list_projects(studio_dir, brand), name)


@dataclass(frozen=True)
class Workspace:
    """Wo die Dateien eines Gesprächs liegen. brand None heißt „Allgemein“, project None: noch kein Auftrag."""

    brand: str = None
    project: str = None

    @property
    def files_dir(self):
        return "{}/{}/{}".format(BRANDS_DIR, self.brand, FILES_DIR) if self.brand else GENERAL_FILES

    @property
    def results_dir(self):
        if not self.project:
            return None
        return "{}/{}/{}".format(BRANDS_DIR, self.brand, self.project) if self.brand else \
            "{}/{}".format(GENERAL_RESULTS, self.project)

    @property
    def sources_dir(self):
        if not self.project:
            return None
        return "{}/{}".format(self.results_dir, SOURCES_DIR) if self.brand else \
            "{}/{}".format(GENERAL_SOURCES, self.project)

    @property
    def files_media(self):
        """(Wurzel, Unterordner) für die Dateiliste und die Adressen /media/<Wurzel>/…"""
        return (BRANDS_DIR, "{}/{}".format(self.brand, FILES_DIR)) if self.brand else (GENERAL_FILES, None)

    @property
    def results_media(self):
        if not self.project:
            return None
        return (BRANDS_DIR, "{}/{}".format(self.brand, self.project)) if self.brand else (GENERAL_RESULTS, self.project)

    @property
    def tools_from_sources(self):
        """Relativer Weg aus dem Quellordner zu tools/ – für <script src=…> in den HTML-Dateien."""
        return self._from_sources("tools")

    @property
    def files_from_sources(self):
        """Relativer Weg aus dem Quellordner zu den eigenen Dateien – für <img src=…>."""
        return self._from_sources(self.files_dir)

    def _from_sources(self, target):
        if not self.project:
            return None
        return "/".join([".."] * (self.sources_dir.count("/") + 1) + [target])

    def instructions(self):
        """Hinweis für die KI, wo die Dateien dieses Gesprächs hingehören."""
        if not self.project:
            return ""
        owner = "zur Marke „{}“, Projekt „{}“".format(self.brand, self.project) if self.brand else \
            "zu „Allgemein“ (keine Marke), Projekt „{}“".format(self.project)
        text = (
            "Dieses Gespräch gehört {owner}. Speichere alle Videos, Vorschaubilder und Kontaktübersichten nur in "
            "{results}/ und alle Quelldateien wie HTML, Skripte und Ton in {sources}/. Eigene Dateien (Logos, "
            "Bilder, Musik, Markenprofil marke.json) liegen in {files}/. Wo in tools/STUDIO-REGELN.md "
            "exports/<Gespräch>/ und projekte/<Gespräch>/ stehen, gelten diese beiden Ordner"
        ).format(owner=owner, results=self.results_dir, sources=self.sources_dir, files=self.files_dir)
        if self.brand:
            text += ", und wo assets steht, gilt {}".format(self.files_dir)
        text += (
            ". Aus den Quelldateien erreichst du die Werkzeuge über {tools}/, zum Beispiel "
            "<script src=\"{tools}/bewegung.js\"></script>, und die eigenen Dateien über {files}/, zum Beispiel "
            "<img src=\"{files}/logo.png\">. Setze Pfade in Befehlen immer in Anführungszeichen, denn Marken- und "
            "Projektnamen können Leerzeichen enthalten. Ordner anderer Marken, Projekte und Gespräche liest oder "
            "änderst du nur, wenn die Person ausdrücklich darum bittet."
        ).format(tools=self.tools_from_sources, files=self.files_from_sources)
        return text
