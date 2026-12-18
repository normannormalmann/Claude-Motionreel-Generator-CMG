"""Prüft eine Animation, bevor sie gerendert wird – und das fertige Video danach.

Aufrufe (immer mit dem Python aus CLAUDE.md):

    tools/pruefen.py code  projekte/<Gespräch>/animation.html
    tools/pruefen.py bild  projekte/<Gespräch>/animation.html --dauer 20
    tools/pruefen.py video exports/<Gespräch>/name_vorschau.mp4

code   sucht im Quelltext nach Dingen, die beim bildweisen Rendern schiefgehen
       (Echtzeituhr, Zufall ohne festen Startwert, CSS-Übergänge, Netzabrufe).
bild   öffnet die Animation im Browser, springt an mehrere Zeitpunkte und meldet
       abgeschnittenen, zu kleinen oder sich überlagernden Text, leere Bilder und
       Zeitpunkte, die nicht bei jedem Aufruf gleich aussehen.
video  sucht im fertigen Video nach schwarzen und eingefrorenen Stellen und misst
       die Lautstärke.

Jede Meldung beginnt mit FEHLER oder HINWEIS und nennt die Korrektur. Bei Fehlern
endet das Skript mit Code 1.
"""

import argparse
import io
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_WIDTH, DEFAULT_HEIGHT = 960, 540
DEFAULT_SAMPLES = 12
TITLE_SAFE = 0.80  # wichtiger Text gehört in die inneren 80 % des Bildes
MIN_TEXT_HEIGHT = 0.022  # Schriftgröße im Verhältnis zur Bildhöhe (ca. 24 px bei 1080)
BLANK_STDDEV = 1.0
PIXEL_NOISE = 24  # von 255; kleinere Abweichungen sind Rauschen des Browsers an Kanten
# So viele Bildpunkte dürfen stärker abweichen, je Punkt aus Breite plus Höhe: Kantenglättung nach einer Bewegung.
# Kanten wachsen mit der Seitenlänge, nicht mit der Fläche – so bleiben kleine Reste auch in großen Formaten sichtbar.
NOISE_PER_SIDE = 0.07
OFF_BRAND_SHARE = 0.06  # ab diesem Anteil des Bildes fallen Farben außerhalb des Markenprofils auf
STUDIO_DIR = Path(__file__).resolve().parent.parent
SOLID_OPACITY = 0.6  # ab hier gilt ein Text als voll sichtbar
BLACK_SECONDS = 0.5
FREEZE_SECONDS = 4.0
SILENCE_SECONDS = 2.5
SILENCE_LEVEL = "-50dB"
CUT_SCORE = 0.4  # ab diesem Wert von FFmpeg gilt der Wechsel zwischen zwei Bildern als harter Sprung
CUT_TOLERANCE = 0.25  # so nah an einem Szenenbeginn ist ein harter Wechsel gewollt
SCENE_SUFFIX = ".szenen.json"  # schreibt tools/rendern.py neben das Video
MAX_SCENE_BYTES = 200_000
MAX_SCENES = 60
LOUDNESS_TARGET, LOUDNESS_TOLERANCE = -16.0, 3.0
ERROR, NOTE = "FEHLER", "HINWEIS"

