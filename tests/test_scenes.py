"""Tests für die Szenen der Zeitleiste (szenen.py) und ihren Weg ins Studio."""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "studio-vorlage"))
sys.path.insert(0, str(ROOT / "studio-app"))

import media_files  # noqa: E402
import rendern  # noqa: E402
import szenen  # noqa: E402

SECTIONS = [
    {"szene": "Szene 1: Aufhänger", "text": "Warum hat der Mond Phasen?", "start": 0.1, "ende": 2.0},
    {"szene": "Szene 1: Aufhänger", "text": "Seine Form ändert sich gar nicht.", "start": 2.4, "ende": 5.0},
    {"szene": "Szene 2: Die helle Hälfte", "text": "Die Sonne beleuchtet eine Hälfte.", "start": 6.0, "ende": 9.0},
]

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:100vw;height:100vh;overflow:hidden;background:#fff;font-family:sans-serif}
div{position:absolute;left:10vw}
</style></head><body>
<div id="titel" style="top:10vh"><span>Der</span> <span>Mond</span> <span id="spaet">leuchtet</span></div>
<div id="marke" style="top:40vh">Halbmond</div>
<div id="unsichtbar" style="top:60vh;opacity:0">Nie zu sehen</div>
<div id="untertitel" style="top:80vh"></div>
<svg width="100" height="40" style="position:absolute;top:50vh"><text x="5" y="20">23,5°</text><text x="5" y="35">N</text></svg>
<script>
%s
window.seek = (t) => {
  document.getElementById('spaet').style.opacity = t > 1 ? 1 : 0;
  document.getElementById('marke').style.display = t >= 2 ? 'block' : 'none';
  document.getElementById('untertitel').textContent = t < 2 ? 'Warum hat der Mond' : 'Die Sonne beleuchtet';
};
window.seek(0);
</script></body></html>"""
OWN_SCENES = "window.SZENEN = [{name: 'Produkt', start: 2}, {name: 'Intro', start: 0}];"
TIMELINE = ("window.ZEITLEISTE = {dauer: 3, abschnitte: [{szene: 'Szene 1: Frage', text: 'Warum hat der Mond Phasen?', "
            "start: 0.1, ende: 1.5}, {szene: 'Szene 2: Antwort', text: 'Die Sonne beleuchtet eine Hälfte.', start: 2.3, ende: 3}]};")


def run(argv):
    output = io.StringIO()
    with contextlib.redirect_stdout(output), mock.patch.object(sys.stdout, "reconfigure", create=True), \
            mock.patch.object(sys.stderr, "reconfigure", create=True):
        code = rendern.main(argv)
    return code, output.getvalue()


class SceneBuildingTests(unittest.TestCase):
    def test_narration_headings_become_scenes_cut_in_the_pause_between_them(self):
        scenes = szenen.build_scenes({"szenen": None, "abschnitte": SECTIONS}, 10.0)
        self.assertEqual([(s["name"], s["start"], s["ende"]) for s in scenes],
                         [("Szene 1: Aufhänger", 0.0, 5.5), ("Szene 2: Die helle Hälfte", 5.5, 10.0)])
        self.assertEqual(scenes[0]["sprechertext"], ["Warum hat der Mond Phasen?", "Seine Form ändert sich gar nicht."])
        self.assertEqual(scenes[1]["sprechertext"], ["Die Sonne beleuchtet eine Hälfte."])

    def test_scenes_named_by_the_animation_win_and_still_get_their_narration(self):
        own = [{"name": "Zweite", "start": 4.0}, {"name": "", "start": 0.5}, {"name": "Zu spät", "start": 99},
               {"name": "Kaputt", "start": None}, "unsinn"]
        scenes = szenen.build_scenes({"szenen": own, "abschnitte": SECTIONS}, 10.0)
        self.assertEqual([(s["name"], s["start"], s["ende"]) for s in scenes], [("Szene 1", 0.0, 4.0), ("Zweite", 4.0, 10.0)])
        self.assertEqual(len(scenes[0]["sprechertext"]), 2)
        self.assertEqual(scenes[1]["sprechertext"], ["Die Sonne beleuchtet eine Hälfte."])

    def test_unusable_scenes_of_the_animation_fall_back_to_the_narration(self):
        own = [{"name": "Kaputt", "start": None}, {"name": "Zu spät", "start": 99}]
        scenes = szenen.build_scenes({"szenen": own, "abschnitte": SECTIONS}, 10.0)
        self.assertEqual([scene["name"] for scene in scenes], ["Szene 1: Aufhänger", "Szene 2: Die helle Hälfte"])

    def test_spoken_single_word_titles_stay_listed_as_texts(self):
        kept = szenen.without_spoken(["Mond", "Warum hat der Mond"], ["Warum hat der Mond Phasen?"])
        self.assertEqual(kept, ["Mond"])

    def test_page_without_scene_information_has_no_scenes(self):
        for nothing in ({"szenen": None, "abschnitte": None}, {}, None, {"szenen": [], "abschnitte": []}):
            self.assertEqual(szenen.build_scenes(nothing, 10.0), [])

    def test_long_names_and_many_scenes_are_limited(self):
        own = [{"name": "x" * 500, "start": index} for index in range(200)]
        scenes = szenen.build_scenes({"szenen": own}, 500.0)
        self.assertEqual(len(scenes), szenen.MAX_SCENES)
        self.assertEqual(len(scenes[0]["name"]), szenen.MAX_NAME_CHARS)

    def test_subtitles_duplicates_and_single_letters_are_not_listed_as_texts(self):
        texts = ["Halbmond", "Warum hat der Mond", "N", "Halbmond", "  Tilt:   23,5° "] + ["Text {}".format(i) for i in range(30)]
        kept = szenen.without_spoken(texts, ["Warum hat der Mond Phasen?"])
        self.assertEqual(kept[:3], ["Halbmond", "Tilt: 23,5°", "Text 0"])
        self.assertEqual(len(kept), szenen.MAX_TEXTS)

    def test_scene_file_lies_next_to_the_video_and_a_stale_one_is_removed(self):
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "film_vorschau.mp4"
            scenes = szenen.build_scenes({"abschnitte": SECTIONS}, 10.0)
            target = szenen.write(video, 10.0, scenes)
            self.assertEqual(target, Path(folder) / "film_vorschau.szenen.json")
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["szenen"][1]["name"], "Szene 2: Die helle Hälfte")
            self.assertIsNone(szenen.write(video, 10.0, []))
            self.assertFalse(target.exists())


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg nicht installiert")
class RenderedScenesTests(unittest.TestCase):
    def setUp(self):
        try:
            import playwright  # noqa: F401
        except ImportError:
            self.skipTest("Playwright nicht installiert")
        self.dir = Path(tempfile.mkdtemp(prefix="cmg-szenen-test-"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.out = self.dir / "film_vorschau.mp4"

    def render(self, script):
        page = self.dir / "animation.html"
        page.write_text(PAGE % script, encoding="utf-8")
        code, output = run([str(page), "--out", str(self.out), "--dauer", "4", "--breite", "320", "--hoehe", "180",
                            "--fps", "5"])
        self.assertEqual(code, 0, output)
        return output

    def test_scenes_of_the_animation_are_saved_with_the_texts_visible_in_each(self):
        output = self.render(OWN_SCENES)
        self.assertIn("Szenen für die Zeitleiste", output)
        data = json.loads(szenen.sidecar(self.out).read_text(encoding="utf-8"))
        self.assertEqual(data["dauer"], 4.0)
        intro, product = data["szenen"]
        self.assertEqual((intro["name"], intro["start"], intro["ende"]), ("Intro", 0.0, 2.0))
        # Wörter eines Titels gehören zusammen; was (noch) unsichtbar ist, fehlt.
        self.assertIn("Der Mond", intro["texte"])
        self.assertIn("Der Mond leuchtet", intro["texte"])
        self.assertIn("23,5°", intro["texte"])
        self.assertNotIn("Halbmond", intro["texte"])
        self.assertIn("Halbmond", product["texte"])
        for scene in data["szenen"]:
            self.assertNotIn("Nie zu sehen", scene["texte"])
            self.assertNotIn("N", scene["texte"])

    def test_narration_scenes_list_what_is_spoken_and_leave_out_the_subtitles(self):
        self.render(TIMELINE)
        first, second = json.loads(szenen.sidecar(self.out).read_text(encoding="utf-8"))["szenen"]
        self.assertEqual((first["name"], first["sprechertext"]), ("Szene 1: Frage", ["Warum hat der Mond Phasen?"]))
        self.assertEqual(second["start"], 1.9)
        self.assertNotIn("Warum hat der Mond", first["texte"])
        self.assertNotIn("Die Sonne beleuchtet", second["texte"])
        self.assertIn("Halbmond", second["texte"])

    def test_video_without_scenes_gets_a_note_and_loses_an_outdated_scene_file(self):
        szenen.sidecar(self.out).write_text("{}", encoding="utf-8")
        output = self.render("")
        self.assertIn("HINWEIS Keine Szenen", output)
        self.assertFalse(szenen.sidecar(self.out).exists())
        self.assertTrue(self.out.exists())

    def test_broken_scene_information_never_costs_the_video(self):
        output = self.render("window.SZENEN = [{get name() { throw new Error('kaputt'); }, start: 0}];")
        self.assertTrue(self.out.exists())
        self.assertIn("Video gespeichert", output)


class StudioScenesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name) / "exports" / "gespraech"
        self.folder.mkdir(parents=True)
        self.video = self.folder / "film_vorschau.mp4"
        self.video.write_bytes(b"\x00" * 10)

    def listed(self):
        files = media_files.list_media(self.temp.name, "exports", "gespraech")
        return next(entry for entry in files if entry["name"] == "film_vorschau.mp4")

    def write(self, data):
        szenen.sidecar(self.video).write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def test_video_is_listed_with_its_scenes(self):
        self.assertNotIn("scenes", self.listed())
        self.write({"dauer": 10.0, "szenen": szenen.build_scenes({"abschnitte": SECTIONS}, 10.0)})
        entry = self.listed()
        self.assertEqual(entry["duration"], 10.0)
        self.assertEqual(entry["scenes"][0], {"name": "Szene 1: Aufhänger", "start": 0.0, "end": 5.5, "texts": [],
                                             "spoken": ["Warum hat der Mond Phasen?", "Seine Form ändert sich gar nicht."]})
        # Die Szenendatei selbst erscheint nicht als Datei in der Galerie.
        self.assertEqual(len(media_files.list_media(self.temp.name, "exports", "gespraech")), 1)

    def test_broken_or_hostile_scene_files_are_ignored_or_trimmed(self):
        for broken in ("kaputt", "[]", {"dauer": "x", "szenen": []}, {"dauer": 5, "szenen": "nein"},
                       {"dauer": 5, "szenen": [{"name": "A", "start": 4, "ende": 2}]}):
            self.write(broken)
            self.assertNotIn("scenes", self.listed(), broken)
        self.write({"dauer": 8, "szenen": [
            {"name": "x" * 900, "start": 0, "ende": 4, "sprechertext": ["s" * 5000, 7], "texte": ["t" * 900] * 50},
            {"name": 5, "start": "1", "ende": 2}, "unsinn", {"name": "B", "start": 4, "ende": 99}]})
        scenes = self.listed()["scenes"]
        self.assertEqual([(len(s["name"]), s["start"], s["end"]) for s in scenes], [(80, 0.0, 4.0), (1, 4.0, 8.0)])
        self.assertEqual((len(scenes[0]["spoken"]), len(scenes[0]["spoken"][0])), (1, 400))
        self.assertEqual((len(scenes[0]["texts"]), len(scenes[0]["texts"][0])), (12, 80))
        szenen.sidecar(self.video).write_bytes(b"x" * (media_files.MAX_SCENES_BYTES + 1))
        self.assertNotIn("scenes", self.listed())
        # Nichts davon darf die Dateiliste zum Absturz bringen oder ungültiges JSON erzeugen.
        huge = "9" * 400
        for hostile in ('{"dauer": 8, "szenen": [{"name": "A", "start": 0, "ende": NaN}]}',
                        '{"dauer": Infinity, "szenen": [{"name": "A", "start": 0, "ende": 2}]}',
                        '{"dauer": %s, "szenen": [{"name": "A", "start": 0, "ende": 2}]}' % huge,
                        '{"dauer": 8, "szenen": [{"name": "A", "start": 0, "ende": %s}]}' % huge,
                        '{"dauer": 8, "szenen": [{"name": "  ", "start": 0, "ende": 2}]}',
                        "[" * 100000):
            self.write(hostile)
            json.dumps(self.listed(), allow_nan=False)
            self.assertNotIn("scenes", self.listed(), hostile[:60])
        self.write('{"dauer": 8, "szenen": [{"name": "A", "start": 0, "ende": %s}, {"name": "B", "start": 1, "ende": 2}]}' % huge)
        self.assertEqual([scene["name"] for scene in self.listed()["scenes"]], ["B"])


if __name__ == "__main__":
    unittest.main()
