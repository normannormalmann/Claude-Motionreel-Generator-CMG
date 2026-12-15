"""Tests für das Render-Werkzeug im Studio-Ordner (rendern.py)."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "studio-vorlage"))

import rendern  # noqa: E402
import sprecher  # noqa: E402

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:100vw;height:100vh;overflow:hidden;background:#f4efe6}
#box{position:absolute;top:30vh;width:20vw;height:40vh;background:#ff5a1f}
</style></head><body><div id="box"></div>%s<script>
window.seek = (t) => { document.getElementById('box').style.left = (10 + t * 30) + 'vw'; };
window.seek(0);
</script></body></html>"""
TIMELINE = '<script>window.ZEITLEISTE = {dauer: 0.5, abschnitte: []};</script>'


def run(argv):
    output = io.StringIO()
    with contextlib.redirect_stdout(output), mock.patch.object(sys.stdout, "reconfigure", create=True), \
            mock.patch.object(sys.stderr, "reconfigure", create=True):
        code = rendern.main(argv)
    return code, output.getvalue()


def probe(video):
    return subprocess.run([shutil.which("ffmpeg"), "-hide_banner", "-i", str(video)],
                          capture_output=True).stderr.decode("utf-8", "replace")


class PlanningTests(unittest.TestCase):
    def test_frame_count_covers_the_whole_duration(self):
        self.assertEqual(rendern.frame_count(2, 30), 60)
        self.assertEqual(rendern.frame_count(24.149, 30), 725)
        self.assertEqual(rendern.frame_count(0.01, 30), 1)

    def test_odd_or_tiny_sizes_and_bad_rates_are_rejected(self):
        for width, height, fps in ((961, 540, 30), (960, 541, 30), (0, 540, 30), (960, 540, 0), (960, 540, 500)):
            with self.assertRaises(rendern.RenderError):
                rendern.check_format(width, height, fps)
        rendern.check_format(960, 540, 30)
        rendern.check_format(1080, 1920, 60)

    def test_duration_comes_from_the_call_then_from_the_timeline_plus_tail(self):
        self.assertEqual(rendern.choose_duration(12.5, 20.0, 1.0), 12.5)
        self.assertEqual(rendern.choose_duration(None, 20.0, 1.0), 21.0)
        for requested, timeline in ((None, None), (0, None), (-3, 20.0), (99999, None)):
            with self.assertRaises(rendern.RenderError):
                rendern.choose_duration(requested, timeline, 1.0)

    def test_contact_sheet_frames_are_spread_evenly(self):
        self.assertEqual(rendern.contact_frames(120, 12), [5, 15, 25, 35, 45, 55, 65, 75, 85, 95, 105, 115])
        self.assertEqual(rendern.contact_frames(3, 12), [0, 1, 2])

    def test_contact_sheet_shows_every_scene_start_and_fills_up_evenly(self):
        scenes = [{"name": "Intro", "start": 0}, {"name": "Produkt", "start": 4.5}, {"name": "Ende", "start": 7.99}]
        marked = rendern.scene_frames(scenes, 30, 240)
        self.assertEqual(marked, {9: 1, 144: 2, 239: 3})
        frames = rendern.contact_frames(240, 12, scene_frames=marked)
        self.assertEqual(len(frames), 12)
        self.assertEqual(frames, sorted(set(frames)))
        self.assertTrue({9, 144, 239} <= set(frames))
        self.assertEqual(rendern.contact_frames(240, 2, scene_frames=marked), [9, 239])
        self.assertEqual(rendern.contact_frames(120, 12, scene_frames={500: 1, -3: 2}),
                         rendern.contact_frames(120, 12))

    def test_contact_sheet_covers_the_whole_video_when_there_are_more_scenes_than_places(self):
        marked = rendern.scene_frames([{"start": number * 3} for number in range(20)], 30, 1800)
        frames = rendern.contact_frames(1800, 12, scene_frames=marked)
        self.assertEqual(len(frames), 12)
        self.assertTrue(set(frames) <= set(marked))
        self.assertLess(frames[0], 150)
        self.assertGreater(frames[-1], 1650)

    def test_encoding_uses_the_chosen_frame_rate_and_a_widely_playable_format(self):
        command = rendern.encode_command("ffmpeg", Path("bilder"), 30, "libx264", Path("aus.mp4"))
        self.assertEqual(command[command.index("-framerate") + 1], "30")
        self.assertEqual(command[command.index("-pix_fmt") + 1], "yuv420p")
        self.assertEqual(command[command.index("-c:v") + 1], "libx264")
        self.assertLess(command.index("-framerate"), command.index("-i"))

    def test_fallback_encoder_gets_a_bitrate_because_it_has_no_quality_default(self):
        self.assertNotIn("-b:v", rendern.encode_command("ffmpeg", Path("b"), 30, "libx264", Path("a.mp4"), 1500000))
        fallback = rendern.encode_command("ffmpeg", Path("b"), 30, "libopenh264", Path("a.mp4"), 1500000)
        self.assertEqual(fallback[fallback.index("-b:v") + 1], "1500000")

    def test_output_must_be_an_mp4_file(self):
        with tempfile.TemporaryDirectory() as folder:
            for wrong in (Path(folder), Path(folder) / "film", Path(folder) / "film.mov"):
                with self.assertRaises(rendern.RenderError):
                    rendern.check_output(wrong)
            rendern.check_output(Path(folder) / "film_vorschau.mp4")

    def test_video_shorter_than_the_narration_is_rejected(self):
        with self.assertRaises(rendern.RenderError) as caught:
            rendern.check_sound_fits(20.0, 24.1)
        self.assertIn("--dauer", str(caught.exception))
        rendern.check_sound_fits(24.1, 24.1)
        rendern.check_sound_fits(5.0, None)

    def test_music_alone_is_faded_out_at_the_end(self):
        command = rendern.music_command("ffmpeg", Path("stumm.mp4"), "assets/lied.mp3", 10.0, Path("aus.mp4"))
        self.assertIn("afade=t=out:st=9.000", command[command.index("-filter_complex") + 1])
        self.assertIn("-shortest", command)

    def test_progress_is_printed_by_time_and_written_for_the_studio(self):
        with tempfile.TemporaryDirectory() as folder:
            target, now = Path(folder) / "fortschritt.json", [0.0]
            progress = rendern.Progress(100, target, clock=lambda: now[0])
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                for done in range(1, 101):
                    now[0] += 0.2
                    progress.frame(done)
                    if done == 50:
                        written = json.loads(target.read_text(encoding="utf-8"))
                        self.assertEqual((written["schritt"], written["gesamt"]), ("bilder", 100))
                        self.assertIn(written["fertig"], range(47, 51))  # höchstens eine halbe Sekunde alt
            self.assertEqual(output.getvalue().count("von 100 Bildern"), 3)
            progress.write("kodieren")
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["schritt"], "kodieren")
            progress.close()
            self.assertFalse(target.exists())
        rendern.Progress(5).frame(5)  # ohne Studio: keine Datei, kein Fehler

    def test_leftovers_of_killed_runs_are_removed_but_fresh_folders_stay(self):
        old, fresh = (Path(tempfile.mkdtemp(prefix=rendern.TEMP_PREFIX)) for _ in range(2))
        self.addCleanup(shutil.rmtree, fresh, ignore_errors=True)
        self.addCleanup(shutil.rmtree, old, ignore_errors=True)
        long_ago = time.time() - rendern.STALE_TEMP_SECONDS - 60
        os.utime(old, (long_ago, long_ago))
        rendern.remove_stale_temp()
        self.assertFalse(old.exists())
        self.assertTrue(fresh.exists())

    def test_locked_target_does_not_lose_the_finished_video(self):
        with tempfile.TemporaryDirectory() as folder:
            finished, output = Path(folder) / "fertig.mp4", Path(folder) / "film.mp4"
            finished.write_bytes(b"video")
            real_move, calls = shutil.move, []

            def move(source, target):
                calls.append(target)
                if len(calls) == 1:
                    raise PermissionError("gesperrt")
                return real_move(source, target)

            with mock.patch.object(rendern.shutil, "move", move), contextlib.redirect_stdout(io.StringIO()) as output_text:
                delivered = rendern.deliver(finished, output)
            self.assertNotEqual(delivered, output)
            self.assertEqual(delivered.read_bytes(), b"video")
            self.assertIn("HINWEIS", output_text.getvalue())

    def test_default_contact_sheet_lies_next_to_the_video(self):
        self.assertEqual(rendern.contact_path(Path("exports/g/film_vorschau.mp4"), None),
                         Path("exports/g/film_vorschau_kontakt.jpg"))
        self.assertEqual(rendern.contact_path(Path("a.mp4"), "b.jpg"), Path("b.jpg"))


