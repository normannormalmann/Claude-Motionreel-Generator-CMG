"""Tests für den Bewegungsbaukasten (tools/bewegung.js): reine Funktionen der Zeit, eingebunden aus dem Projektordner."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "studio-vorlage" / "bewegung.js"
sys.path.insert(0, str(ROOT / "studio-vorlage"))

import pruefen  # noqa: E402

PAGE = """<!doctype html><html><head><meta charset="utf-8"></head><body>
<script src="../../tools/bewegung.js"></script></body></html>"""


class MotionKitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("Playwright nicht installiert")
        cls.dir = Path(tempfile.mkdtemp(prefix="cmg-bewegung-test-"))
        (cls.dir / "tools").mkdir()
        shutil.copy(KIT, cls.dir / "tools" / "bewegung.js")
        project = cls.dir / "projekte" / "gespraech"
        project.mkdir(parents=True)
        (project / "animation.html").write_text(PAGE, encoding="utf-8")
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()
        cls.page = cls.browser.new_page()
        cls.errors = []
        cls.page.on("pageerror", lambda error: cls.errors.append(str(error)))
        cls.page.goto((project / "animation.html").as_uri())

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        shutil.rmtree(cls.dir, ignore_errors=True)

    def js(self, expression):
        return self.page.evaluate("() => { const B = window.BEWEGUNG; return " + expression + "; }")

    def test_kit_loads_from_the_project_folder_without_errors(self):
        self.assertEqual(self.errors, [])
        self.assertEqual(self.js("typeof B.wert"), "function")
        self.assertTrue(self.js("Object.isFrozen(B)"))

    def test_kit_itself_follows_the_studio_rules(self):
        report = pruefen.Report()
        pruefen.check_code(KIT.read_text(encoding="utf-8"), KIT.name, report)
        self.assertEqual(report.lines, [])

    def test_curves_start_at_zero_end_at_one_and_differ_by_role(self):
        for name in ("auftritt", "abgang", "weich", "linear", "power2.out", "back.inOut", "bounce.out", "expo.in"):
            self.assertAlmostEqual(self.js("B.kurve('%s')(0)" % name), 0, places=6, msg=name)
            self.assertAlmostEqual(self.js("B.kurve('%s')(1)" % name), 1, places=6, msg=name)
        self.assertGreater(self.js("B.kurve('auftritt')(0.3)"), 0.7)
        self.assertLess(self.js("B.kurve('abgang')(0.7)"), 0.3)
        self.assertAlmostEqual(self.js("B.kurve('weich')(0.5)"), 0.5, places=3)
        self.assertAlmostEqual(self.js("B.kurve('ease')(0.5)"), 0.8024, places=3)
        self.assertGreater(self.js("Math.max(...Array.from({length: 50}, (_, i) => B.kurve('ueberschwung')(i / 49)))"), 1.05)

    def test_curve_accepts_four_numbers_and_functions_and_rejects_unknown_names(self):
        self.assertAlmostEqual(self.js("B.kurve([0, 0, 1, 1])(0.25)"), 0.25, places=4)
        self.assertEqual(self.js("B.kurve((p) => p * 2)(0.4)"), 0.8)
        self.assertIn("Unbekannte Kurve", self.js("(() => { try { B.kurve('wackel'); } catch (e) { return e.message; } })()"))

    def test_value_holds_before_the_start_and_after_the_end(self):
        self.assertEqual(self.js("B.wert(0.5, 1, 2, 10, 50, 'linear')"), 10)
        self.assertAlmostEqual(self.js("B.wert(2, 1, 2, 10, 50, 'linear')"), 30, places=4)
        self.assertEqual(self.js("B.wert(9, 1, 2, 10, 50, 'linear')"), 50)
        self.assertEqual(self.js("B.fortschritt(1, 1, 0)"), 1)
        self.assertEqual(self.js("B.fortschritt(0.9, 1, 0)"), 0)

    def test_track_reads_key_points_without_remembering_anything(self):
        track = "[[1, 0], [2, 100, 'linear'], [4, 100], [5, 0, 'linear']]"
        values = self.js("[0, 1.5, 3, 4.5, 9, 1.5].map((t) => B.spur(%s, t))" % track)
        self.assertEqual([round(value, 3) for value in values], [0, 50, 100, 50, 0, 50])
        self.assertIn("mindestens einen Punkt", self.js("(() => { try { B.spur([], 1); } catch (e) { return e.message; } })()"))

    def test_burst_rises_then_fades_back_to_zero(self):
        values = self.js("[-1, 0, 0.1, 0.2, 0.5, 0.7, 3].map((age) => B.stoss(age, 0.2, 0.6))")
        self.assertEqual(values[0], 0)
        self.assertEqual(values[1], 0)
        self.assertGreater(values[2], 0.5)
        self.assertAlmostEqual(values[3], 1, places=5)
        self.assertTrue(0 < values[5] < values[4] < 1)
        self.assertAlmostEqual(values[6], 0, places=5)

    def test_spring_settles_at_one_in_every_damping_range(self):
        for stiffness, damping in ((170, 12), (100, 20), (100, 40)):
            call = "B.feder(%s, {}, {})".format(stiffness, damping)
            self.assertEqual(self.js(call % 0), 0)
            self.assertAlmostEqual(self.js(call % 5), 1, places=3)
        self.assertGreater(self.js("Math.max(...Array.from({length: 100}, (_, i) => B.feder(i / 50, 170, 12)))"), 1.05)
        self.assertLessEqual(self.js("Math.max(...Array.from({length: 100}, (_, i) => B.feder(i / 20, 100, 40)))"), 1.0001)

    def test_random_numbers_repeat_for_the_same_seed(self):
        first = self.js("(() => { const z = B.zufall(7); return [z(), z(), z()]; })()")
        again = self.js("(() => { const z = B.zufall(7); return [z(), z(), z()]; })()")
        other = self.js("(() => { const z = B.zufall(8); return [z(), z(), z()]; })()")
        self.assertEqual(first, again)
        self.assertNotEqual(first, other)
        self.assertTrue(all(0 <= value < 1 for value in first + other))
        self.assertEqual(len(set(first)), 3)

    def test_stagger_steps_and_helpers(self):
        self.assertAlmostEqual(self.js("B.staffel(2, 3, 0.08)"), 2.24, places=6)
        self.assertEqual(self.js("[0, 0.08, 0.09, 0.5].map((t) => B.stufen(t, 12))"), [0, 0, 1 / 12, 0.5])
        self.assertEqual(self.js("[B.begrenzen(-2), B.begrenzen(5), B.begrenzen(7, 0, 10), B.mischen(10, 20, 0.25)]"),
                         [0, 1, 7, 12.5])


if __name__ == "__main__":
    unittest.main()
