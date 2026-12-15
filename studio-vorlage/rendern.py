"""Rendert eine Animation mit window.seek(t) zu einem MP4.

Ein Aufruf erledigt alles: Einzelbilder aufnehmen, als H.264 kodieren, auf Wunsch die
Sprecherstimme unterlegen, eine Kontaktübersicht schreiben und die Einzelbilder löschen.

Aufruf:
  <venv-python> tools/rendern.py projekte/<Gespräch>/<name>.html --out exports/<Gespräch>/<name>_vorschau.mp4
      [--dauer SEKUNDEN] [--ton projekte/<Gespräch>/ton] [--musik assets/<datei>]
      [--breite 960 --hoehe 540] [--fps 30]

Nur Musik ohne Stimme: --musik ohne --ton.

Ohne --dauer gilt die Länge der Zeitleiste der Seite (ZEITLEISTE.dauer) plus Ausklang.
"""

import argparse
import contextlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

DEFAULT_WIDTH, DEFAULT_HEIGHT = 960, 540
DEFAULT_FPS = 30
MAX_FPS = 120
MAX_SIDE = 7680
MAX_SECONDS = 3600
DEFAULT_TAIL_SECONDS = 1.0
H264_ENCODERS = ("libx264", "libopenh264")
TEMP_PREFIX = "cmg-rendern-"
CONTACT_FRAMES = 12
CONTACT_COLUMNS = 4
CONTACT_THUMB_WIDTH = 480
CONTACT_SCENE_SECONDS = 0.3  # so kurz nach Szenenbeginn zeigt die Übersicht ein Bild
PROGRESS_SECONDS = 5.0  # Abstand der Fortschrittszeilen
PROGRESS_FILE_SECONDS = 0.5  # Abstand der Meldungen an das Studio
PROGRESS_VARIABLE = "CMG_FORTSCHRITT"  # Datei, in der das Studio den Fortschritt mitliest
STALE_TEMP_SECONDS = 6 * 3600
SOUND_TOLERANCE_SECONDS = 0.05
FALLBACK_BITS_PER_PIXEL = 0.1  # Bitrate für Encoder ohne Qualitätsvorgabe (libopenh264)
MUSIC_FADE_SECONDS = 1.0
MUSIC_LUFS = -16
SEEK = "async t => { await window.seek(t); }"  # ohne Rückgabewert: große Objekte würden jedes Bild bremsen
PAGE_DURATION = "() => (window.ZEITLEISTE && Number.isFinite(window.ZEITLEISTE.dauer)) ? window.ZEITLEISTE.dauer : null"
PAGE_READY = ("() => document.fonts.ready.then(() => Promise.all(Array.from(document.images)"
              ".map((image) => image.decode().catch(() => null)))).then(() => true)")


class RenderError(Exception):
    """Fehler mit einer Meldung, die man ohne Vorwissen versteht."""


# ---------------------------------------------------------------- Planung


def check_format(width, height, fps):
    for name, value in (("Breite", width), ("Höhe", height)):
        if not 2 <= value <= MAX_SIDE or value % 2:
            raise RenderError("{} muss eine gerade Zahl zwischen 2 und {} sein (ist {}).".format(name, MAX_SIDE, value))
    if not 1 <= fps <= MAX_FPS:
        raise RenderError("--fps muss zwischen 1 und {} liegen (ist {}).".format(MAX_FPS, fps))


def check_output(output):
    if output.suffix.lower() != ".mp4" or output.is_dir():
        raise RenderError("--out muss eine Datei mit der Endung .mp4 sein (ist {}).".format(output))


def check_sound_fits(duration, voice_seconds):
    """Ein Video, das kürzer ist als die Stimme, würde das Ende des Sprechertexts abschneiden."""
    if voice_seconds is not None and duration + SOUND_TOLERANCE_SECONDS < voice_seconds:
        raise RenderError("Das Video ({:.1f} s) wäre kürzer als die Sprecherstimme ({:.1f} s). "
                          "Fix: --dauer weglassen oder erhöhen.".format(duration, voice_seconds))


