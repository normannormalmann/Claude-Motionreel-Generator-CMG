"""Tests für die Vorschlagsbilder (tools/vorschlaege.py)."""

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio-vorlage"))

import vorschlaege  # noqa: E402

PAGE = """<!DOCTYPE html><html><body style="margin:0">
<div id="flaeche" style="width:100vw;height:100vh;background:{farbe}"></div>
<script>window.seek = (t) => {{ document.getElementById('flaeche').style.opacity = t >= 1 ? 1 : 0; }};</script>
</body></html>"""


def has_playwright():
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return True


class ProposalTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="cmg-vorschlag-test-"))
        self.out = self.folder / "exports" / "gespraech" / "vorschlaege"

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def page(self, name, colour="#ff0000", body=None):
        path = self.folder / name
        path.write_text(body if body is not None else PAGE.format(farbe=colour), encoding="utf-8")
        return path

    def run_tool(self, *argv):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = vorschlaege.main([str(a) for a in argv])
        return code, output.getvalue()

    def pages(self, *colours):
        return [self.page("vorschlag_{}.html".format(number), colour) for number, colour in enumerate(colours, start=1)]

    def sets(self):
        return sorted(path for path in self.out.iterdir() if path.is_dir()) if self.out.is_dir() else []

    def test_needs_two_to_six_pages(self):
        pages = self.pages(*["#ff0000"] * 6) + [self.page("vorschlag_7.html")]
        for chosen in (pages[:1], pages):
            code, output = self.run_tool("bilder", *chosen, "--out", self.out)
            self.assertEqual(code, 1)
            self.assertIn("2 bis 6", output)

    def test_rejects_missing_or_foreign_files(self):
        other = self.folder / "vorschlag_2.png"
        other.write_bytes(b"x")
        for wrong in (self.folder / "vorschlag_2.html", other):
            code, output = self.run_tool("bilder", self.page("vorschlag_1.html"), wrong, "--out", self.out)
            self.assertEqual(code, 1)
            self.assertIn(wrong.name, output)

    def test_page_names_carry_the_proposal_number(self):
        for names in (("a.html", "vorschlag_2.html"), ("vorschlag_1.html", "vorschlag_1.html"),
                      ("vorschlag_0.html", "vorschlag_2.html"), ("vorschlag_1.html", "vorschlag_12.html")):
            pages = [self.page(name) for name in names]
            code, output = self.run_tool("bilder", *pages, "--out", self.out)
            self.assertEqual(code, 1, names)
            self.assertIn("vorschlag_<Nummer>.html", output)

    def test_output_folder_must_be_vorschlaege_inside_the_results(self):
        for out in (self.folder / "exports" / "gespraech" / "bilder", self.folder / "projekte" / "g" / "vorschlaege",
                    self.folder / "Marken" / "B" / "P" / "quellen" / "vorschlaege",
                    self.folder / "Marken" / "B" / "Dateien" / "vorschlaege"):
            code, output = self.run_tool("bilder", *self.pages("#ff0000", "#0000ff"), "--out", out)
            self.assertEqual(code, 1)
            self.assertIn("Marken/<Marke>/<Projekt>/vorschlaege", output)

    def test_size_must_be_sensible(self):
        code, output = self.run_tool("bilder", *self.pages("#ff0000", "#0000ff"), "--out", self.out, "--breite", "7")
        self.assertEqual(code, 1)
        self.assertIn("Breite", output)

    @unittest.skipUnless(has_playwright(), "Playwright nicht installiert")
    def test_each_run_gets_its_own_set_and_replaces_the_previous_one(self):
        from PIL import Image
        code, first = self.run_tool("bilder", *self.pages("#ff0000", "#0000ff"), "--out", self.out, "--zeit", "2")
        self.assertEqual(code, 0, first)
        (old_set,) = self.sets()
        self.assertIn("<<VORSCHLAEGE {}>>".format(old_set.name), first)
        (self.out / "notiz.txt").write_text("bleibt", encoding="utf-8")
        pages = [self.page("vorschlag_2.html", "#0000ff"), self.page("vorschlag_3.html", "#00ff00"),
                 self.page("vorschlag_5.html", "#ff0000")]
        code, output = self.run_tool("bilder", *pages, "--out", self.out, "--zeit", "2")
        self.assertEqual(code, 0, output)
        (new_set,) = self.sets()
        self.assertNotEqual(new_set.name, old_set.name)
        self.assertTrue((self.out / "notiz.txt").exists())
        self.assertEqual(sorted(path.name for path in new_set.iterdir()),
                         ["uebersicht.jpg", "vorschlag_2.png", "vorschlag_3.png", "vorschlag_5.png"])
        with Image.open(new_set / "vorschlag_3.png") as picture:
            self.assertEqual(picture.size, (960, 540))
            self.assertEqual(picture.convert("RGB").getpixel((480, 270)), (0, 255, 0))
        self.assertIn("<<VORSCHLAEGE {}>>".format(new_set.name), output)
        self.assertIn("vorschlag_5.png", output)

    @unittest.skipUnless(has_playwright(), "Playwright nicht installiert")
    def test_picture_shows_the_requested_moment(self):
        from PIL import Image
        code, output = self.run_tool("bilder", *self.pages("#ff0000", "#0000ff"), "--out", self.out, "--zeit", "0")
        self.assertEqual(code, 0, output)
        with Image.open(self.sets()[0] / "vorschlag_1.png") as picture:
            self.assertNotEqual(picture.convert("RGB").getpixel((480, 270)), (255, 0, 0))

    @unittest.skipUnless(has_playwright(), "Playwright nicht installiert")
    def test_brand_projects_get_proposals_too(self):
        self.out = self.folder / "Marken" / "Kunde B" / "Sommer Reel" / "vorschlaege"
        code, output = self.run_tool("bilder", *self.pages("#ff0000", "#0000ff"), "--out", self.out)
        self.assertEqual(code, 0, output)
        self.assertEqual(len(self.sets()), 1)

    @unittest.skipUnless(has_playwright(), "Playwright nicht installiert")
    def test_failed_run_keeps_the_previous_set(self):
        code, output = self.run_tool("bilder", *self.pages("#ff0000", "#0000ff"), "--out", self.out)
        self.assertEqual(code, 0, output)
        before = [(path, sorted(p.name for p in path.iterdir())) for path in self.sets()]
        cases = (("<html><body>leer</body></html>", "window.seek"),
                 ("<script>window.seek = () => { throw new Error('kaputt'); };</script>", "kaputt"))
        for body, expected in cases:
            pages = [self.page("vorschlag_1.html"), self.page("vorschlag_2.html", body=body)]
            code, output = self.run_tool("bilder", *pages, "--out", self.out)
            self.assertEqual(code, 1)
            self.assertIn(expected, output)
            self.assertIn("vorschlag_2.html", output)
            self.assertNotIn("<<VORSCHLAEGE", output)
            self.assertEqual([(path, sorted(p.name for p in path.iterdir())) for path in self.sets()], before)

    def test_browser_errors_become_plain_messages(self):
        from unittest import mock
        from playwright.sync_api import Error as BrowserError
        with mock.patch.object(vorschlaege, "capture", side_effect=BrowserError("Executable doesn't exist\nmehr")):
            code, output = self.run_tool("bilder", *self.pages("#ff0000", "#0000ff"), "--out", self.out)
        self.assertEqual(code, 1)
        self.assertIn("FEHLER: Der Browser meldet einen Fehler: Executable doesn't exist", output)
        self.assertEqual(self.sets(), [])


if __name__ == "__main__":
    unittest.main()