# (Muster, Stufe, Meldung). Geprüft wird der Quelltext ohne Kommentare.
CODE_RULES = (
    (r"\bDate\.now\s*\(|\bnew\s+Date\s*\(\s*\)|\bperformance\.now\s*\(", ERROR,
     "Echtzeituhr gefunden. Fix: Alle Bewegungen nur aus dem Wert von window.seek(t) berechnen."),
    (r"\bsetTimeout\s*\(|\bsetInterval\s*\(", ERROR,
     "Zeitgeber gefunden. Fix: Abläufe als Funktion der Zeit t schreiben, nicht mit setTimeout/setInterval."),
    (r"\brequestAnimationFrame\s*\(", NOTE,
     "requestAnimationFrame gefunden. Fix: Für den Export darf nur window.seek(t) das Bild bestimmen."),
    (r"\bMath\.random\s*\(", ERROR,
     "Zufall ohne festen Startwert. Fix: einen eigenen Zufallsgenerator mit festem Seed verwenden."),
    (r"(?<![.\w])fetch\s*\(|XMLHttpRequest|<link[^>]+href=[\"']https?://|<script[^>]+src=[\"']https?://|"
     r"url\(\s*[\"']?https?://|@import\s+[\"']?(url\()?[\"']?https?://", ERROR,
     "Abruf aus dem Internet gefunden. Fix: Schriften, Bilder und Skripte lokal ablegen und einbinden."),
    (r"\.play\s*\(\s*\)", NOTE,
     "Medium wird abgespielt. Fix: Video und Ton nicht per Skript starten; den Ton erst beim Export ergänzen."),
)
# Diese Regeln gelten nur für CSS (Style-Blöcke, style-Attribute, .css-Dateien) und für .style.… in Skripten.
# Im übrigen JavaScript sind "transition" und "animation" gewöhnliche Namen.
CSS_RULES = (
    (r"(?<![\w-])transition(-duration|-property)?\s*:(?!\s*none)", ERROR,
     "CSS-Übergang (transition) gefunden. Fix: Werte in seek(t) selbst berechnen; Übergänge laufen in Echtzeit."),
    (r"(?<![\w-])animation(-name|-duration)?\s*:(?!\s*none)|@keyframes\b", NOTE,
     "CSS-Animation gefunden. Fix: nur verwenden, wenn seek(t) sie pausiert und über animation-delay steuert."),
    (r"background-clip\s*:\s*text", NOTE,
     "Farbverlauf in der Schrift gefunden. Fix: nur lassen, wenn Auftrag oder Stil ihn verlangen "
     "(siehe tools/BEWEGUNG.md, Abschnitt 5)."),
)
STYLE_BLOCKS = re.compile(r"<style\b[^>]*>(.*?)</style>|\bstyle\s*=\s*\"([^\"]*)\"|\bstyle\s*=\s*'([^']*)'",
                          re.DOTALL | re.IGNORECASE)
SCRIPT_STYLE = re.compile(r"\.style\.(transition|animation)\w*\s*=\s*[\"'`](?!none)", re.IGNORECASE)
COMMENTS = re.compile(r"/\*.*?\*/|<!--.*?-->|(?<![:\"'])//[^\n]*", re.DOTALL)
SEEK_DEFINITION = re.compile(r"window\.seek\s*=|function\s+seek\s*\(")

# Läuft im Browser: sammelt sichtbare Textelemente mit Position und Schriftgröße.
SEEK = "async t => { await window.seek(t); }"  # ohne Rückgabewert: große Objekte würden bremsen
COLLECT_TEXT = """
() => {
  // Deckkraft über alle Eltern hinweg; 0 für ausgeblendete Elemente.
  const opacityOf = (element) => {
    let opacity = 1;
    for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.display === 'none' || style.visibility === 'hidden') return 0;
      opacity *= parseFloat(style.opacity);
    }
    return opacity;
  };
  const clipBox = (element) => {
    let box = { left: 0, top: 0, right: innerWidth, bottom: innerHeight };
    for (let node = element.parentElement; node && node.nodeType === 1; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.overflow === 'visible' && style.overflowX === 'visible' && style.overflowY === 'visible') continue;
      const rect = node.getBoundingClientRect();
      box = { left: Math.max(box.left, rect.left), top: Math.max(box.top, rect.top),
              right: Math.min(box.right, rect.right), bottom: Math.min(box.bottom, rect.bottom) };
    }
    return box;
  };
  const result = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.nodeValue.trim();
    const element = node.parentElement;
    if (!text || !element || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(element.tagName)) continue;
    const opacity = opacityOf(element);
    if (opacity < 0.15) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const rect = range.getBoundingClientRect();
    if (rect.width < 1 || rect.height < 1) continue;
    const clip = clipBox(element);
    result.push({
      text: text.slice(0, 40), left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom,
      clipLeft: clip.left, clipTop: clip.top, clipRight: clip.right, clipBottom: clip.bottom,
      fontSize: parseFloat(getComputedStyle(element).fontSize) || 0, opacity,
    });
  }
  return result;
}
"""


