"""Erzeugt studio-app/static/styles.jpg: alle Vorschaubilder der Stil-Auswahl in einem Bild.

Aufruf (im Repo, mit Playwright und Pillow):  python dev/stilbilder/erzeugen.py
Nötig, wenn sich studio-app/static/styles-data.js oder zeichnen.js ändert.
"""

import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent.parent / "studio-app" / "static" / "styles.jpg"
SCALE = 1.5  # scharf auch auf hochauflösenden Bildschirmen, ohne die Datei aufzublähen
QUALITY = 78


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(device_scale_factor=SCALE)
            page.goto((HERE / "seite.html").as_uri())
            page.wait_for_selector("body[data-ready='1']")
            missing = page.evaluate("document.body.dataset.missing")
            if missing:
                print("FEHLER Für diese Stile fehlt eine Zeichnung: " + missing)
                return 1
            shot = page.locator("#raster").screenshot(type="png")
        finally:
            browser.close()
    image = Image.open(io.BytesIO(shot)).convert("RGB")
    image.save(TARGET, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    print("Gespeichert: {} ({} × {}, {} kB)".format(TARGET, image.width, image.height, TARGET.stat().st_size // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
