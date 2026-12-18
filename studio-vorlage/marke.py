"""Markenprofil: wenige Farben mit festen Rollen, damit jedes Video zur Marke passt.

Aufrufe (immer mit dem Python aus CLAUDE.md):

    tools/marke.py messen assets/logo.png
    tools/marke.py seite https://www.beispiel.de        (nur bei eingeschaltetem Internetzugriff)
    tools/marke.py anlegen --name "Kubus Möbel" --hintergrund "#F4EFE6" --text "#2B2118" --akzent "#B5651D"
    tools/marke.py zeigen

messen   nennt die häufigsten Farben eines Bildes (Logo, Bildschirmfoto) als Hex-Werte.
seite    öffnet eine Webseite im unsichtbaren Browser und nennt ihre Farben und Schriften.
anlegen  speichert das Profil als assets/marke.json und prüft die Lesbarkeit (Kontrast).
zeigen   gibt das Profil aus, samt CSS-Variablen zum Einfügen in die Animation.

Die Rollen vergibst du: Die Werkzeuge messen nur. tools/pruefen.py bild meldet danach
Bilder, in denen größere Flächen andere Farbtöne haben als das Profil.
"""

import argparse
import io
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

PROFILE_NAME = "marke.json"
DEFAULT_FILES_DIR = "assets"
FILES_VARIABLE = "CMG_DATEIEN"  # Ordner mit den eigenen Dateien der gewählten Marke, relativ zum Studio-Ordner


def profile_path():
    """Wo das Markenprofil liegt: im Ordner, den das Studio nennt (nur innerhalb des Studio-Ordners), sonst assets."""
    folder = Path(os.environ.get(FILES_VARIABLE) or DEFAULT_FILES_DIR)
    if folder.is_absolute() or folder.anchor or ".." in folder.parts or ":" in str(folder):
        folder = Path(DEFAULT_FILES_DIR)
    return folder / PROFILE_NAME
ROLES = {
    "hintergrund": "Grundfläche des Bildes",
    "flaeche": "Karten, Kästen und andere Flächen auf dem Hintergrund",
    "text": "Schrift und Linien",
    "akzent": "das eine, was hervorstechen soll",
    "akzent2": "zweite Akzentfarbe, sparsam",
}
REQUIRED = ("hintergrund", "text", "akzent")
FONT_ROLES = ("ueberschrift", "text")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
FONT = re.compile(r"[\w \-]+")
FORBIDDEN = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029<>{};\"\\]")
NAME_LIMIT = 80
MAX_PROFILE_BYTES = 20_000
MIN_TEXT_CONTRAST = 4.5  # WCAG AA für Fließtext
MIN_ACCENT_CONTRAST = 3.0  # WCAG für große Schrift und Grafik

MEASURE_SIZE = 1024  # größere Bilder werden zum Messen auf diese Kantenlänge verkleinert
UNMEASURABLE_MODES = ("I", "F")  # 16-Bit-Graustufen und Fließkomma rechnet Pillow nicht verlässlich um
MEASURED_COLOURS = 6
MIN_SHARE = 0.01
MERGE_DISTANCE = 18  # so nah beieinander (von 441) gelten zwei Farben als eine
BUCKET_BITS = 4

MIN_SATURATION = 90  # von 255: Ab hier hat ein Bildpunkt einen Farbton
MIN_VALUE = 50
HUE_TOLERANCE = 22  # von 255, etwa 31 Grad
BRAND_SATURATION = 0.25
BRAND_VALUE = 0.3  # dunklere Farben (fast Schwarz) geben keinen Farbton vor
FONT_WORDS, FONT_LIMIT = 4, 40
NET_ERROR = re.compile(r"net::ERR_[A-Z_]+|Timeout")

INTERNET_VARIABLE = "CMG_INTERNET"  # setzt das Motion Studio aus dem Schalter in den Einstellungen
PAGE_SIZE = {"width": 1280, "height": 800}
PAGE_TIMEOUT_MS = 30_000
PAGE_STYLES = """
() => {
  const pick = (selector) => {
    const element = document.querySelector(selector);
    if (!element) return null;
    const style = getComputedStyle(element);
    return { farbe: style.color, hintergrund: style.backgroundColor, schrift: style.fontFamily };
  };
  return {
    Seite: pick('body'),
    'Überschrift': pick('h1, h2'),
    Knopf: pick('button, .button, .btn, a[class*=btn], a[class*=button]'),
    Link: pick('a[href]'),
  };
}
"""