class Report:
    """Sammelt Meldungen; gleiche Meldungen erscheinen nur einmal."""

    def __init__(self):
        self.lines = []

    def add(self, level, text):
        line = "{} {}".format(level, text)
        if line not in self.lines:
            self.lines.append(line)

    @property
    def errors(self):
        return [line for line in self.lines if line.startswith(ERROR)]

    def finish(self, label):
        for line in self.lines:
            print(line)
        if not self.lines:
            print("{}: keine Auffälligkeiten.".format(label))
        else:
            print("{}: {} Fehler, {} Hinweise.".format(label, len(self.errors), len(self.lines) - len(self.errors)))
        return 1 if self.errors else 0


# ---------------------------------------------------------------- code


def css_parts(code, name):
    """Nur der CSS-Anteil: bei .css-Dateien alles, sonst Style-Blöcke und style-Attribute."""
    if name.lower().endswith(".css"):
        return code
    return "\n".join(part for match in STYLE_BLOCKS.finditer(code) for part in match.groups() if part)


def check_code(source, name, report):
    code = COMMENTS.sub(" ", source)
    css = css_parts(code, name)
    findings = [(re.search(pattern, code, re.IGNORECASE), level, message) for pattern, level, message in CODE_RULES]
    findings += [(re.search(pattern, css, re.IGNORECASE), level, message) for pattern, level, message in CSS_RULES]
    script_style = SCRIPT_STYLE.search(code)
    if script_style:
        rule = CSS_RULES[0] if script_style.group(1).lower() == "transition" else CSS_RULES[1]
        findings.append((script_style, rule[1], rule[2]))
    for match, level, message in findings:
        if match:
            line = source.count("\n", 0, source.find(match.group(0))) + 1 if match.group(0) in source else 0
            where = "{} (Zeile {})".format(name, line) if line else name
            report.add(level, "{}: {}".format(where, message))


def command_code(args):
    report = Report()
    sources = []
    for path in args.dateien:
        try:
            sources.append((Path(path).name, Path(path).read_text(encoding="utf-8-sig", errors="replace")))
        except OSError as error:
            report.add(ERROR, "{} lässt sich nicht lesen: {}".format(path, error))
    for name, source in sources:
        check_code(source, name, report)
    # Im unveränderten Quelltext suchen: Der Kommentarfilter kann in einzeiligem Code zu viel entfernen.
    if sources and not any(SEEK_DEFINITION.search(source) for _, source in sources):
        report.add(ERROR, "window.seek(t) fehlt. Fix: eine Funktion window.seek(timeInSeconds) bereitstellen.")
    return report.finish("Quelltext")


# ---------------------------------------------------------------- bild


def overlap_share(first, second):
    """Anteil der kleineren Fläche, der von der anderen überdeckt wird (0 bis 1)."""
    width = min(first["right"], second["right"]) - max(first["left"], second["left"])
    height = min(first["bottom"], second["bottom"]) - max(first["top"], second["top"])
    if width <= 0 or height <= 0:
        return 0.0
    smaller = min((box["right"] - box["left"]) * (box["bottom"] - box["top"]) for box in (first, second))
    return width * height / smaller if smaller > 0 else 0.0


