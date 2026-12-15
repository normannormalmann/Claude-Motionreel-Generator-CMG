"""Tests für die Werkzeuge im Studio-Ordner: Sprecherstimme (sprecher.py) und Prüfung (pruefen.py)."""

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

import pruefen  # noqa: E402
import sprecher  # noqa: E402

SCRIPT = """# Szene 1: Aufhänger
Ein Erklärvideo braucht drei Dinge. Einen klaren Gedanken.

Das {CMG|C M G} Studio hilft.
PAUSE: 400

# Szene 2: Schluss
Probier es aus.
"""


def tone(seconds, lead=0.0):
    """Stille, dann ein gleichmäßig lauter Ton."""
    loud = int(sprecher.SAMPLE_RATE * seconds)
    return sprecher.silence(lead * 1000) + (1000).to_bytes(2, "little", signed=True) * loud


def run(module, argv):
    output = io.StringIO()
    with contextlib.redirect_stdout(output), mock.patch.object(sys.stdout, "reconfigure", create=True), \
            mock.patch.object(sys.stderr, "reconfigure", create=True):
        code = module.main(argv)
    return code, output.getvalue()


class ScriptTests(unittest.TestCase):
    def test_script_is_split_into_sections_with_scenes_and_pauses(self):
        sections = sprecher.parse_script(SCRIPT)
        self.assertEqual([s["id"] for s in sections], ["a1", "a2", "a3"])
        self.assertEqual([s["szene"] for s in sections], ["Szene 1: Aufhänger"] * 2 + ["Szene 2: Schluss"])
        self.assertEqual([s["pause_ms"] for s in sections], [0, 400, 0])
        self.assertEqual([s["neue_szene"] for s in sections], [False, False, True])

    def test_markup_separates_caption_from_pronunciation(self):
        section = sprecher.parse_script(SCRIPT)[1]
        self.assertEqual(section["text"], "Das CMG Studio hilft.")
        self.assertEqual(section["gesprochen"], "Das C M G Studio hilft.")

    def test_empty_script_is_rejected(self):
        with self.assertRaises(sprecher.SpeakerError):
            sprecher.parse_script("# Nur eine Überschrift\n\n")

    def test_review_flags_long_sentences_and_crowded_sections(self):
        long_sentence = " ".join(["Wort"] * 25) + "."
        notes = sprecher.review_script(sprecher.parse_script(long_sentence + "\n\nEins. Zwei. Drei. Vier. Fünf."))
        self.assertEqual(len(notes), 2)
        self.assertIn("25 Wörtern", notes[0])
        self.assertIn("5 Sätze", notes[1])
        self.assertEqual(sprecher.review_script(sprecher.parse_script(SCRIPT)), [])