class BrandError(ValueError):
    """Ungültige Eingabe oder unlesbares Profil, mit einer Meldung in einfachen Worten."""


# ---------------------------------------------------------------- Farben

def to_rgb(colour):
    return tuple(int(colour[index:index + 2], 16) for index in (1, 3, 5))


def to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def luminance(colour):
    channels = [value / 255 for value in to_rgb(colour)]
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first, second):
    """Kontrastverhältnis nach WCAG, von 1 (gleich) bis 21 (Schwarz auf Weiß)."""
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def distance(first, second):
    return sum((a - b) ** 2 for a, b in zip(first, second)) ** 0.5


# ---------------------------------------------------------------- Profil

def clean_name(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > NAME_LIMIT or FORBIDDEN.search(value):
        raise BrandError("{} fehlt oder enthält unzulässige Zeichen.".format(label))
    return value.strip()


def clean_font(value):
    """Schriftnamen landen in CSS: nur Buchstaben, Ziffern, Leerzeichen und Bindestriche."""
    if not isinstance(value, str) or not FONT.fullmatch(value.strip()) or len(value) > NAME_LIMIT:
        raise BrandError("Der Name der Schrift darf nur Buchstaben, Ziffern, Leerzeichen und Bindestriche enthalten.")
    return value.strip()


def validate(data):
    """Prüft ein Profil und gibt eine bereinigte Kopie zurück."""
    if not isinstance(data, dict) or not isinstance(data.get("farben"), dict):
        raise BrandError("Das Markenprofil ist unvollständig: Es braucht einen Namen und Farben.")
    colours = {}
    for role in ROLES:
        value = data["farben"].get(role)
        if value is None and role not in REQUIRED:
            continue
        if not isinstance(value, str) or not HEX.fullmatch(value):
            raise BrandError("Die Farbe für „{}“ muss ein Hex-Wert wie #1A2B3C sein.".format(role))
        colours[role] = value.upper()
    fonts = data.get("schrift") if isinstance(data.get("schrift"), dict) else {}
    cleaned = {role: clean_font(fonts[role]) for role in FONT_ROLES if fonts.get(role)}
    profile = {"name": clean_name(data.get("name"), "Der Name der Marke"), "farben": colours}
    return dict(profile, schrift=cleaned) if cleaned else profile


def load(studio):
    """Das Profil des Studios, oder None, wenn es keins gibt."""
    path = Path(studio) / profile_path()
    if not path.is_file():
        return None
    try:
        if path.stat().st_size > MAX_PROFILE_BYTES:
            raise BrandError("Das Markenprofil ist unerwartet groß.")
        return validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, RecursionError) as error:
        if isinstance(error, BrandError):
            raise
        raise BrandError("Das Markenprofil {} ist nicht lesbar.".format(profile_path().as_posix()))


def save(studio, profile):
    path = Path(studio) / profile_path()
    temp = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)
    except OSError as error:
        temp.unlink(missing_ok=True)
        raise BrandError("Das Markenprofil ließ sich nicht speichern: {}".format(error))
    return path


def contrast_notes(profile):
    """Hinweise zur Lesbarkeit: Text und Akzent müssen sich von Hintergrund und Fläche abheben."""
    colours = profile["farben"]
    notes = []
    for ground in ("hintergrund", "flaeche"):
        if ground not in colours:
            continue
        for role, minimum in (("text", MIN_TEXT_CONTRAST), ("akzent", MIN_ACCENT_CONTRAST), ("akzent2", MIN_ACCENT_CONTRAST)):
            if role in colours and contrast(colours[role], colours[ground]) < minimum:
                notes.append("„{}“ {} hebt sich zu wenig von „{}“ {} ab (Kontrast {:.1f}, nötig {:.1f}).".format(
                    role, colours[role], ground, colours[ground], contrast(colours[role], colours[ground]), minimum))
    return notes


def css_variables(profile):
    lines = ["  --marke-{}: {};".format(role, colour) for role, colour in profile["farben"].items()]
    lines += ["  --marke-schrift-{}: \"{}\";".format(role, name) for role, name in profile.get("schrift", {}).items()]
    return ":root {\n" + "\n".join(lines) + "\n}"


# ---------------------------------------------------------------- messen

