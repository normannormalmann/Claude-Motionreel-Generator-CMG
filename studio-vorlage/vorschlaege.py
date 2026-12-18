"""Vorschlagsbilder: zeichnet mehrere Standbilder, aus denen die Person einen Look auswählt.

Jeder Vorschlag ist eine eigene HTML-Datei vorschlag_<Nummer>.html mit window.seek(t). Das Werkzeug nimmt von
jeder Seite ein Bild auf und legt es als vorschlag_<Nummer>.png in einen neuen Satz unter exports/<Gespräch>/
vorschlaege/<Kennung>/, dazu uebersicht.jpg mit allen Bildern nebeneinander. Frühere Sätze werden erst entfernt,
wenn der neue vollständig ist. Die Kennung steht in der Zeile <<VORSCHLAEGE <Kennung>>>, mit der die KI ihre
Antwort beendet; so zeigt das Studio genau die Bilder, die zu dieser Antwort gehören.

Aufruf:
  <venv-python> tools/vorschlaege.py bilder projekte/<Gespräch>/vorschlag_1.html … projekte/<Gespräch>/vorschlag_5.html
      --out exports/<Gespräch>/vorschlaege [--zeit 0] [--breite 960 --hoehe 540]
"""

import argparse
import contextlib
import re
import secrets
import shutil
import sys
import tempfile
import time
from pathlib import Path

MIN_PROPOSALS, MAX_PROPOSALS = 2, 6
OUT_FOLDER = "vorschlaege"
EXPORTS_FOLDER = "exports"
BRANDS_FOLDER = "Marken"
PAGE_NAME = re.compile(r"vorschlag_([1-6])\.html", re.IGNORECASE)
SET_NAME = re.compile(r"\d{8}-\d{6}-[0-9a-f]{4}")
PICTURE_NAME = "vorschlag_{}.png"
OVERVIEW_NAME = "uebersicht.jpg"
MARK = "<<VORSCHLAEGE {}>>"
OVERVIEW_COLUMNS = 3
OVERVIEW_THUMB_WIDTH = 480
OVERVIEW_GAP = 12
DEFAULT_WIDTH, DEFAULT_HEIGHT = 960, 540
MIN_SIDE, MAX_SIDE = 100, 3840
MAX_SECONDS = 3600
SEEK = "async t => { await window.seek(t); }"
PAGE_READY = ("() => document.fonts.ready.then(() => Promise.all(Array.from(document.images)"
              ".map((image) => image.decode().catch(() => null)))).then(() => true)")


class ProposalError(Exception):
    """Fehler mit einer Meldung, die man ohne Vorwissen versteht."""


def numbered_pages(pages):
    """[(Nummer, Datei)] – die Nummer steht im Dateinamen, damit Bild und Seite immer zusammenpassen."""
    if not MIN_PROPOSALS <= len(pages) <= MAX_PROPOSALS:
        raise ProposalError("Gib 2 bis 6 Vorschlagsseiten an (sind {}).".format(len(pages)))
    numbered = []
    for page in pages:
        if page.suffix.lower() != ".html" or not page.is_file():
            raise ProposalError("{} ist keine vorhandene HTML-Datei.".format(page.name))
        match = PAGE_NAME.fullmatch(page.name)
        if not match:
            raise ProposalError("{}: Vorschlagsseiten heißen vorschlag_<Nummer>.html mit einer Nummer von 1 bis 6."
                                .format(page.name))
        numbered.append((int(match.group(1)), page))
    numbers = [number for number, _ in numbered]
    if len(set(numbers)) != len(numbers):
        raise ProposalError("Jede Nummer darf nur einmal vorkommen: Vorschlagsseiten heißen vorschlag_<Nummer>.html.")
    return sorted(numbered)


def check_request(out, width, height, moment):
    parents = [parent.name for parent in out.parents]
    in_results = len(parents) > 2 and (parents[1] == EXPORTS_FOLDER or (
        parents[2] == BRANDS_FOLDER and parents[0] != "Dateien"))
    if out.name != OUT_FOLDER or not in_results:
        raise ProposalError("--out muss der Ordner vorschlaege im Ergebnisordner des Gesprächs sein, z. B. "
                            "exports/<Gespräch>/vorschlaege oder Marken/<Marke>/<Projekt>/vorschlaege – nur dort "
                            "zeigt das Studio die Bilder zur Auswahl.")
    for name, value in (("Breite", width), ("Höhe", height)):
        if not MIN_SIDE <= value <= MAX_SIDE:
            raise ProposalError("{} muss zwischen {} und {} liegen (ist {}).".format(name, MIN_SIDE, MAX_SIDE, value))
    if not 0 <= moment <= MAX_SECONDS:
        raise ProposalError("--zeit muss zwischen 0 und {} Sekunden liegen (ist {}).".format(MAX_SECONDS, moment))


def first_line(error):
    return str(error).splitlines()[0][:300] if str(error) else type(error).__name__


def browser_error():
    """Die Fehlerklasse von Playwright – oder ein leeres Tupel, wenn Playwright fehlt (fängt dann nichts)."""
    try:
        from playwright.sync_api import Error
    except ImportError:
        return ()
    return Error