class TimelineTests(unittest.TestCase):
    def test_speech_bounds_ignore_silence_at_the_edges(self):
        start, end = sprecher.speech_bounds(tone(1.0, lead=0.5) + sprecher.silence(300))
        self.assertAlmostEqual(start, 0.5, places=2)
        self.assertAlmostEqual(end, 1.5, places=2)

    def test_exact_word_times_are_used_and_shifted_by_the_section_start(self):
        sections = sprecher.parse_script("Hallo Welt.\n\nNoch eins.")
        words = [{"wort": "Hallo", "start": 0.1, "ende": 0.4}, {"wort": "Welt", "start": 0.5, "ende": 0.9}]
        _, timeline = sprecher.build_timeline(sections, [(tone(1.0), words), (tone(1.0), [])], "edge", "Katja")
        first, second = timeline["abschnitte"]
        self.assertEqual([(w["wort"], w["start"]) for w in first["woerter"]], [("Hallo", 0.1), ("Welt.", 0.5)])
        self.assertAlmostEqual(second["start"], 1.0 + sprecher.GAP_MS / 1000, places=3)
        self.assertEqual(timeline["wortzeiten"], "genau")
        self.assertAlmostEqual(timeline["dauer"], 2.0 + sprecher.GAP_MS / 1000, places=3)

    def test_word_times_are_estimated_without_boundaries(self):
        sections = sprecher.parse_script("Eins zwei drei.")
        _, timeline = sprecher.build_timeline(sections, [(tone(3.0), [])], "google", "Charon")
        starts = [w["start"] for w in timeline["abschnitte"][0]["woerter"]]
        self.assertEqual(timeline["wortzeiten"], "geschaetzt")
        self.assertEqual(starts, sorted(starts))
        self.assertAlmostEqual(starts[0], 0.0, places=1)
        self.assertLess(starts[-1], 3.0)

    def test_pause_and_scene_gap_move_the_next_section(self):
        sections = sprecher.parse_script(SCRIPT)
        audio, timeline = sprecher.build_timeline(sections, [(tone(1.0), [])] * 3, "edge", "Katja")
        third = timeline["abschnitte"][2]
        expected = 3.0 + (sprecher.GAP_MS + 400 + sprecher.SCENE_GAP_MS) / 1000 - 1.0
        self.assertAlmostEqual(third["start"], expected, places=3)
        self.assertAlmostEqual(sprecher.pcm_seconds(audio), timeline["dauer"], places=2)

    def test_captions_break_at_sentence_ends_and_stay_within_two_lines(self):
        text = "Ein Erklärvideo braucht drei Dinge. Einen klaren Gedanken, ruhige Bilder und eine Stimme."
        _, timeline = sprecher.build_timeline(sprecher.parse_script(text), [(tone(6.0), [])], "google", "Charon")
        cues = sprecher.caption_cues(timeline)
        self.assertEqual(cues[0]["text"], "Ein Erklärvideo braucht drei Dinge.")
        for cue in cues:
            lines = cue["text"].split("\n")
            self.assertLessEqual(len(lines), sprecher.CAPTION_LINES)
            self.assertTrue(all(len(line) <= sprecher.CAPTION_LINE_CHARS for line in lines), cue["text"])
            self.assertLess(cue["start"], cue["ende"])
        self.assertIn("00:00:00,000 --> ", sprecher.srt_text(timeline))

    def test_caption_with_one_very_long_word_does_not_fail(self):
        word = "Donaudampfschifffahrtsgesellschaftskapitänsmützenabzeichen"
        _, timeline = sprecher.build_timeline(sprecher.parse_script(word + "."), [(tone(2.0), [])], "edge", "Katja")
        self.assertEqual(sprecher.caption_cues(timeline)[0]["text"], word + ".")

    def test_srt_time_format(self):
        self.assertEqual(sprecher.srt_time(3723.4567), "01:02:03,457")


class SynthesisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.calls = []

    def fake(self, service, text, voice, language, rate, style):
        self.calls.append(text)
        return tone(1.0), [{"wort": text.split()[0], "start": 0.0, "ende": 0.2}]

    def test_unchanged_sections_come_from_the_cache(self):
        arguments = (self.dir, "edge", "Katja", "de-DE", "+0%", "")
        first = sprecher.cached_synthesis(*arguments, "Hallo Welt.", synthesizer=self.fake)
        second = sprecher.cached_synthesis(*arguments, "Hallo Welt.", synthesizer=self.fake)
        sprecher.cached_synthesis(*arguments, "Anderer Text.", synthesizer=self.fake)
        self.assertEqual(self.calls, ["Hallo Welt.", "Anderer Text."])
        self.assertEqual((first[2], second[2]), (False, True))
        self.assertEqual(first[:2], second[:2])

    def test_voice_and_service_are_part_of_the_cache_key(self):
        keys = {sprecher.cache_key(service, voice, "de-DE", "+0%", "", "Text")
                for service in sprecher.SERVICES for voice in ("A", "B")}
        self.assertEqual(len(keys), 4)

    def test_speak_command_writes_all_files(self):
        script = self.dir / "text.txt"
        script.write_text(SCRIPT, encoding="utf-8")
        with mock.patch.object(sprecher, "synthesize", self.fake):
            code, output = run(sprecher, ["sprechen", str(script), "--out", str(self.dir / "ton")])
        self.assertEqual(code, 0, output)
        for name in ("sprecher.wav", "zeitleiste.json", "zeitleiste.js", "untertitel.srt"):
            self.assertTrue((self.dir / "ton" / name).exists(), name)
        timeline = json.loads((self.dir / "ton" / "zeitleiste.json").read_text(encoding="utf-8"))
        self.assertEqual(len(timeline["abschnitte"]), 3)
        self.assertEqual(self.calls[1], "Das C M G Studio hilft.")
        self.assertIn("window.sprechzeit", (self.dir / "ton" / "zeitleiste.js").read_text(encoding="utf-8"))

    def test_google_without_key_explains_what_to_do(self):
        with mock.patch.dict(sprecher.os.environ, {}, clear=True):
            with self.assertRaises(sprecher.SpeakerError) as caught:
                sprecher.synthesize_google("Hallo", "Charon", "de-DE", "")
        self.assertIn("Sprecherstimme", str(caught.exception))

    def test_google_errors_become_clear_messages_without_pointless_retries(self):
        cases = (("credits are depleted", "Guthaben"), ("limit per day", "Tageslimit"),
                 ("API key not valid", "API-Schlüssel"), ("404 NOT_FOUND", "nicht erreichbar"),
                 ("SAFETY", "Inhaltsfilter"))
        for message, expected in cases:
            client = mock.Mock()
            client.interactions.create.side_effect = RuntimeError(message)
            with self.assertRaises(sprecher.SpeakerError) as caught:
                sprecher._google_request(client, {}, sleep=lambda seconds: None)
            self.assertIn(expected, str(caught.exception))
            self.assertEqual(client.interactions.create.call_count, 1, message)

    def test_google_rate_limit_is_retried(self):
        client = mock.Mock()
        audio = mock.Mock()
        audio.output_audio.data = sprecher.base64.b64encode(tone(0.1)).decode("ascii")
        client.interactions.create.side_effect = [RuntimeError("429 RESOURCE_EXHAUSTED"), audio]
        waits = []
        self.assertEqual(sprecher._google_request(client, {}, sleep=waits.append), tone(0.1))
        self.assertEqual(waits, [3])

    def test_unknown_service_is_rejected(self):
        with mock.patch.dict(sprecher.os.environ, {sprecher.SERVICE_VARIABLE: "unbekannt"}):
            with self.assertRaises(sprecher.SpeakerError):
                sprecher.choose_service(None)
        with mock.patch.dict(sprecher.os.environ, {sprecher.SERVICE_VARIABLE: "google"}):
            self.assertEqual(sprecher.choose_service(None), "google")
            self.assertEqual(sprecher.choose_service("edge"), "edge")

    def test_language_comes_from_the_call_then_the_studio_setting_then_german(self):
        with mock.patch.dict(sprecher.os.environ, {}):
            sprecher.os.environ.pop(sprecher.LANGUAGE_VARIABLE, None)
            self.assertEqual(sprecher.choose_language(None), "de-DE")
            sprecher.os.environ[sprecher.LANGUAGE_VARIABLE] = "en-US"
            self.assertEqual(sprecher.choose_language(None), "en-US")
            self.assertEqual(sprecher.choose_language("de-DE"), "de-DE")
            self.assertEqual(sprecher.default_voice("edge", sprecher.choose_language(None)), "en-US-AriaNeural")
            with self.assertRaises(sprecher.SpeakerError):
                sprecher.choose_language("--x")

    def test_voice_comes_from_the_call_then_the_studio_choice_if_it_fits_then_the_default(self):
        with mock.patch.dict(sprecher.os.environ, {sprecher.VOICE_VARIABLE: "de-DE-ConradNeural"}):
            self.assertEqual(sprecher.choose_voice(None, "edge", "de-DE"), "de-DE-ConradNeural")
            self.assertEqual(sprecher.choose_voice("de-DE-KatjaNeural", "edge", "de-DE"), "de-DE-KatjaNeural")
            self.assertEqual(sprecher.choose_voice(None, "edge", "en-US"), "en-US-AriaNeural", "andere Sprache")
            self.assertEqual(sprecher.choose_voice(None, "google", "de-DE"), "Charon", "anderer Dienst")
        with mock.patch.dict(sprecher.os.environ, {sprecher.VOICE_VARIABLE: "Kore"}):
            self.assertEqual(sprecher.choose_voice(None, "google", "en-US"), "Kore")
            self.assertEqual(sprecher.choose_voice(None, "edge", "de-DE"), "de-DE-KatjaNeural")

    def test_sample_speaks_one_sentence_in_the_language_of_the_voice(self):
        calls = []

        def fake(service, spoken, voice, language, rate, style):
            calls.append((service, spoken, voice, language))
            return tone(0.5), []

        target = self.dir / "probe" / "probe.wav"
        with mock.patch.object(sprecher, "synthesize", fake), mock.patch.dict(sprecher.os.environ, {}):
            sprecher.os.environ.pop(sprecher.VOICE_VARIABLE, None)
            code, output = run(sprecher, ["probe", "--out", str(target), "--dienst", "edge", "--sprache", "en-US",
                                          "--stimme", "en-US-GuyNeural"])
        self.assertEqual(code, 0, output)
        self.assertEqual(calls, [("edge", sprecher.SAMPLE_TEXTS["en"], "en-US-GuyNeural", "en-US")])
        self.assertAlmostEqual(sprecher.pcm_seconds(sprecher.read_wav(target)), 0.5, places=2)

    def test_google_voices_are_listed_as_json_for_the_studio(self):
        code, output = run(sprecher, ["stimmen", "--dienst", "google", "--json"])
        voices = json.loads(output)
        self.assertEqual(code, 0)
        self.assertIn({"name": "Kore", "gender": ""}, voices)
        self.assertEqual(len(voices), len(sprecher.GOOGLE_VOICES))
        self.assertIn("Kore", run(sprecher, ["stimmen", "--dienst", "google"])[1])

    def test_studio_language_is_used_for_speaking_and_named_by_the_check(self):
        text = self.dir / "text.txt"
        text.write_text("The sky is blue.", encoding="utf-8")
        calls = []

        def fake(service, spoken, voice, language, rate, style):
            calls.append((voice, language))
            return tone(1.0), []

        with mock.patch.dict(sprecher.os.environ, {sprecher.LANGUAGE_VARIABLE: "en-US",
                                                   sprecher.SERVICE_VARIABLE: "edge"}), \
                mock.patch.object(sprecher, "synthesize", fake):
            code, output = run(sprecher, ["sprechen", str(text), "--out", str(self.dir / "ton")])
            self.assertEqual((code, calls), (0, [("en-US-AriaNeural", "en-US")]), output)
            self.assertIn("en-US", run(sprecher, ["pruefen", str(text)])[1])

    def test_mix_filter_adds_quiet_music_only_when_given(self):
        self.assertNotIn("amix", sprecher.mix_filter(False))
        self.assertIn("amix", sprecher.mix_filter(True))
        self.assertIn("loudnorm=I=-16", sprecher.mix_filter(True))

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg nicht installiert")
    def test_mixed_video_keeps_its_length_when_the_narration_is_shorter(self):
        video, voice, mixed = self.dir / "stumm.mp4", self.dir / "sprecher.wav", self.dir / "fertig.mp4"
        sprecher.run_ffmpeg(["-f", "lavfi", "-i", "testsrc=size=160x90:rate=10:duration=3", "-c:v", "libx264",
                             "-pix_fmt", "yuv420p", str(video)])
        sprecher.write_wav(voice, tone(1.0))
        code, output = run(sprecher, ["mischen", str(video), "--ton", str(voice), "--out", str(mixed)])
        self.assertEqual(code, 0, output)
        probe = sprecher.subprocess.run([sprecher.find_ffmpeg(), "-hide_banner", "-i", str(mixed)],
                                        capture_output=True).stderr.decode("utf-8", "replace")
        self.assertIn("Duration: 00:00:03", probe)
        self.assertIn("Audio: aac", probe)