class ContactSheetTests(unittest.TestCase):
    def test_contact_sheet_is_a_grid_of_the_chosen_frames(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for index in range(6):
                Image.new("RGB", (160, 90), (index * 40, 0, 0)).save(rendern.frame_path(folder, index))
            sheet = folder / "sheet.jpg"
            rendern.write_contact_sheet(folder, [0, 1, 2, 3, 4, 5], 10, sheet)
            with Image.open(sheet) as image:
                columns, rows = rendern.CONTACT_COLUMNS, 2
                self.assertEqual(image.size, (columns * rendern.CONTACT_THUMB_WIDTH,
                                              rows * round(rendern.CONTACT_THUMB_WIDTH * 90 / 160)))


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg nicht installiert")
class RenderTests(unittest.TestCase):
    def setUp(self):
        try:
            import playwright  # noqa: F401
        except ImportError:
            self.skipTest("Playwright nicht installiert")
        self.dir = Path(tempfile.mkdtemp(prefix="cmg-rendern-test-"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.out = self.dir / "exports" / "film_vorschau.mp4"

    def page(self, extra=""):
        path = self.dir / "animation.html"
        path.write_text(PAGE % extra, encoding="utf-8")
        return str(path)

    def render(self, *arguments, extra=""):
        return run([self.page(extra), "--out", str(self.out), "--breite", "160", "--hoehe", "90", "--fps", "10",
                    *arguments])

    def test_animation_becomes_a_video_with_contact_sheet_and_no_leftovers(self):
        before = set(Path(tempfile.gettempdir()).glob(rendern.TEMP_PREFIX + "*"))
        code, output = self.render("--dauer", "1")
        self.assertEqual(code, 0, output)
        info = probe(self.out)
        self.assertIn("Duration: 00:00:01.00", info)
        self.assertIn("160x90", info)
        self.assertIn("10 fps", info)
        self.assertIn("yuv420p", info)
        self.assertNotIn("Audio:", info)
        self.assertTrue((self.out.parent / "film_vorschau_kontakt.jpg").exists())
        self.assertIn(str(self.out), output)
        self.assertEqual(set(Path(tempfile.gettempdir()).glob(rendern.TEMP_PREFIX + "*")), before)

    def test_length_comes_from_the_timeline_of_the_page(self):
        code, output = self.render("--ausklang", "0.5", extra=TIMELINE)
        self.assertEqual(code, 0, output)
        self.assertIn("Duration: 00:00:01.00", probe(self.out))

    def test_without_any_length_the_tool_says_what_is_missing(self):
        code, output = self.render()
        self.assertEqual(code, 1, output)
        self.assertIn("--dauer", output)
        self.assertFalse(self.out.exists())

    def test_narration_is_mixed_in_and_subtitles_are_copied(self):
        sound = self.dir / "ton"
        sound.mkdir()
        sprecher.write_wav(sound / "sprecher.wav", (1000).to_bytes(2, "little", signed=True) * 12000)
        (sound / "untertitel.srt").write_text("1\n00:00:00,000 --> 00:00:00,500\nHallo\n", encoding="utf-8")
        code, output = self.render("--dauer", "1", "--ton", str(sound))
        self.assertEqual(code, 0, output)
        info = probe(self.out)
        self.assertIn("Audio: aac", info)
        self.assertIn("Duration: 00:00:01", info)
        self.assertEqual((self.out.parent / "film_vorschau.srt").read_text(encoding="utf-8").splitlines()[2], "Hallo")

    def test_narration_longer_than_the_requested_length_stops_before_rendering(self):
        sound = self.dir / "ton"
        sound.mkdir()
        sprecher.write_wav(sound / "sprecher.wav", (1000).to_bytes(2, "little", signed=True) * 48000)
        code, output = self.render("--dauer", "1", "--ton", str(sound))
        self.assertEqual(code, 1, output)
        self.assertIn("kürzer als die Sprecherstimme", output)
        self.assertFalse(self.out.exists())

    def test_music_without_narration_becomes_the_sound(self):
        music = self.dir / "lied.wav"
        sprecher.write_wav(music, (1000).to_bytes(2, "little", signed=True) * 12000)
        code, output = self.render("--dauer", "2", "--musik", str(music))
        self.assertEqual(code, 0, output)
        info = probe(self.out)
        self.assertIn("Audio: aac", info)
        self.assertIn("Duration: 00:00:02", info)

    def test_existing_video_is_replaced_and_seek_may_return_a_big_object_or_promise(self):
        self.out.parent.mkdir(parents=True)
        self.out.write_bytes(b"alt")
        path = self.dir / "mit umlaut ö.html"
        path.write_text("<!doctype html><html><body><script>const gross = Array.from({length: 20000}, (_, i) => "
                        "({i, kind: document.body}));\nwindow.seek = (t) => (t > 0.5 ? Promise.resolve(gross) : gross);"
                        "</script></body></html>", encoding="utf-8")
        started = time.time()
        code, output = run([str(path), "--out", str(self.out), "--dauer", "1", "--breite", "160", "--hoehe", "90",
                            "--fps", "10"])
        self.assertEqual(code, 0, output)
        self.assertLess(time.time() - started, 10)
        self.assertGreater(self.out.stat().st_size, 100)

    def test_failed_render_leaves_no_working_folder(self):
        before = set(Path(tempfile.gettempdir()).glob(rendern.TEMP_PREFIX + "*"))
        path = self.dir / "leer.html"
        path.write_text("<!doctype html><html><body>Hallo</body></html>", encoding="utf-8")
        self.assertEqual(run([str(path), "--out", str(self.out), "--dauer", "1"])[0], 1)
        self.assertEqual(set(Path(tempfile.gettempdir()).glob(rendern.TEMP_PREFIX + "*")), before)

    def test_studio_can_follow_the_progress(self):
        target = self.dir / "fortschritt.json"
        seen = []
        real_write = rendern.Progress.write

        def write(progress, step, done=None):
            real_write(progress, step, done)
            if target.exists():
                seen.append(json.loads(target.read_text(encoding="utf-8")))

        with mock.patch.dict(os.environ, {rendern.PROGRESS_VARIABLE: str(target)}), \
                mock.patch.object(rendern.Progress, "write", write):
            code, output = self.render("--dauer", "1")
        self.assertEqual(code, 0, output)
        self.assertIn({"schritt": "bilder", "fertig": 10, "gesamt": 10}, seen)
        self.assertEqual(seen[-1]["schritt"], "kodieren")
        self.assertFalse(target.exists())

    def test_page_without_seek_is_rejected(self):
        path = self.dir / "leer.html"
        path.write_text("<!doctype html><html><body>Hallo</body></html>", encoding="utf-8")
        code, output = run([str(path), "--out", str(self.out), "--dauer", "1"])
        self.assertEqual(code, 1, output)
        self.assertIn("window.seek", output)

    def test_script_error_while_rendering_stops_with_a_clear_message(self):
        path = self.dir / "kaputt.html"
        path.write_text("<!doctype html><html><body><script>window.seek = (t) => { if (t > 0.3) "
                        "throw new Error('Szene fehlt'); };</script></body></html>", encoding="utf-8")
        code, output = run([str(path), "--out", str(self.out), "--dauer", "1", "--breite", "160", "--hoehe", "90",
                            "--fps", "10"])
        self.assertEqual(code, 1, output)
        self.assertIn("Szene fehlt", output)
        self.assertIn("0.4 s", output)
        self.assertFalse(self.out.exists())


class InputTests(unittest.TestCase):
    def test_missing_file_is_reported(self):
        code, output = run(["gibt-es-nicht.html", "--out", "aus.mp4", "--dauer", "1"])
        self.assertEqual(code, 1)
        self.assertIn("nicht gefunden", output)

    def test_missing_narration_is_reported_before_rendering(self):
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "a.html"
            page.write_text(PAGE % "", encoding="utf-8")
            code, output = run([str(page), "--out", str(Path(folder) / "aus.mp4"), "--dauer", "1",
                                "--ton", str(Path(folder) / "ton")])
        self.assertEqual(code, 1)
        self.assertIn("sprecher.wav", output)


if __name__ == "__main__":
    unittest.main()