def measure(image, count=MEASURED_COLOURS):
    """Die häufigsten Farben eines Bildes als Liste (Hex-Wert, Anteil); durchsichtige Stellen zählen nicht."""
    from PIL import Image
    if image.mode.startswith(UNMEASURABLE_MODES):
        raise BrandError("Dieses Bildformat (16-Bit-Graustufen) lässt sich nicht messen. Speichere es als gewöhnliches PNG.")
    small = image.convert("RGBA")
    # Flächen behalten beim Verkleinern ihre genaue Farbe; nur an Kanten entstehen Mischfarben, und die sind selten.
    small.thumbnail((MEASURE_SIZE, MEASURE_SIZE), Image.Resampling.BOX)
    counted = Counter()
    for number, pixel in small.getcolors(maxcolors=small.width * small.height):
        if pixel[3] >= 128:
            counted[pixel[:3]] += number
    total = sum(counted.values())
    if not total:
        return []
    buckets = {}
    for colour, number in counted.items():
        key = tuple(channel >> BUCKET_BITS for channel in colour)
        buckets.setdefault(key, Counter())[colour] = number
    # Für jede Gruppe ähnlicher Farben steht ihr häufigster genauer Wert.
    groups = sorted(((sum(bucket.values()), bucket.most_common(1)[0][0]) for bucket in buckets.values()), reverse=True)
    merged = []
    for number, colour in groups:
        near = next((entry for entry in merged if distance(entry[1], colour) < MERGE_DISTANCE), None)
        if near:
            near[0] += number
        else:
            merged.append([number, colour])
    shares = [(to_hex(colour), number / total) for number, colour in sorted(merged, reverse=True)]
    return [entry for entry in shares if entry[1] >= MIN_SHARE][:count]


def brand_hues(profile):
    import colorsys
    hues = []
    for colour in profile["farben"].values():
        hue, saturation, value = colorsys.rgb_to_hsv(*(channel / 255 for channel in to_rgb(colour)))
        if saturation >= BRAND_SATURATION and value >= BRAND_VALUE:
            hues.append(hue * 255)
    return hues


def off_brand_share(image, profile):
    """Anteil des Bildes mit kräftigen Farben, deren Farbton zu keiner Farbe des Profils passt.

    Verglichen wird nur der Farbton: Schatten, Aufhellungen und Verläufe einer Markenfarbe zählen
    damit zur Marke; Weiß, Grau und Schwarz zählen nie als Abweichung.
    """
    from PIL import ImageChops
    hue, saturation, value = image.convert("RGB").convert("HSV").split()
    mask = ImageChops.multiply(saturation.point(lambda level: 255 if level >= MIN_SATURATION else 0),
                               value.point(lambda level: 255 if level >= MIN_VALUE else 0))
    histogram = hue.histogram(mask)
    wanted = brand_hues(profile)

    def is_off(level):
        return all(min(abs(level - target), 255 - abs(level - target)) > HUE_TOLERANCE for target in wanted)

    return sum(number for level, number in enumerate(histogram) if is_off(level)) / (image.width * image.height)


# ---------------------------------------------------------------- Webseite

def css_colour(text):
    """Aus „rgb(…)“ oder „rgba(…)“ des Browsers wird ein Hex-Wert; durchsichtig oder eine andere Schreibweise ergibt None."""
    found = re.fullmatch(r"rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,/\s]+([\d.]+))?\s*\)", text) if isinstance(text, str) else None
    try:
        numbers = [float(number) for number in found.groups() if number is not None]
    except (AttributeError, ValueError):
        return None
    if len(numbers) > 3 and numbers[3] == 0:
        return None
    return to_hex(tuple(max(0, min(255, round(number))) for number in numbers[:3]))


def font_name(text):
    """Nur der erste Schriftname: ohne Sonderzeichen, höchstens vier Wörter – für Sätze einer fremden Seite ist kein Platz."""
    if not isinstance(text, str):
        return ""
    words = re.sub(r"[^\w \-]", "", text.split(",")[0]).split()
    return " ".join(words[:FONT_WORDS])[:FONT_LIMIT].strip()