def choose_duration(requested, timeline, tail):
    """Länge des Videos: Angabe im Aufruf, sonst Zeitleiste der Seite plus Ausklang."""
    if requested is None and timeline is None:
        raise RenderError("Die Länge des Videos fehlt. Gib sie mit --dauer <Sekunden> an "
                          "(nur mit eingebundener ton/zeitleiste.js ergibt sie sich von selbst).")
    duration = requested if requested is not None else timeline + max(0.0, tail)
    if not 0 < duration <= MAX_SECONDS:
        raise RenderError("Die Länge muss zwischen 0 und {} Sekunden liegen (ist {}).".format(MAX_SECONDS, duration))
    return duration


def frame_count(duration, fps):
    return max(1, math.ceil(round(duration * fps, 6)))


def frame_path(frame_dir, index):
    return Path(frame_dir) / "frame_{:06d}.png".format(index)


def contact_frames(total, wanted=CONTACT_FRAMES, scene_frames=()):
    """Bildnummern für die Übersicht: zuerst die Szenenbeginne, der Rest gleichmäßig verteilt."""
    count = min(total, wanted)
    starts = sorted({frame for frame in scene_frames if 0 <= frame < total})
    # Mehr Szenen als Plätze: gleichmäßig über das ganze Video auswählen, nicht nur die ersten.
    chosen = starts if len(starts) <= count else sorted({starts[int(len(starts) * (index + 0.5) / count)]
                                                         for index in range(count)})
    spread = [int(total * (index + 0.5) / count) for index in range(count)]
    # Von den gleichmäßigen Bildern bleiben die, die am weitesten von einem schon gewählten entfernt sind.
    while len(chosen) < count:
        rest = [frame for frame in spread if frame not in chosen]
        chosen.append(max(rest, key=lambda frame: min((abs(frame - other) for other in chosen), default=total)))
    return sorted(chosen)


def scene_frames(scenes, fps, total):
    """Bildnummer kurz nach jedem Szenenbeginn, mit der Nummer der Szene."""
    frames = {}
    for number, scene in enumerate(scenes, start=1):
        frame = min(total - 1, int(round((scene["start"] + CONTACT_SCENE_SECONDS) * fps)))
        frames.setdefault(frame, number)
    return frames


def contact_path(output, requested):
    return Path(requested) if requested else output.with_name(output.stem + "_kontakt.jpg")


def encode_command(ffmpeg, frame_dir, fps, encoder, output, bitrate=None):
    quality = ["-b:v", str(bitrate)] if bitrate and encoder != H264_ENCODERS[0] else []
    return [ffmpeg, "-nostdin", "-y", "-loglevel", "error", "-framerate", str(fps),
            "-i", str(Path(frame_dir) / "frame_%06d.png"), "-c:v", encoder, "-pix_fmt", "yuv420p"] + quality + [
            "-movflags", "+faststart", str(output)]


def music_command(ffmpeg, silent, music, seconds, output):
    """Nur Musik (ohne Stimme): einheitliche Lautstärke, am Ende ausgeblendet."""
    fade_start = max(0.0, seconds - MUSIC_FADE_SECONDS)
    sound = "[1:a]loudnorm=I={}:TP=-1.5:LRA=11,afade=t=out:st={:.3f}:d={}[ton]".format(
        MUSIC_LUFS, fade_start, MUSIC_FADE_SECONDS)
    return [ffmpeg, "-nostdin", "-y", "-loglevel", "error", "-i", str(silent), "-stream_loop", "-1", "-i", str(music),
            "-filter_complex", sound, "-map", "0:v:0", "-map", "[ton]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-ar", "48000", "-shortest", "-movflags", "+faststart", str(output)]


