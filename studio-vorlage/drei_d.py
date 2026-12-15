"""3D-Baustein des Motion Studios: richtet three.js ein und prüft, ob 3D auf diesem Rechner rendert.

    <venv-python> tools/drei_d.py einrichten   lädt three.js in geprüfter Version und legt tools/three.js an
    <venv-python> tools/drei_d.py test         rendert eine kleine 3D-Szene (auch ohne Grafikkarte)

three.js liefert nur Module, die der Browser aus einer lokalen Datei nicht laden darf. `einrichten` setzt die
beiden Moduldateien deshalb zu einem gewöhnlichen Skript zusammen, das `window.THREE` bereitstellt.
three.js steht unter der MIT-Lizenz (Copyright 2010-2026 Three.js Authors); der Lizenzkopf bleibt erhalten.
"""

import argparse
import hashlib
import http.client
import io
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

THREE_VERSION = "r186"
SOURCE = "https://raw.githubusercontent.com/mrdoob/three.js/{}/build/{}"
# SHA-256 der beiden Dateien in genau dieser Version: Etwas anderes wird nicht eingebaut.
FILES = {
    "three.core.js": "9edde002b066a9a05676a6127f67735b62baf399bdea529f2f7e31657da769e6",
    "three.module.js": "9052042d676cb0fdc1ddfefe193053f34b7ac0513a616fdac4535d49987812ea",
}
TARGET_NAME = "three.js"
FILE_END = "})();\n"  # daran ist eine vollständig geschriebene Datei zu erkennen
FILE_START = "/**\n * @license\n * three.js {} "
MAX_BYTES = 8_000_000
TIMEOUT_SECONDS = 60
TEST_SIZE = (320, 180)
TEST_MOMENTS = (0.0, 1.3, 2.6)
BLANK_STDDEV = 1.0

CORE_IMPORT = re.compile(r"^import \{([^}]*)\} from '\./three\.core\.js';\s*$", re.MULTILINE)
CORE_REEXPORT = re.compile(r"^export \{([^}]*)\} from '\./three\.core\.js';\s*$", re.MULTILINE)
EXPORT = re.compile(r"^export \{([^}]*)\};?\s*$", re.MULTILINE)

TEST_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<style>html,body{margin:0;height:100%;overflow:hidden}canvas{display:block}</style></head><body>
<script src="three.js"></script>
<script>
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(window.innerWidth, window.innerHeight);
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x14213d);
const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 100);
camera.position.set(0, 1.2, 5);
camera.lookAt(0, 0, 0);
const cube = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.5, 1.5),
  new THREE.MeshStandardMaterial({ color: 0xfca311, roughness: 0.4 }));