def check_layout(items, width, height, moment, report):
    """Bewertet die Textelemente eines Zeitpunkts."""
    margin_x, margin_y = width * (1 - TITLE_SAFE) / 2, height * (1 - TITLE_SAFE) / 2
    label = "bei {:.1f} s".format(moment)
    for item in items:
        name = "„{}“ {}".format(item["text"], label)
        is_cut = item["left"] < -1 or item["top"] < -1 or item["right"] > width + 1 or item["bottom"] > height + 1
        is_masked = not is_cut and (
            item["left"] < item["clipLeft"] - 1 or item["top"] < item["clipTop"] - 1
            or item["right"] > item["clipRight"] + 1 or item["bottom"] > item["clipBottom"] + 1)
        is_gone = (item["right"] <= item["clipLeft"] or item["left"] >= item["clipRight"]
                   or item["bottom"] <= item["clipTop"] or item["top"] >= item["clipBottom"])
        if is_gone:
            continue  # vollständig außerhalb: fliegt gerade herein oder hinaus
        if is_cut:
            report.add(ERROR, "Text {} ragt aus dem Bild. Fix: verkleinern, umbrechen oder verschieben.".format(name))
        elif is_masked:
            report.add(NOTE, "Text {} ist von seinem Rahmen abgeschnitten. Fix: nur in Ordnung, wenn er gerade "
                             "ein- oder ausgeblendet wird.".format(name))
        elif (item["left"] < margin_x - 1 or item["right"] > width - margin_x + 1
              or item["top"] < margin_y - 1 or item["bottom"] > height - margin_y + 1):
            report.add(NOTE, "Text {} liegt außerhalb der inneren 80 % des Bildes. Fix: weiter nach innen "
                             "setzen, wenn er wichtig ist.".format(name))
        if 0 < item["fontSize"] < height * MIN_TEXT_HEIGHT:
            report.add(NOTE, "Text {} ist sehr klein ({:.0f} px bei {} px Bildhöhe). Fix: größer setzen.".format(
                name, item["fontSize"], height))
    for index, first in enumerate(items):
        for second in items[index + 1:]:
            # Bei einer Überblendung sind beide Texte kurz halb durchsichtig – das ist gewollt.
            is_solid = min(first.get("opacity", 1), second.get("opacity", 1)) >= SOLID_OPACITY
            if is_solid and overlap_share(first, second) > 0.25:
                report.add(ERROR, "Texte „{}“ und „{}“ überlagern sich {}. Fix: zeitlich oder räumlich trennen."
                           .format(first["text"], second["text"], label))


def is_blank(image_bytes):
    """Einfarbiges Bild? (z. B. weil eine Szene nicht angezeigt wird)"""
    import io

    from PIL import Image, ImageStat
    image = Image.open(io.BytesIO(image_bytes)).convert("L")
    return ImageStat.Stat(image).stddev[0] < BLANK_STDDEV


def images_differ(first_bytes, second_bytes):
    """Sichtbarer Unterschied zwischen zwei Bildschirmfotos?

    Rauschen von wenigen Helligkeitsstufen zählt nicht, ebenso wenig einzelne Kantenpunkte: Der Browser glättet
    Schrift und Schatten je nach vorigem Bild minimal anders.
    """
    if first_bytes == second_bytes:
        return False
    import io

    from PIL import Image, ImageChops
    first = Image.open(io.BytesIO(first_bytes)).convert("RGB")
    second = Image.open(io.BytesIO(second_bytes)).convert("RGB")
    if first.size != second.size:
        return True
    red, green, blue = ImageChops.difference(first, second).split()
    strongest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    changed = sum(strongest.histogram()[PIXEL_NOISE + 1:])
    return changed > NOISE_PER_SIDE * (first.width + first.height)


def sample_moments(duration, count):
    """Gleichmäßig verteilte Zeitpunkte, weder ganz am Anfang noch ganz am Ende."""
    return [round(duration * (index + 0.5) / count, 3) for index in range(count)]


def inspect_page(page, moments, width, height, report):
    blank = []
    shots = {}
    for moment in moments:
        page.evaluate(SEEK, moment)
        shots[moment] = page.screenshot()
        if is_blank(shots[moment]):
            blank.append(moment)
        check_layout(page.evaluate(COLLECT_TEXT), width, height, moment, report)
    if blank:
        report.add(NOTE, "Leeres (einfarbiges) Bild bei {} s. Fix: prüfen, ob dort etwas zu sehen sein soll.".format(
            ", ".join("{:.1f}".format(moment) for moment in blank)))
    check_brand(shots, report)
    # Rückwärts noch einmal: Jeder Zeitpunkt muss unabhängig von der Reihenfolge gleich aussehen.
    for moment in reversed(moments):
        page.evaluate(SEEK, moment)
        if images_differ(page.screenshot(), shots[moment]):
            report.add(ERROR, "Das Bild bei {:.1f} s sieht nicht bei jedem Aufruf gleich aus. Fix: seek(t) muss "
                              "den ganzen Zustand aus t berechnen, ohne Reste vom vorigen Aufruf.".format(moment))
            break