def read_page(url):
    """Farben und Schriften einer Webseite: (gemessene Farben, Angaben einzelner Elemente)."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise BrandError("Die Adresse muss mit http:// oder https:// beginnen.")
    if os.environ.get(INTERNET_VARIABLE) != "1":
        raise BrandError("Der Internetzugriff ist ausgeschaltet. Die Person kann ihn unter „Einstellungen“ einschalten.")
    from PIL import Image
    from playwright.sync_api import Error, sync_playwright
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_context(viewport=PAGE_SIZE, accept_downloads=False).new_page()
                page.goto(url, wait_until="load", timeout=PAGE_TIMEOUT_MS)
                shot, styles = page.screenshot(), page.evaluate(PAGE_STYLES)
            finally:
                browser.close()
    except Error as error:
        # Nie den Wortlaut des Fehlers ausgeben: Er kann Text enthalten, den die fremde Seite vorgibt.
        reason = NET_ERROR.search(str(error))
        raise BrandError("Die Seite ließ sich nicht öffnen oder auslesen{}.".format(" ({})".format(reason.group(0)) if reason else ""))
    with Image.open(io.BytesIO(shot)) as image:
        colours = measure(image)
    elements = {}
    for label, found in (styles or {}).items():
        if isinstance(found, dict):
            elements[label] = {"farbe": css_colour(found.get("farbe")), "hintergrund": css_colour(found.get("hintergrund")),
                               "schrift": font_name(found.get("schrift"))}
    return colours, elements


# ---------------------------------------------------------------- Befehle

def print_colours(colours):
    if not colours:
        print("Keine Farben gefunden (das Bild ist leer oder ganz durchsichtig).")
    for colour, share in colours:
        print("{}  {:4.0f} %".format(colour, share * 100))


def command_measure(args):
    from PIL import Image, UnidentifiedImageError
    try:
        with Image.open(args.bild) as image:
            print_colours(measure(image))
    except (OSError, UnidentifiedImageError, ValueError, Image.DecompressionBombError):
        raise BrandError("{} ist kein lesbares Bild.".format(args.bild))


def command_page(args):
    colours, elements = read_page(args.adresse)
    print("Häufigste Farben im sichtbaren Teil der Seite:")
    print_colours(colours)
    for label, found in elements.items():
        print("{}: Schrift {} | Farbe {} | Hintergrund {}".format(
            label, found["schrift"] or "–", found["farbe"] or "–", found["hintergrund"] or "–"))
    print("Die Rollen vergibst du: Zeige der Person deinen Vorschlag, bevor du das Profil anlegst.")


def show(profile):
    print("Markenprofil „{}“".format(profile["name"]))
    for role, colour in profile["farben"].items():
        print("  {:<12} {}  {}".format(role, colour, ROLES[role]))
    for role, name in profile.get("schrift", {}).items():
        print("  Schrift {:<4} {}".format(role, name))
    for note in contrast_notes(profile):
        print("HINWEIS {}".format(note))
    print(css_variables(profile))


def command_create(args):
    fonts = {"ueberschrift": args.schrift_ueberschrift, "text": args.schrift_text}
    profile = validate({"name": args.name, "schrift": fonts,
                        "farben": {role: getattr(args, role) for role in ROLES}})
    print("Gespeichert: {}".format(save(args.ordner, profile)))
    show(profile)


def command_show(args):
    profile = load(args.ordner)
    if not profile:
        raise BrandError("Es gibt noch kein Markenprofil ({}).".format(profile_path().as_posix()))
    show(profile)


def build_parser():
    parser = argparse.ArgumentParser(description="Markenprofil mit Farbrollen.")
    parser.add_argument("--ordner", default=str(Path(__file__).resolve().parent.parent), help="Studio-Ordner")
    commands = parser.add_subparsers(dest="befehl", required=True)
    commands.add_parser("messen", help="Farben eines Bildes").add_argument("bild")
    commands.add_parser("seite", help="Farben und Schriften einer Webseite").add_argument("adresse")
    create = commands.add_parser("anlegen", help="Profil speichern")
    create.add_argument("--name", required=True)
    for role, meaning in ROLES.items():
        create.add_argument("--" + role, required=role in REQUIRED, help=meaning)
    create.add_argument("--schrift-ueberschrift")
    create.add_argument("--schrift-text")
    commands.add_parser("zeigen", help="Profil und CSS-Variablen ausgeben")
    return parser


COMMANDS = {"messen": command_measure, "seite": command_page, "anlegen": command_create, "zeigen": command_show}


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        COMMANDS[args.befehl](args)
    except BrandError as error:
        print("FEHLER {}".format(error))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