scene.add(cube);
const sun = new THREE.DirectionalLight(0xffffff, 3);
sun.position.set(3, 5, 4);
scene.add(sun, new THREE.AmbientLight(0xffffff, 0.5));
window.seek = (t) => { cube.rotation.set(t * 0.6, t * 0.9, 0); renderer.render(scene, camera); };
window.seek(0);
</script></body></html>"""


class ThreeError(Exception):
    """Fehler mit einer Meldung, die man der Person zeigen kann."""


def names(block):
    """Zerlegt „A, B as C“ in Paare (Name im Modul, Name nach außen)."""
    pairs = []
    for item in (part.strip() for part in block.split(",")):
        if item:
            inner, _, outer = item.partition(" as ")
            pairs.append((inner.strip(), (outer or inner).strip()))
    return pairs


def as_object(pairs):
    return ", ".join(outer if inner == outer else "{}: {}".format(outer, inner) for inner, outer in pairs)


def build_classic(core, module):
    """Macht aus den zwei Moduldateien ein Skript, das window.THREE setzt."""
    core_exports = list(EXPORT.finditer(core))
    module_exports = list(EXPORT.finditer(module))
    imported, reexported = CORE_IMPORT.search(module), CORE_REEXPORT.search(module)
    if not (core_exports and module_exports and imported and reexported):
        raise ThreeError("three.js ist anders aufgebaut als erwartet und lässt sich nicht einrichten.")
    core_body = core[:core_exports[-1].start()] + "return {" + as_object(names(core_exports[-1].group(1))) + "};\n"
    destructured = ", ".join(inner if inner == outer else "{}: {}".format(inner, outer)
                             for inner, outer in names(imported.group(1)))
    passed_on = ", ".join("{}: __core.{}".format(outer, inner) for inner, outer in names(reexported.group(1)))
    body = module[:module_exports[-1].start()]
    body = body.replace(imported.group(0), "const {" + destructured + "} = __core;\n").replace(reexported.group(0), "")
    return (FILE_START.replace("{}", "{{}}").format() + "– Copyright 2010-2026 Three.js Authors\n * SPDX-License-Identifier: MIT\n"
            " * Vom Motion Studio aus build/three.core.js und build/three.module.js zusammengesetzt.\n */\n"
            "window.THREE = (function () {{\nconst __core = (function () {{\n{}}})();\n{}"
            "return Object.assign({{{}}}, {{{}}});\n").format(
                THREE_VERSION, core_body, body, passed_on, as_object(names(module_exports[-1].group(1)))) + FILE_END


def download(name):
    url = SOURCE.format(THREE_VERSION, name)
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310 – feste https-Adresse
            data = response.read(MAX_BYTES + 1)
    except (urllib.error.URLError, http.client.HTTPException, OSError) as error:
        raise ThreeError("three.js ließ sich nicht laden ({}). Besteht eine Internetverbindung?".format(
            getattr(error, "reason", error)))
    if len(data) > MAX_BYTES:
        raise ThreeError("Die geladene Datei {} ist unerwartet groß.".format(name))
    return data


def verified(name, data):
    if hashlib.sha256(data).hexdigest() != FILES[name]:
        raise ThreeError("Die geladene Datei {} stimmt nicht mit der geprüften Version {} überein. "
                         "Sie wird nicht verwendet.".format(name, THREE_VERSION))
    return data.decode("utf-8")


def target_path(folder=None):
    return Path(folder) / TARGET_NAME if folder else Path(__file__).resolve().parent / TARGET_NAME


def is_current(target):
    """Richtige Version und vollständig? Eine abgeschnittene oder fremde Datei wird neu gebaut."""
    try:
        data = target.read_bytes()
    except OSError:
        return False
    return data.startswith(FILE_START.format(THREE_VERSION).encode()) and data.endswith(FILE_END.encode())


def install(target, fetch=download):
    """Lädt, prüft und baut three.js. Gibt True zurück, wenn die Datei neu geschrieben wurde."""
    if is_current(target):
        return False
    sources = {name: verified(name, fetch(name)) for name in FILES}
    text = build_classic(sources["three.core.js"], sources["three.module.js"])
    temp = target.with_suffix(".tmp")
    try:
        temp.write_text(text, encoding="utf-8", newline="\n")
        temp.replace(target)
    except OSError as error:
        temp.unlink(missing_ok=True)
        raise ThreeError("three.js ließ sich nicht speichern: {}".format(error))
    return True


def is_blank(image_bytes):
    from PIL import Image, ImageStat
    with Image.open(io.BytesIO(image_bytes)) as image:
        return max(ImageStat.Stat(image.convert("RGB")).stddev) < BLANK_STDDEV


def render_test(target):
    """Rendert die Testszene. Gibt den Namen des Grafiktreibers zurück."""
    if not target.is_file():
        raise ThreeError("{} fehlt. Zuerst „tools/drei_d.py einrichten“ ausführen.".format(target.name))
    try:
        from playwright.sync_api import Error as BrowserError
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise ThreeError("Playwright fehlt. Bitte den Installer des Motion Studios erneut starten.")
    with tempfile.TemporaryDirectory(prefix="cmg-3d-") as folder:
        (Path(folder) / TARGET_NAME).write_bytes(target.read_bytes())
        page_file = Path(folder) / "test.html"
        page_file.write_text(TEST_PAGE, encoding="utf-8")
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    page = browser.new_page(viewport={"width": TEST_SIZE[0], "height": TEST_SIZE[1]})
                    problems = []
                    page.on("pageerror", lambda error: problems.append(str(error).splitlines()[0]))
                    page.goto(page_file.as_uri())
                    if problems or not page.evaluate("() => typeof window.seek === 'function'"):
                        raise ThreeError("3D startet in diesem Browser nicht: {}".format(
                            (problems or ["kein WebGL"])[0][:300]))
                    shots = {}
                    for moment in TEST_MOMENTS + tuple(reversed(TEST_MOMENTS)):
                        page.evaluate("t => window.seek(t)", moment)
                        shot = page.screenshot()
                        if is_blank(shot):
                            raise ThreeError("Das 3D-Bild bleibt leer.")
                        if shots.setdefault(moment, shot) != shot:
                            raise ThreeError("Das 3D-Bild bei {} s sieht nicht bei jedem Aufruf gleich aus.".format(moment))
                    if len(set(shots.values())) != len(TEST_MOMENTS):
                        raise ThreeError("Die 3D-Szene bewegt sich nicht.")
                    return page.evaluate(
                        "() => { const gl = document.querySelector('canvas').getContext('webgl2');"
                        " const info = gl && gl.getExtension('WEBGL_debug_renderer_info');"
                        " return info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : 'unbekannt'; }")
                finally:
                    browser.close()
        except BrowserError as error:
            raise ThreeError("Der Browser meldet einen Fehler: {}".format(str(error).splitlines()[0][:300]))


def build_parser():
    parser = argparse.ArgumentParser(description="3D-Baustein des Motion Studios")
    parser.add_argument("befehl", choices=("einrichten", "test"))
    parser.add_argument("--ordner", help="Ordner für three.js (Standard: neben diesem Werkzeug)")
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    target = target_path(args.ordner)
    try:
        if args.befehl == "einrichten":
            written = install(target)
            print("three.js {} {}: {}".format(THREE_VERSION, "eingerichtet" if written else "ist schon eingerichtet", target))
        else:
            print("3D-Test erfolgreich ({}).".format(render_test(target)))
    except ThreeError as error:
        print("FEHLER {}".format(error))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