class Progress:
    """Meldet den Fortschritt: alle paar Sekunden eine Zeile, und laufend an das Studio (falls es mitliest)."""

    def __init__(self, total, target=None, clock=time.monotonic):
        self.total, self.clock = total, clock
        self.target = Path(target) if target else None
        self.printed = self.written = clock()

    def frame(self, done):
        now = self.clock()
        if done < self.total and now - self.printed >= PROGRESS_SECONDS:
            self.printed = now
            print("  {} von {} Bildern".format(done, self.total), flush=True)
        if now - self.written >= PROGRESS_FILE_SECONDS or done == self.total:
            self.written = now
            self.write("bilder", done)

    def write(self, step, done=None):
        if not self.target:
            return
        data = {"schritt": step, "fertig": self.total if done is None else done, "gesamt": self.total}
        try:
            temp = self.target.with_name(self.target.name + ".tmp")
            temp.write_text(json.dumps(data), encoding="utf-8")
            os.replace(temp, self.target)
        except OSError:
            pass  # Die Anzeige im Studio ist eine Zugabe; das Rendern hängt nicht davon ab.

    def close(self):
        if self.target:
            with contextlib.suppress(OSError):
                self.target.unlink()


def remove_stale_temp(now=None):
    """Räumt Arbeitsordner abgebrochener Läufe weg (ein hart beendeter Lauf kann nicht selbst aufräumen)."""
    now = time.time() if now is None else now
    for folder in Path(tempfile.gettempdir()).glob(TEMP_PREFIX + "*"):
        with contextlib.suppress(OSError):
            if folder.is_dir() and now - folder.stat().st_mtime > STALE_TEMP_SECONDS:
                shutil.rmtree(folder, ignore_errors=True)


# ---------------------------------------------------------------- Arbeitsschritte


def read_scenes(page, seconds):
    """Szenen für die Zeitleiste im Studio. Sie sind eine Zugabe: Ein Fehler hier lässt das Video unberührt."""
    try:
        import szenen
        return szenen.collect_texts(page, szenen.build_scenes(page.evaluate(szenen.PAGE_SCENES), seconds), SEEK)
    except Exception:  # noqa: BLE001 – egal, woran es scheitert: ohne Szenen gibt es nur keine Zeitleiste
        return []


def capture_frames(source, frame_dir, args, voice_seconds=None):
    """Nimmt alle Einzelbilder auf. Gibt (Anzahl, Länge in Sekunden, Szenen) zurück."""
    try:
        from playwright.sync_api import Error as BrowserError
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RenderError("Playwright fehlt. Bitte den Installer des Motion Studios erneut starten.")
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page(viewport={"width": args.breite, "height": args.hoehe})
                page.goto(source.as_uri())
                page.evaluate(PAGE_READY)
                if not page.evaluate("() => typeof window.seek === 'function'"):
                    raise RenderError("window.seek(t) fehlt. Fix: eine Funktion window.seek(timeInSeconds) bereitstellen.")
                duration = choose_duration(args.dauer, page.evaluate(PAGE_DURATION), args.ausklang)
                check_sound_fits(duration, voice_seconds)
                total = frame_count(duration, args.fps)
                print("Rendere {} Bilder ({:.1f} s, {} × {}, {} Bilder pro Sekunde) …".format(
                    total, total / args.fps, args.breite, args.hoehe, args.fps), flush=True)
                progress = Progress(total, os.environ.get(PROGRESS_VARIABLE))
                for index in range(total):
                    moment = index / args.fps
                    try:
                        page.evaluate(SEEK, moment)
                    except BrowserError as error:
                        raise RenderError("Fehler im Skript der Seite bei {:.1f} s: {}".format(
                            moment, str(error).splitlines()[0][:300]))
                    page.screenshot(path=str(frame_path(frame_dir, index)))
                    progress.frame(index + 1)
                progress.write("kodieren")
                return total, total / args.fps, read_scenes(page, total / args.fps)
            finally:
                browser.close()
    except BrowserError as error:
        raise RenderError("Der Browser meldet einen Fehler: {}".format(str(error).splitlines()[0][:300]))


def encode_video(ffmpeg, frame_dir, fps, output, bitrate=None):
    """Kodiert die Bilder als H.264. Gibt den genutzten Encoder zurück."""
    message = ""
    for encoder in H264_ENCODERS:
        result = subprocess.run(encode_command(ffmpeg, frame_dir, fps, encoder, output, bitrate),
                                stdin=subprocess.DEVNULL, capture_output=True)
        if result.returncode == 0 and output.exists() and output.stat().st_size > 0:
            return encoder
        message = result.stderr.decode("utf-8", "replace").strip()[-300:]
    raise RenderError("FFmpeg konnte kein H.264-Video erzeugen (fehlt der Encoder libx264, oder ist der "
                      "Datenträger voll?). Meldung: {}".format(message or "keine"))