def check_brand(shots, report, studio=None):
    """Gibt es ein Markenprofil (marke.json bei den eigenen Dateien), fallen Bilder mit fremden Farbtönen auf."""
    try:
        import marke
    except ImportError:
        return
    try:
        profile = marke.load(studio or STUDIO_DIR)
    except marke.BrandError as error:
        report.add(NOTE, "{} Fix: mit tools/marke.py anlegen neu speichern.".format(error))
        return
    if not profile:
        return
    from PIL import Image
    off = []
    for moment, shot in shots.items():
        with Image.open(io.BytesIO(shot)) as image:
            if marke.off_brand_share(image, profile) > OFF_BRAND_SHARE:
                off.append(moment)
    if off:
        report.add(NOTE, "Bei {} s haben größere Flächen Farbtöne außerhalb des Markenprofils „{}“. Fix: die Farben "
                         "aus {} verwenden; bei Fotos, gewollten Bildern und Überblendungen zwischen zwei Markenfarben übergehen.".format(
                             ", ".join("{:.1f}".format(moment) for moment in off), profile["name"],
                             marke.profile_path().as_posix()))


def command_frames(args):
    report = Report()
    source = Path(args.datei).resolve()
    if not source.exists():
        report.add(ERROR, "{} wurde nicht gefunden.".format(args.datei))
        return report.finish("Bildprüfung")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": args.breite, "height": args.hoehe})
            problems = []
            page.on("pageerror", lambda error: problems.append(str(error).splitlines()[0]))
            page.goto(source.as_uri())
            page.evaluate("() => document.fonts.ready.then(() => true)")
            if not page.evaluate("() => typeof window.seek === 'function'"):
                report.add(ERROR, "window.seek(t) fehlt. Fix: eine Funktion window.seek(timeInSeconds) bereitstellen.")
            else:
                inspect_page(page, sample_moments(args.dauer, args.schritte), args.breite, args.hoehe, report)
            for problem in problems[:3]:
                report.add(ERROR, "Fehler im Skript der Seite: {}".format(problem))
        finally:
            browser.close()
    return report.finish("Bildprüfung")


# ---------------------------------------------------------------- video


def parse_ranges(log, start_key, duration_key):
    """Liest (Start, Dauer)-Paare aus der FFmpeg-Ausgabe von blackdetect/freezedetect."""
    starts = [float(value) for value in re.findall(start_key + r"[:=]\s*(-?[\d.]+)", log)]
    durations = [float(value) for value in re.findall(duration_key + r"[:=]\s*(-?[\d.]+)", log)]
    return list(zip(starts, durations))


def parse_loudness(log):
    """Gesamtlautstärke in LUFS aus der Zusammenfassung von ebur128 (oder None ohne Ton)."""
    summary = log.rsplit("Summary:", 1)
    match = re.search(r"I:\s*(-?[\d.]+)\s*LUFS", summary[-1]) if len(summary) == 2 else None
    return float(match.group(1)) if match else None


def parse_cuts(log):
    """Zeitpunkte harter Bildwechsel aus der Ausgabe von select/showinfo."""
    return [float(value) for value in re.findall(r"Parsed_showinfo[^\n]*pts_time:\s*(-?[\d.]+)", log)]


def scene_starts(video):
    """Szenenbeginne aus der Datei neben dem Video. Fehlt sie oder ist sie unlesbar, gibt es keine."""
    video = Path(video)
    side = video.with_name(video.stem + SCENE_SUFFIX)
    try:
        if side.stat().st_size > MAX_SCENE_BYTES:
            return []
        data = json.loads(side.read_text(encoding="utf-8"))
        starts = [float(scene["start"]) for scene in data["szenen"][:MAX_SCENES]]
    except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError):
        return []
    return starts if all(math.isfinite(start) for start in starts) else []


def check_cuts(cuts, starts, report):
    """Harte Bildwechsel mitten in einer Szene sind meist ein Versehen; am Szenenbeginn sind sie gewollt."""
    unplanned = [cut for cut in cuts if all(abs(cut - start) > CUT_TOLERANCE for start in starts)]
    if unplanned:
        report.add(NOTE, "Harter Bildsprung bei {} s, nicht an einem Szenenbeginn. Fix: prüfen, ob dort ein "
                         "Übergang fehlt oder etwas ohne Bewegung auftaucht.".format(
                             ", ".join("{:.1f}".format(cut) for cut in unplanned[:6])))