GOOD_PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:100vw;height:100vh;overflow:hidden;background:#f4efe6;font-family:sans-serif}
#titel{position:absolute;left:20vw;top:40vh;font-size:8vh}
</style></head><body><div id="titel">Guter Titel</div><script>
window.seek = (t) => { document.getElementById('titel').style.opacity = Math.min(1, 0.3 + t); };
window.seek(0);
</script></body></html>"""

BAD_PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:100vw;height:100vh;overflow:hidden;background:#fff;font-family:sans-serif}
div{position:absolute;white-space:nowrap}
#lang{left:60vw;top:20vh;font-size:10vh}
#a{left:20vw;top:60vh;font-size:8vh} #b{left:21vw;top:61vh;font-size:8vh}
#klein{left:30vw;top:40vh;font-size:6px}
</style></head><body><div id="lang">Dieser Titel ist viel zu lang</div>
<div id="a">Überlagert</div><div id="b">Überlagert auch</div><div id="klein">Kleingedrucktes</div><script>
let aufrufe = 0;
window.seek = (t) => { aufrufe += 1; document.getElementById('a').style.left = (20 + aufrufe % 2) + 'vw'; };
window.seek(0);
</script></body></html>"""


class CodeCheckTests(unittest.TestCase):
    def check(self, source):
        report = pruefen.Report()
        pruefen.check_code(source, "szene.html", report)
        return report

    def test_clean_code_passes(self):
        self.assertEqual(self.check(GOOD_PAGE).lines, [])

    def test_render_traps_are_reported_with_a_fix(self):
        traps = {
            "const jetzt = Date.now();": "Echtzeituhr",
            "setTimeout(start, 500);": "Zeitgeber",
            "const x = Math.random();": "Zufall",
            "<style>.titel { transition: opacity 0.3s; }</style>": "CSS-Übergang",
            '<link rel="stylesheet" href="https://fonts.example/css">': "Internet",
        }
        for source, expected in traps.items():
            report = self.check(source)
            self.assertEqual(len(report.errors), 1, source)
            self.assertIn(expected, report.errors[0])
            self.assertIn("Fix:", report.errors[0])

    def test_comments_and_similar_names_are_not_reported(self):
        harmless = "// Date.now() wäre falsch\n/* Math.random() auch */\n.a { text-transition: x; }\nconst seed = 7;"
        self.assertEqual(self.check(harmless).lines, [])

    def test_legitimate_code_is_not_reported(self):
        harmless = ("<style>.a { transition: none; animation: none; }</style><script>"
                    "const szene = { transition: 'fade', animation: 2 };"
                    "const stichtag = new Date(2024, 0, 1); daten.fetch('x');"
                    "el.style.transition = 'none';</script>")
        self.assertEqual(self.check(harmless).lines, [])

    def test_transitions_set_by_script_or_attribute_are_reported(self):
        for source in ("<script>el.style.transition = 'opacity 1s';</script>",
                       '<div style="transition: all 1s">x</div>'):
            self.assertEqual(len(self.check(source).errors), 1, source)

    def test_missing_seek_function_is_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "ohne.html"
            page.write_text("<html><body>Kein seek</body></html>", encoding="utf-8")
            code, output = run(pruefen, ["code", str(page)])
        self.assertEqual(code, 1)
        self.assertIn("window.seek(t) fehlt", output)