def write_contact_sheet(frame_dir, indexes, fps, output, scene_numbers=None):
    """Übersicht ausgewählter Bilder in einem Raster, jedes mit seinem Zeitpunkt beschriftet."""
    from PIL import Image, ImageDraw
    with Image.open(frame_path(frame_dir, indexes[0])) as first:
        thumb = (CONTACT_THUMB_WIDTH, max(1, round(CONTACT_THUMB_WIDTH * first.height / first.width)))
    rows = math.ceil(len(indexes) / CONTACT_COLUMNS)
    sheet = Image.new("RGB", (CONTACT_COLUMNS * thumb[0], rows * thumb[1]), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    for position, index in enumerate(indexes):
        left, top = (position % CONTACT_COLUMNS) * thumb[0], (position // CONTACT_COLUMNS) * thumb[1]
        with Image.open(frame_path(frame_dir, index)) as frame:
            sheet.paste(frame.convert("RGB").resize(thumb), (left, top))
        label = "{:.1f} s".format(index / fps)
        if scene_numbers and index in scene_numbers:
            label += " - Szene {}".format(scene_numbers[index])
        box = draw.textbbox((left + 8, top + 6), label)
        draw.rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), fill=(0, 0, 0))
        draw.text((left + 8, top + 6), label, fill=(255, 255, 255))
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, quality=88)


def add_sound(ffmpeg, silent, args, seconds, mixed):
    """Unterlegt Sprecherstimme (und Musik) mit dem Mischer aus sprecher.py – oder nur Musik."""
    if not args.ton:
        result = subprocess.run(music_command(ffmpeg, silent, args.musik, seconds, mixed),
                                stdin=subprocess.DEVNULL, capture_output=True)
        if result.returncode != 0:
            raise RenderError("Die Musik ließ sich nicht unterlegen: {}".format(
                result.stderr.decode("utf-8", "replace").strip()[-300:]))
        return
    import sprecher
    mix = argparse.Namespace(video=str(silent), ton=args.ton, musik=args.musik, out=str(mixed))
    try:
        # Die Erfolgsmeldung des Mischers entfällt: rendern.py meldet das Ergebnis selbst.
        with contextlib.redirect_stdout(io.StringIO()):
            sprecher.command_mix(mix)
    except sprecher.SpeakerError as error:
        raise RenderError(str(error))


def sound_files(args):
    """Prüft vor dem Rendern, ob alle Tondateien da sind. Gibt (Länge der Stimme, Untertiteldatei) zurück."""
    if args.musik and not Path(args.musik).is_file():
        raise RenderError("Die Musikdatei fehlt: {}".format(args.musik))
    if not args.ton:
        return None, None
    voice = Path(args.ton)
    voice = voice / "sprecher.wav" if voice.is_dir() or not voice.suffix else voice
    if not voice.is_file():
        raise RenderError("Die Sprecherstimme fehlt: {} (sprecher.wav entsteht mit tools/sprecher.py sprechen).".format(voice))
    try:
        with wave.open(str(voice), "rb") as sound:
            seconds = sound.getnframes() / sound.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        seconds = None  # anderes Tonformat: Die Länge prüft dann niemand, gemischt wird trotzdem.
    subtitles = voice.with_name("untertitel.srt")
    return seconds, (subtitles if subtitles.is_file() else None)


def deliver(finished, output):
    """Legt das Video am Ziel ab. Ist die alte Datei gesperrt (im Player geöffnet), entsteht eine zweite daneben."""
    try:
        shutil.move(str(finished), str(output))
        return output
    except OSError:
        spare = output.with_name("{}_{}{}".format(output.stem, time.strftime("%H%M%S"), output.suffix))
        shutil.move(str(finished), str(spare))
        print("HINWEIS: {} ließ sich nicht überschreiben (noch geöffnet?). Das Video liegt daneben.".format(output.name))
        return spare