def shoot(browser, number, source, folder, width, height, moment):
    page = browser.new_page(viewport={"width": width, "height": height})
    try:
        page.goto(source.resolve().as_uri())
        page.evaluate(PAGE_READY)
        if not page.evaluate("() => typeof window.seek === 'function'"):
            raise ProposalError("{}: window.seek(t) fehlt. Fix: eine Funktion window.seek(timeInSeconds) "
                                "bereitstellen.".format(source.name))
        page.evaluate(SEEK, moment)
        target = folder / PICTURE_NAME.format(number)
        page.screenshot(path=str(target))
        return target
    except browser_error() as error:
        raise ProposalError("{}: Fehler im Skript der Seite: {}".format(source.name, first_line(error)))
    finally:
        page.close()


def capture(numbered, folder, width, height, moment):
    """Nimmt von jeder Seite ein Bild auf. Gibt die Bilddateien in der Reihenfolge der Nummern zurück."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise ProposalError("Playwright fehlt. Bitte den Installer des Motion Studios erneut starten.")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            return [shoot(browser, number, source, folder, width, height, moment) for number, source in numbered]
        finally:
            browser.close()


def write_overview(numbered_pictures, target):
    """Alle Vorschläge nebeneinander mit Nummer – damit lassen sie sich auf einen Blick vergleichen."""
    from PIL import Image, ImageDraw
    thumbs = []
    for number, picture in numbered_pictures:
        with Image.open(picture) as image:
            height = round(image.height * OVERVIEW_THUMB_WIDTH / image.width)
            thumbs.append((number, image.convert("RGB").resize((OVERVIEW_THUMB_WIDTH, height), Image.Resampling.LANCZOS)))
    columns = min(OVERVIEW_COLUMNS, len(thumbs))
    rows = -(-len(thumbs) // columns)
    cell_height = max(thumb.height for _, thumb in thumbs)
    sheet = Image.new("RGB", (columns * (OVERVIEW_THUMB_WIDTH + OVERVIEW_GAP) + OVERVIEW_GAP,
                              rows * (cell_height + OVERVIEW_GAP) + OVERVIEW_GAP), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    for index, (number, thumb) in enumerate(thumbs):
        x = OVERVIEW_GAP + (index % columns) * (OVERVIEW_THUMB_WIDTH + OVERVIEW_GAP)
        y = OVERVIEW_GAP + (index // columns) * (cell_height + OVERVIEW_GAP)
        sheet.paste(thumb, (x, y))
        draw.rectangle((x, y, x + 34, y + 26), fill=(0, 0, 0))
        draw.text((x + 10, y + 7), str(number), fill=(255, 255, 255))
    sheet.save(target, quality=88)


def new_set_name():
    return "{}-{}".format(time.strftime("%Y%m%d-%H%M%S"), secrets.token_hex(2))


def publish(work, out):
    """Legt den fertigen Satz in den Ordner und entfernt danach die früheren Sätze. Andere Dateien bleiben."""
    out.mkdir(parents=True, exist_ok=True)
    target = out / new_set_name()
    shutil.move(str(work), str(target))  # verschiebt auch über Laufwerksgrenzen
    for old in out.iterdir():
        if old != target and old.is_dir() and SET_NAME.fullmatch(old.name):
            shutil.rmtree(old, ignore_errors=True)
    return target


def make_pictures(args):
    numbered = numbered_pages([Path(page) for page in args.seiten])
    out = Path(args.out)
    check_request(out, args.breite, args.hoehe, args.zeit)
    temp = Path(tempfile.mkdtemp(prefix="cmg-vorschlaege-"))
    try:
        work = temp / "satz"
        work.mkdir()
        try:
            pictures = capture(numbered, work, args.breite, args.hoehe, args.zeit)
        except browser_error() as error:
            raise ProposalError("Der Browser meldet einen Fehler: {}".format(first_line(error)))
        numbers = [number for number, _ in numbered]
        write_overview(list(zip(numbers, pictures)), work / OVERVIEW_NAME)
        target = publish(work, out)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    for number in numbers:
        print("Vorschlag {}: {}".format(number, (target / PICTURE_NAME.format(number)).as_posix()))
    print("Alle auf einen Blick: {}".format((target / OVERVIEW_NAME).as_posix()))
    print("Sieh dir die Übersicht an, bevor du die Vorschläge zeigst. Beende deine Antwort mit genau dieser Zeile:")
    print(MARK.format(target.name))


def build_parser():
    parser = argparse.ArgumentParser(description="Zeichnet Vorschlagsbilder, aus denen die Person einen Look wählt.")
    commands = parser.add_subparsers(dest="befehl", required=True)
    pictures = commands.add_parser("bilder", help="ein Standbild pro Vorschlagsseite aufnehmen")
    pictures.add_argument("seiten", nargs="+", help="2 bis 6 Dateien vorschlag_<Nummer>.html")
    pictures.add_argument("--out", required=True, help="Ordner vorschlaege im Ergebnisordner des Gesprächs")
    pictures.add_argument("--zeit", type=float, default=0.0, help="Zeitpunkt in Sekunden, der aufgenommen wird")
    pictures.add_argument("--breite", type=int, default=DEFAULT_WIDTH)
    pictures.add_argument("--hoehe", type=int, default=DEFAULT_HEIGHT)
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        make_pictures(args)
    except ProposalError as error:
        print("FEHLER: {}".format(error))
        return 1
    except OSError as error:
        print("FEHLER: Eine Datei ließ sich nicht lesen oder schreiben: {}".format(error))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