class LayoutCheckTests(unittest.TestCase):
    def box(self, text, left, top, right, bottom, size=40):
        return {"text": text, "left": left, "top": top, "right": right, "bottom": bottom, "fontSize": size,
                "clipLeft": 0, "clipTop": 0, "clipRight": 960, "clipBottom": 540}

    def check(self, items):
        report = pruefen.Report()
        pruefen.check_layout(items, 960, 540, 1.0, report)
        return report

    def test_centered_text_passes(self):
        self.assertEqual(self.check([self.box("Titel", 300, 200, 660, 260)]).lines, [])

    def test_masked_reveal_and_crossfade_are_not_errors(self):
        masked = dict(self.box("Enthüllung", 300, 200, 660, 260), clipBottom=230)
        report = self.check([masked])
        self.assertEqual(report.errors, [])
        self.assertIn("Rahmen", report.lines[0])
        fading = [dict(self.box("Alt", 300, 200, 600, 260), opacity=0.5),
                  dict(self.box("Neu", 300, 200, 600, 260), opacity=0.5)]
        self.assertEqual(self.check(fading).lines, [])

    def test_cut_off_text_is_an_error_and_fully_outside_text_is_ignored(self):
        self.assertIn("ragt aus dem Bild", self.check([self.box("Lang", 700, 200, 1100, 260)]).errors[0])
        self.assertEqual(self.check([self.box("Fliegt herein", 1000, 200, 1300, 260)]).lines, [])

    def test_text_near_the_edge_and_tiny_text_are_notes(self):
        report = self.check([self.box("Rand", 10, 200, 200, 260), self.box("Klein", 300, 300, 400, 310, size=6)])
        self.assertEqual(report.errors, [])
        self.assertEqual(len(report.lines), 2)

    def test_overlapping_texts_are_an_error(self):
        report = self.check([self.box("Eins", 300, 200, 600, 260), self.box("Zwei", 310, 210, 610, 270)])
        self.assertIn("überlagern", report.errors[0])