def write_scenes(output, seconds, scenes):
    try:
        import szenen
        target = szenen.write(output, seconds, scenes)
    except (ImportError, OSError):
        return
    if target:
        print("Szenen für die Zeitleiste: {} ({})".format(target, len(scenes)))
    else:
        print("HINWEIS Keine Szenen gefunden: Das Studio zeigt für dieses Video keine Zeitleiste "
              "(window.SZENEN in der Animation angeben).")


# ---------------------------------------------------------------- Ablauf


def render(args):
    source, output = Path(args.datei).resolve(), Path(args.out)
    if not source.is_file():
        raise RenderError("{} wurde nicht gefunden.".format(args.datei))
    check_output(output)
    check_format(args.breite, args.hoehe, args.fps)
    # Erst die Angaben des Aufrufs prüfen, dann die Umgebung: So nennt die Meldung, was sich sofort beheben lässt.
    voice_seconds, subtitles = sound_files(args)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RenderError("ffmpeg wurde nicht gefunden.")
    output.parent.mkdir(parents=True, exist_ok=True)
    remove_stale_temp()
    work = Path(tempfile.mkdtemp(prefix=TEMP_PREFIX))
    progress = Progress(0, os.environ.get(PROGRESS_VARIABLE))
    try:
        frames = work / "bilder"
        frames.mkdir()
        total, seconds, scenes = capture_frames(source, frames, args, voice_seconds)
        finished = work / "stumm.mp4"
        encode_video(ffmpeg, frames, args.fps, finished,
                     bitrate=int(args.breite * args.hoehe * args.fps * FALLBACK_BITS_PER_PIXEL))
        has_sound = bool(args.ton or args.musik)
        if has_sound:
            finished = work / "mit-ton.mp4"
            add_sound(ffmpeg, work / "stumm.mp4", args, seconds, finished)
        output = deliver(finished, output)
        sheet = contact_path(output, args.kontakt)
        marked = scene_frames(scenes, args.fps, total)
        write_contact_sheet(frames, contact_frames(total, scene_frames=marked), args.fps, sheet, marked)
        print("Video gespeichert: {} ({:.1f} s, {})".format(output, seconds, "mit Ton" if has_sound else "ohne Ton"))
        print("Kontaktübersicht: {}".format(sheet))
        write_scenes(output, seconds, scenes)
        if subtitles:
            target = output.with_suffix(".srt")
            shutil.copyfile(subtitles, target)
            print("Untertitel: {}".format(target))
    finally:
        progress.close()
        shutil.rmtree(work, ignore_errors=True)


def build_parser():
    parser = argparse.ArgumentParser(description="Rendert eine Animation mit window.seek(t) zu einem MP4.")
    parser.add_argument("datei", help="HTML-Datei der Animation")
    parser.add_argument("--out", required=True, help="Zieldatei, z. B. exports/<Gespräch>/<name>_vorschau.mp4")
    parser.add_argument("--dauer", type=float, help="Länge in Sekunden (ohne Angabe: Zeitleiste der Seite plus Ausklang)")
    parser.add_argument("--ausklang", type=float, default=DEFAULT_TAIL_SECONDS,
                        help="Sekunden nach dem letzten Wort, wenn die Länge aus der Zeitleiste kommt")
    parser.add_argument("--breite", type=int, default=DEFAULT_WIDTH)
    parser.add_argument("--hoehe", type=int, default=DEFAULT_HEIGHT)
    parser.add_argument("--fps", type=int, default=DEFAULT_FPS, help="Bilder pro Sekunde")
    parser.add_argument("--ton", help="Ordner mit sprecher.wav (oder die Datei selbst): Stimme unterlegen")
    parser.add_argument("--musik", help="Musikdatei: leise unter der Stimme, ohne --ton als einziger Ton")
    parser.add_argument("--kontakt", help="Zieldatei der Kontaktübersicht (Standard: <video>_kontakt.jpg)")
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        render(args)
    except RenderError as error:
        print("FEHLER: {}".format(error))
        return 1
    except OSError as error:
        print("FEHLER: Eine Datei ließ sich nicht lesen oder schreiben: {}".format(error))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