def check_video_log(log, report):
    for start, duration in parse_ranges(log, "black_start", "black_duration"):
        report.add(NOTE, "Schwarzes Bild bei {:.1f} s ({:.1f} s lang). Fix: prüfen, ob das gewollt ist.".format(
            start, duration))
    for start, duration in parse_ranges(log, "freeze_start", "freeze_duration"):
        report.add(NOTE, "Standbild ab {:.1f} s ({:.1f} s lang). Fix: prüfen, ob dort Bewegung fehlt.".format(
            start, duration))
    loudness = parse_loudness(log)
    if loudness is not None:
        for start, duration in parse_ranges(log, "silence_start", "silence_duration"):
            report.add(NOTE, "Stille ab {:.1f} s ({:.1f} s lang). Fix: prüfen, ob dort Stimme oder Musik "
                             "fehlt.".format(start, duration))
    if loudness is not None and abs(loudness - LOUDNESS_TARGET) > LOUDNESS_TOLERANCE:
        report.add(NOTE, "Lautstärke {:.1f} LUFS, üblich sind etwa {:.0f}. Fix: den Ton mit "
                         "tools/sprecher.py mischen angleichen.".format(loudness, LOUDNESS_TARGET))
    return loudness


def command_video(args):
    report = Report()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not Path(args.datei).exists():
        report.add(ERROR, "ffmpeg oder die Datei {} wurde nicht gefunden.".format(args.datei))
        return report.finish("Videoprüfung")
    base = [ffmpeg, "-nostdin", "-hide_banner", "-i", str(args.datei)]
    picture = "blackdetect=d={}:pix_th=0.02,freezedetect=n=0.001:d={}".format(BLACK_SECONDS, FREEZE_SECONDS)
    cuts = "select='gt(scene,{})',showinfo".format(CUT_SCORE)
    sound = "silencedetect=n={}:d={},ebur128".format(SILENCE_LEVEL, SILENCE_SECONDS)
    log = ""
    for extra in (["-vf", picture, "-an"], ["-vf", cuts, "-an"], ["-vn", "-af", sound]):
        result = subprocess.run(base + extra + ["-f", "null", "-"], stdin=subprocess.DEVNULL,
                                capture_output=True)
        log += result.stderr.decode("utf-8", "replace")
    if "Video:" not in log:
        report.add(ERROR, "{} enthält kein lesbares Video.".format(args.datei))
    elif "yuv420p" not in log or "h264" not in log:
        report.add(NOTE, "Das Video ist nicht H.264 mit yuv420p. Fix: so exportieren, sonst spielt es nicht überall.")
    loudness = check_video_log(log, report)
    check_cuts(parse_cuts(log), scene_starts(args.datei), report)
    print("Ton: {}".format("{:.1f} LUFS".format(loudness) if loudness is not None else "keiner"))
    return report.finish("Videoprüfung")


def build_parser():
    parser = argparse.ArgumentParser(description="Prüft Animationen vor und nach dem Rendern.")
    commands = parser.add_subparsers(dest="befehl", required=True)
    code = commands.add_parser("code", help="Quelltext auf Render-Fallen prüfen")
    code.add_argument("dateien", nargs="+")
    code.set_defaults(run=command_code)
    frames = commands.add_parser("bild", help="Animation im Browser an mehreren Zeitpunkten prüfen")
    frames.add_argument("datei")
    frames.add_argument("--dauer", type=float, required=True, help="Länge des Videos in Sekunden")
    frames.add_argument("--breite", type=int, default=DEFAULT_WIDTH)
    frames.add_argument("--hoehe", type=int, default=DEFAULT_HEIGHT)
    frames.add_argument("--schritte", type=int, default=DEFAULT_SAMPLES, help="Anzahl der geprüften Zeitpunkte")
    frames.set_defaults(run=command_frames)
    video = commands.add_parser("video", help="fertiges Video prüfen")
    video.add_argument("datei")
    video.set_defaults(run=command_video)
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