class ImageCompareTests(unittest.TestCase):
    @staticmethod
    def png(color, size=(40, 30)):
        from PIL import Image
        buffer = io.BytesIO()
        Image.new("RGB", size, color).save(buffer, "PNG")
        return buffer.getvalue()

    def test_browser_noise_is_not_a_difference_but_a_visible_change_is(self):
        base = self.png((120, 120, 120))
        self.assertFalse(pruefen.images_differ(base, base))
        self.assertFalse(pruefen.images_differ(base, self.png((122, 119, 120))))
        self.assertTrue(pruefen.images_differ(base, self.png((200, 120, 120))))
        self.assertTrue(pruefen.images_differ(base, self.png((120, 120, 120), size=(41, 30))))

    def test_a_few_smoothed_edge_pixels_are_not_a_difference_but_a_small_element_is(self):
        from PIL import Image

        def picture(box):
            image = Image.new("RGB", (960, 540), (120, 120, 120))
            image.paste((200, 200, 200), box)
            buffer = io.BytesIO()
            image.save(buffer, "PNG")
            return buffer.getvalue()

        base = picture((0, 0, 0, 0))
        self.assertFalse(pruefen.images_differ(base, picture((100, 100, 135, 101))))  # 35 Kantenpunkte
        self.assertTrue(pruefen.images_differ(base, picture((100, 100, 112, 112))))  # Element mit 12 × 12 Punkten

    def test_a_small_leftover_is_still_found_in_full_resolution(self):
        from PIL import Image

        def picture(box):
            image = Image.new("RGB", (1920, 1080), (120, 120, 120))
            image.paste((200, 200, 200), box)
            buffer = io.BytesIO()
            image.save(buffer, "PNG")
            return buffer.getvalue()

        self.assertTrue(pruefen.images_differ(picture((0, 0, 0, 0)), picture((500, 500, 516, 516))))

    def test_gradient_text_is_noted_as_a_habit_not_an_error(self):
        report = pruefen.Report()
        pruefen.check_code("<style>h1{background-clip: text}</style><script>window.seek = (t) => {};</script>",
                           "a.html", report)
        self.assertEqual(report.errors, [])
        self.assertIn("Farbverlauf in der Schrift", report.lines[0])


class BrowserCheckTests(unittest.TestCase):
    def run_check(self, html):
        try:
            import playwright  # noqa: F401
        except ImportError:
            self.skipTest("Playwright nicht installiert")
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "animation.html"
            page.write_text(html, encoding="utf-8")
            return run(pruefen, ["bild", str(page), "--dauer", "2", "--schritte", "3"])

    def test_good_animation_passes(self):
        code, output = self.run_check(GOOD_PAGE)
        self.assertEqual(code, 0, output)
        self.assertIn("keine Auffälligkeiten", output)

    def test_bad_animation_is_reported(self):
        code, output = self.run_check(BAD_PAGE)
        self.assertEqual(code, 1, output)
        for expected in ("ragt aus dem Bild", "überlagern", "sehr klein", "nicht bei jedem Aufruf gleich"):
            self.assertIn(expected, output)


class VideoCheckTests(unittest.TestCase):
    LOG = ("[blackdetect @ 0x1] black_start:2.5 black_end:3.5 black_duration:1\n"
           "[freezedetect @ 0x2] lavfi.freezedetect.freeze_start: 10\n"
           "[freezedetect @ 0x2] lavfi.freezedetect.freeze_duration: 6\n"
           "[Parsed_ebur128_0 @ 0x3] Summary:\n\n  Integrated loudness:\n    I:         -27.3 LUFS\n")

    def test_black_frozen_and_quiet_parts_are_reported(self):
        report = pruefen.Report()
        loudness = pruefen.check_video_log(self.LOG, report)
        self.assertEqual(loudness, -27.3)
        self.assertEqual(len(report.lines), 3)
        self.assertEqual(report.errors, [])

    def test_silent_clean_video_has_no_findings(self):
        report = pruefen.Report()
        self.assertIsNone(pruefen.check_video_log("Stream #0:0: Video: h264, yuv420p", report))
        self.assertEqual(report.lines, [])

    def test_silence_is_reported_only_when_the_video_has_sound(self):
        silence = "[silencedetect @ 0x4] silence_start: 4.2\n[silencedetect @ 0x4] silence_end: 8 | silence_duration: 3.8\n"
        report = pruefen.Report()
        pruefen.check_video_log(self.LOG + silence, report)
        self.assertTrue(any("Stille ab 4.2 s (3.8 s lang)" in line for line in report.lines))
        report = pruefen.Report()
        pruefen.check_video_log(silence, report)
        self.assertEqual(report.lines, [])

    def test_hard_cuts_are_reported_unless_a_scene_starts_there(self):
        log = ("[Parsed_showinfo_1 @ 0x5] n:   0 pts:  51200 pts_time:4 duration: 512\n"
               "[Parsed_showinfo_1 @ 0x5] n:   1 pts:  83200 pts_time:6.5 duration: 512\n")
        self.assertEqual(pruefen.parse_cuts(log), [4.0, 6.5])
        report = pruefen.Report()
        pruefen.check_cuts([4.0, 6.5], [0.0, 4.1], report)
        self.assertEqual(len(report.lines), 1)
        self.assertIn("Harter Bildsprung bei 6.5 s", report.lines[0])
        report = pruefen.Report()
        pruefen.check_cuts([4.0], [0.0, 4.1], report)
        self.assertEqual(report.lines, [])

    def test_scene_starts_come_from_the_file_next_to_the_video_and_survive_garbage(self):
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "film_vorschau.mp4"
            self.assertEqual(pruefen.scene_starts(video), [])
            side = Path(folder) / "film_vorschau.szenen.json"
            side.write_text(json.dumps({"dauer": 8, "szenen": [{"name": "A", "start": 0}, {"name": "B", "start": 4}]}),
                            encoding="utf-8")
            self.assertEqual(pruefen.scene_starts(video), [0.0, 4.0])
            for garbage in ("kein json", "[1, 2]", '{"szenen": [{"name": "A"}]}', '{"szenen": [{"start": "x"}]}',
                            '{"szenen": [{"start": NaN}]}', '{"szenen": [{"start": 1' + "0" * 400 + '}]}',
                            "[" * 100000 + "]" * 100000, '{"szenen": [{"start": 1}], "x": "' + "y" * 300000 + '"}'):
                side.write_text(garbage, encoding="utf-8")
                self.assertEqual(pruefen.scene_starts(video), [])

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg nicht installiert")
    def test_real_cut_and_silence_are_found_in_a_video(self):
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "schnitt.mp4"
            sprecher.run_ffmpeg(["-f", "lavfi", "-i", "color=c=white:size=160x90:rate=10:duration=2", "-f", "lavfi", "-i",
                                 "testsrc=size=160x90:rate=10:duration=4", "-f", "lavfi", "-i",
                                 "sine=frequency=440:duration=2", "-filter_complex",
                                 "[0:v][1:v]concat=n=2:v=1:a=0[v];[2:a]apad=whole_dur=6[a]", "-map", "[v]", "-map", "[a]",
                                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(video)])
            code, output = run(pruefen, ["video", str(video)])
            self.assertEqual(code, 0, output)
            self.assertIn("Harter Bildsprung bei 2.0 s", output)
            self.assertIn("Stille ab", output)
            (Path(folder) / "schnitt.szenen.json").write_text(
                json.dumps({"dauer": 6, "szenen": [{"name": "A", "start": 0}, {"name": "B", "start": 2}]}), encoding="utf-8")
            code, output = run(pruefen, ["video", str(video)])
            self.assertNotIn("Harter Bildsprung", output)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg nicht installiert")
    def test_real_video_is_measured(self):
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "test.mp4"
            sprecher.run_ffmpeg(["-f", "lavfi", "-i", "testsrc=size=160x90:rate=10:duration=2", "-f", "lavfi", "-i",
                                 "sine=frequency=440:duration=2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                 "-c:a", "aac", "-shortest", str(video)])
            code, output = run(pruefen, ["video", str(video)])
        self.assertEqual(code, 0, output)
        self.assertIn("LUFS", output)


if __name__ == "__main__":
    unittest.main()
