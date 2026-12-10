"""Sprecherstimme für Erklärvideos: Text → Ton, Zeitleiste und Untertitel.

Der Sprechertext ist eine einfache Textdatei:

    # Szene 1: Aufhänger
    Ein Abschnitt hat ein bis vier kurze Sätze.

    Eine Leerzeile beginnt den nächsten Abschnitt. {CMG|C M G} zeigt im Untertitel
    "CMG" und spricht "C M G".
    PAUSE: 600

Aufrufe (immer mit dem Python aus CLAUDE.md):

    tools/sprecher.py pruefen  projekte/<Gespräch>/sprechertext.txt
    tools/sprecher.py sprechen projekte/<Gespräch>/sprechertext.txt --out projekte/<Gespräch>/ton
    tools/sprecher.py mischen  video.mp4 --ton projekte/<Gespräch>/ton --out exports/<Gespräch>/name_vorschau.mp4
    tools/sprecher.py stimmen

"sprechen" schreibt in den Ordner --out:
    sprecher.wav      der ganze Sprecherton
    zeitleiste.json   Start und Ende jedes Abschnitts und Worts in Sekunden
    zeitleiste.js     dieselben Daten für die Animation: window.ZEITLEISTE und window.sprechzeit(abschnitt, wort)
    untertitel.srt    Untertitel

Dienste: "edge" (Microsoft, kostenlos, genaue Wortzeiten) und "google" (Gemini-TTS, braucht
GEMINI_API_KEY; Wortzeiten werden innerhalb eines Abschnitts geschätzt). Jeder Abschnitt wird
einzeln erzeugt und zwischengespeichert: Ein geänderter Satz kostet nur einen neuen Abschnitt.
"""

import argparse
import array
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

SAMPLE_RATE = 24000
SAMPLE_BYTES = 2
GAP_MS = 350  # Atempause zwischen zwei Abschnitten
SCENE_GAP_MS = 700
MAX_SENTENCE_WORDS = 20
MAX_SECTION_SENTENCES = 4
WORDS_PER_SECOND = 2.3
SILENCE_LEVEL = 500  # von 32768; darunter gilt ein Sample als Stille
CAPTION_LINE_CHARS = 42
CAPTION_LINES = 2
CAPTION_MIN_CHARS = 20
CAPTION_MIN_SECONDS = 0.8
TARGET_LUFS = -16
TRUE_PEAK_DB = -1.5
MUSIC_VOLUME_DB = -20
GOOGLE_MODEL = "gemini-3.8-flash-tts"
GOOGLE_API_VERSION = "v1beta"
GOOGLE_MAX_BYTES = 3500
GOOGLE_ATTEMPTS = 5
GOOGLE_KEY_VARIABLE = "GEMINI_API_KEY"
SERVICE_VARIABLE = "CMG_TTS_DIENST"
LANGUAGE_VARIABLE = "CMG_TTS_SPRACHE"
VOICE_VARIABLE = "CMG_TTS_STIMME"
DEFAULT_LANGUAGE = "de-DE"
LANGUAGE_PATTERN = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*")
SERVICES = ("edge", "google")
DEFAULT_VOICES = {
    "edge": {"de": "de-DE-KatjaNeural", "en": "en-US-AriaNeural"},
    "google": {"de": "Charon", "en": "Charon"},
}
GOOGLE_VOICES = ("Achird", "Algenib", "Algieba", "Alnilam", "Aoede", "Autonoe", "Callirrhoe", "Charon", "Despina",
                 "Enceladus", "Erinome", "Fenrir", "Gacrux", "Iapetus", "Kore", "Leda", "Orus", "Puck",
                 "Pulcherrima", "Rasalgethi", "Sadachbia", "Sadaltager", "Schedar", "Umbriel", "Vindemiatrix",
                 "Zephyr", "Zubenelgenubi")
SAMPLE_TEXTS = {"de": "So klingt diese Stimme in deinem Erklärvideo.",
                "en": "This is how this voice sounds in your explainer video."}
MARKUP = re.compile(r"\{([^{}|]+)\|([^{}|]+)\}")
PAUSE_LINE = re.compile(r"^PAUSE:\s*(\d{1,5})\s*$", re.IGNORECASE)
SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")


class SpeakerError(Exception):
    """Fehler mit einer Meldung, die auch Laien verstehen."""


# ---------------------------------------------------------------- Sprechertext


def split_markup(text):
    """Trennt "{Anzeige|Aussprache}" in den Untertiteltext und den gesprochenen Text."""
    shown = MARKUP.sub(lambda match: match.group(1).strip(), text)
    spoken = MARKUP.sub(lambda match: match.group(2).strip(), text)
    return shown, spoken


def parse_script(text):
    """Zerlegt den Sprechertext in Abschnitte: [{"id", "szene", "text", "gesprochen", "pause_ms"}]."""
    sections, lines, scene, pause = [], [], "", 0

    def close():
        nonlocal lines, pause
        joined = " ".join(lines).strip()
        lines = []
        if not joined:
            return
        shown, spoken = split_markup(joined)
        sections.append({"id": "a{}".format(len(sections) + 1), "szene": scene, "text": shown,
                         "gesprochen": spoken, "pause_ms": pause, "neue_szene": False})
        pause = 0

    new_scene = False
    for raw in text.splitlines():
        line = raw.strip()
        pause_match = PAUSE_LINE.match(line)
        if line.startswith("#") or pause_match or not line:
            count = len(sections)
            close()
            if len(sections) > count and new_scene:
                sections[-1]["neue_szene"], new_scene = True, False
            if line.startswith("#"):
                scene, new_scene = line.lstrip("#").strip(), bool(sections)
            elif pause_match and sections:
                sections[-1]["pause_ms"] += int(pause_match.group(1))
            continue
        lines.append(line)
    count = len(sections)
    close()
    if len(sections) > count and new_scene:
        sections[-1]["neue_szene"] = True
    if not sections:
        raise SpeakerError("Der Sprechertext enthält keinen Text.")
    return sections


def review_script(sections):
    """Hinweise zur Verständlichkeit des Sprechertexts (leer = alles in Ordnung)."""
    notes = []
    for section in sections:
        sentences = [s for s in SENTENCE_END.split(section["gesprochen"]) if s.strip()]
        if len(sentences) > MAX_SECTION_SENTENCES:
            notes.append("{}: {} Sätze. Besser in zwei Abschnitte teilen (höchstens {}).".format(
                section["id"], len(sentences), MAX_SECTION_SENTENCES))
        for sentence in sentences:
            words = len(sentence.split())
            if words > MAX_SENTENCE_WORDS:
                notes.append("{}: Satz mit {} Wörtern, höchstens {}: „{}…“".format(
                    section["id"], words, MAX_SENTENCE_WORDS, sentence[:60]))
    return notes


def estimated_seconds(sections):
    words = sum(len(section["gesprochen"].split()) for section in sections)
    pauses = sum(section["pause_ms"] + GAP_MS for section in sections) / 1000
    return words / WORDS_PER_SECOND + pauses


# ---------------------------------------------------------------- Ton


def silence(milliseconds):
    return b"\x00" * SAMPLE_BYTES * int(SAMPLE_RATE * milliseconds / 1000)


def pcm_seconds(pcm):
    return len(pcm) / (SAMPLE_RATE * SAMPLE_BYTES)


def write_wav(path, pcm):
    with wave.open(str(path), "wb") as target:
        target.setnchannels(1)
        target.setsampwidth(SAMPLE_BYTES)
        target.setframerate(SAMPLE_RATE)
        target.writeframes(pcm)


def read_wav(path):
    with wave.open(str(path), "rb") as source:
        return source.readframes(source.getnframes())


def speech_bounds(pcm):
    """Beginn und Ende des hörbaren Teils in Sekunden (Stille am Rand zählt nicht)."""
    samples = array.array("h")
    samples.frombytes(pcm[:len(pcm) - len(pcm) % SAMPLE_BYTES])
    if sys.byteorder == "big":
        samples.byteswap()
    loud = [index for index in range(0, len(samples), 24) if abs(samples[index]) > SILENCE_LEVEL]
    if not loud:
        return 0.0, pcm_seconds(pcm)
    return loud[0] / SAMPLE_RATE, min(pcm_seconds(pcm), (loud[-1] + 24) / SAMPLE_RATE)


def find_ffmpeg():
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SpeakerError("ffmpeg wurde nicht gefunden.")
    return ffmpeg


def run_ffmpeg(arguments, data=None):
    result = subprocess.run([find_ffmpeg(), "-nostdin", "-y", "-loglevel", "error"] + arguments,
                            input=data, capture_output=True)
    if result.returncode != 0:
        raise SpeakerError("ffmpeg meldet einen Fehler: " + result.stderr.decode("utf-8", "replace")[-400:])
    return result.stdout


def to_pcm(audio_bytes):
    """Beliebiges Tonformat (z. B. MP3) → rohe 16-Bit-Monodaten mit 24 kHz."""
    return run_ffmpeg(["-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "pipe:1"], audio_bytes)


# ---------------------------------------------------------------- Dienste


def synthesize_edge(text, voice, language, rate):
    """Microsoft Edge TTS: liefert MP3 und genaue Wortzeiten."""
    try:
        import asyncio
        import edge_tts
    except ImportError:
        raise SpeakerError("Das Paket edge-tts fehlt. Bitte den Installer des Motion Studios erneut starten.")

    async def collect():
        audio, words = bytearray(), []
        communicate = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 10_000_000
                words.append({"wort": chunk["text"], "start": start, "ende": start + chunk["duration"] / 10_000_000})
        return bytes(audio), words

    try:
        audio, words = asyncio.run(collect())
    except Exception as error:
        raise SpeakerError("Die Sprachausgabe von Microsoft ist nicht erreichbar ({}). Besteht eine "
                           "Internetverbindung?".format(str(error)[:200]))
    if not audio:
        raise SpeakerError("Microsoft hat keinen Ton geliefert. Gibt es die Stimme „{}“?".format(voice))
    return to_pcm(audio), words


def split_long(text, limit=GOOGLE_MAX_BYTES):
    if len(text.encode("utf-8")) <= limit:
        return [text]
    parts, current = [], ""
    for sentence in SENTENCE_END.split(text):
        if current and len((current + " " + sentence).encode("utf-8")) > limit:
            parts.append(current)
            current = sentence
        else:
            current = (current + " " + sentence).strip()
    return parts + ([current] if current else [])


def _cap_google_retry_after():
    """Das SDK schläft bei einem Tageslimit sonst still bis zu elf Stunden."""
    try:
        from google.genai._gaos.utils import retries
    except (ImportError, AttributeError):
        return
    if getattr(retries, "_cmg_capped", False):
        return

    def capped(original):
        def parse(response):
            milliseconds = original(response)
            return milliseconds if milliseconds is not None and milliseconds <= 60_000 else None
        return parse

    try:
        retries._parse_retry_after_header = capped(retries._parse_retry_after_header)
        retries._parse_retry_after_ms_header = capped(retries._parse_retry_after_ms_header)
        retries._cmg_capped = True
    except AttributeError:
        pass


def synthesize_google(text, voice, language, style, sleep=time.sleep):
    """Gemini-TTS (Interactions-API): liefert nur Ton, keine Wortzeiten."""
    if not os.environ.get(GOOGLE_KEY_VARIABLE):
        raise SpeakerError("Für die Google-Stimme fehlt der API-Schlüssel. Bitte im Motion Studio unter "
                           "„Einstellungen“ → „Sprecherstimme“ eintragen oder den Dienst „edge“ verwenden.")
    try:
        from google import genai
    except ImportError:
        raise SpeakerError("Das Paket google-genai fehlt. Bitte den Installer des Motion Studios erneut starten.")
    _cap_google_retry_after()
    # Das TTS-Modell gibt es nur in der Beta-Fassung der Schnittstelle.
    # Der Schlüssel wird ausdrücklich übergeben, damit kein anderer aus der Umgebung Vorrang bekommt.
    client = genai.Client(api_key=os.environ[GOOGLE_KEY_VARIABLE], http_options={"api_version": GOOGLE_API_VERSION})
    pcm = b""
    for part in split_long(text):
        content = {"type": "text", "text": part}
        if style:
            content["annotations"] = [{"type": "speech_metadata", "style": style}]
        request = dict(
            model=GOOGLE_MODEL,
            input=[{"type": "user_input", "content": [content]}],
            response_format={"type": "audio", "mime_type": "audio/l16", "sample_rate": SAMPLE_RATE},
            generation_config={"speech_config": [{"voice": voice, "language": language}]},
        )
        pcm += _google_request(client, request, sleep)
    return pcm, []


def _google_request(client, request, sleep):
    for attempt in range(GOOGLE_ATTEMPTS):
        try:
            interaction = client.interactions.create(**request)
            break
        except Exception as error:
            message = str(error)
            if any(mark in message for mark in ("SAFETY", "blocked", "PROHIBITED")):
                raise SpeakerError("Google hat diesen Abschnitt abgelehnt (Inhaltsfilter). Bitte umformulieren.")
            if "per day" in message:
                raise SpeakerError("Das Tageslimit der Google-Stimme ist erreicht. Bereits erzeugte Abschnitte "
                                   "bleiben gespeichert. Später erneut starten oder den Dienst „edge“ verwenden.")
            if any(mark in message for mark in ("API key", "API_KEY", "PERMISSION_DENIED", "UNAUTHENTICATED")):
                raise SpeakerError("Google lehnt den API-Schlüssel ab. Bitte im Motion Studio unter "
                                   "„Einstellungen“ → „Sprecherstimme“ prüfen.")
            if "payment_required" in message or "credits are depleted" in message:
                raise SpeakerError("Das Guthaben des Google-Kontos ist aufgebraucht. Bitte in Google AI Studio "
                                   "aufladen oder den Dienst „edge“ verwenden.")
            is_final = attempt == GOOGLE_ATTEMPTS - 1 or "404" in message or "NOT_FOUND" in message
            if is_final:
                raise SpeakerError("Die Google-Stimme ist nicht erreichbar: " + message[:200])
            is_rate_limit = "429" in message or "RESOURCE_EXHAUSTED" in message
            sleep(3 * (2 ** attempt) if is_rate_limit else 2)
    data = base64.b64decode(interaction.output_audio.data)
    if data[:4] == b"RIFF":
        with wave.open(io.BytesIO(data), "rb") as source:
            data = source.readframes(source.getnframes())
    return data


def synthesize(service, text, voice, language, rate, style):
    if service == "google":
        return synthesize_google(text, voice, language, style)
    return synthesize_edge(text, voice, language, rate)


def cache_key(service, voice, language, rate, style, text):
    model = GOOGLE_MODEL if service == "google" else "edge"
    parts = "|".join((service, model, voice, language, rate, style, text))
    return hashlib.sha1(parts.encode("utf-8")).hexdigest()


def cached_synthesis(cache_dir, service, voice, language, rate, style, text, synthesizer=None):
    """Ton und Wortzeiten eines Abschnitts; unveränderte Abschnitte kommen aus dem Zwischenspeicher."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = cache_key(service, voice, language, rate, style, text)
    audio_file, words_file = cache_dir / (key + ".wav"), cache_dir / (key + ".json")
    if audio_file.exists() and words_file.exists():
        try:
            return read_wav(audio_file), json.loads(words_file.read_text(encoding="utf-8")), True
        except (OSError, ValueError, wave.Error):
            pass  # beschädigter Eintrag: neu erzeugen
    pcm, words = (synthesizer or synthesize)(service, text, voice, language, rate, style)
    write_wav(audio_file, pcm)
    words_file.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    return pcm, words, False


# ---------------------------------------------------------------- Zeiten


def time_anchors(spoken, pcm, boundaries):
    """Stützpunkte (Zeichenposition im gesprochenen Text → Sekunde im Abschnitt)."""
    start, end = speech_bounds(pcm)
    anchors, position = [], 0
    for boundary in boundaries:
        found = spoken.find(boundary["wort"], position)
        if found < 0:
            continue
        anchors.append((found, boundary["start"]))
        position = found + len(boundary["wort"])
        anchors.append((position, boundary["ende"]))
    if not anchors or anchors[0][0] > 0:
        anchors.insert(0, (0, min(start, anchors[0][1]) if anchors else start))
    if anchors[-1][0] < len(spoken):
        anchors.append((len(spoken), max(end, anchors[-1][1])))
    return anchors


def time_at(anchors, position):
    """Sekunde zu einer Zeichenposition; zwischen zwei Stützpunkten wird gleichmäßig verteilt."""
    for (left_position, left_time), (right_position, right_time) in zip(anchors, anchors[1:]):
        if left_position <= position <= right_position:
            if right_position == left_position:
                return left_time
            share = (position - left_position) / (right_position - left_position)
            return left_time + share * (right_time - left_time)
    return anchors[-1][1]


def word_times(shown, spoken, anchors, offset):
    """Zeiten für jedes Wort des Untertiteltexts. Abweichende Aussprache ({a|b}) zählt als ein Wort."""
    shown_words, spoken_words = shown.split(), spoken.split()
    if len(shown_words) != len(spoken_words):
        # Die Aussprache hat mehr oder weniger Wörter als die Anzeige: Zeiten gleichmäßig nach Länge verteilen.
        total = sum(len(word) + 1 for word in shown_words) or 1
        positions, done = [], 0
        for word in shown_words:
            begin = len(spoken) * done / total
            done += len(word) + 1
            positions.append((begin, len(spoken) * done / total))
    else:
        positions, cursor = [], 0
        for word in spoken_words:
            begin = spoken.find(word, cursor)
            cursor = begin + len(word)
            positions.append((begin, cursor))
    return [{"wort": word, "start": round(offset + time_at(anchors, begin), 3),
             "ende": round(offset + time_at(anchors, end), 3)}
            for word, (begin, end) in zip(shown_words, positions)]


def build_timeline(sections, clips, service, voice):
    """Setzt die Abschnitte hintereinander. clips: [(pcm, wortgrenzen)] je Abschnitt."""
    audio, entries, cursor = bytearray(), [], 0.0
    for index, (section, (pcm, boundaries)) in enumerate(zip(sections, clips)):
        if index:
            gap = SCENE_GAP_MS if section["neue_szene"] else GAP_MS
            audio.extend(silence(gap))
            cursor += gap / 1000
        anchors = time_anchors(section["gesprochen"], pcm, boundaries)
        entries.append({
            "id": section["id"], "szene": section["szene"], "text": section["text"],
            "start": round(cursor, 3), "ende": round(cursor + pcm_seconds(pcm), 3),
            "woerter": word_times(section["text"], section["gesprochen"], anchors, cursor),
        })
        audio.extend(pcm)
        cursor += pcm_seconds(pcm)
        if section["pause_ms"]:
            audio.extend(silence(section["pause_ms"]))
            cursor += section["pause_ms"] / 1000
    timeline = {
        "dauer": round(cursor, 3), "dienst": service, "stimme": voice,
        "wortzeiten": "genau" if service == "edge" else "geschaetzt",
        "abschnitte": entries,
    }
    return bytes(audio), timeline


# ---------------------------------------------------------------- Untertitel


def wrap_caption(words):
    """Verteilt die Wörter eines Blocks auf höchstens zwei möglichst gleich lange Zeilen."""
    text = " ".join(words)
    if len(text) <= CAPTION_LINE_CHARS or len(words) < 2:
        return text
    best = min(range(1, len(words)), key=lambda cut: abs(len(" ".join(words[:cut])) - len(" ".join(words[cut:]))))
    return " ".join(words[:best]) + "\n" + " ".join(words[best:])


def caption_cues(timeline):
    """Untertitel-Blöcke: höchstens zwei Zeilen mit je 42 Zeichen, Trennung bevorzugt am Satzende."""
    limit = CAPTION_LINE_CHARS * CAPTION_LINES - CAPTION_LINE_CHARS // 4  # Luft für den Zeilenumbruch
    cues = []
    for section in timeline["abschnitte"]:
        block = []
        for word in section["woerter"]:
            length = len(" ".join(entry["wort"] for entry in block))
            ends_sentence = bool(block) and block[-1]["wort"][-1:] in ".!?…"
            if block and (length + 1 + len(word["wort"]) > limit or (ends_sentence and length >= CAPTION_MIN_CHARS)):
                cues.append(block)
                block = []
            block.append(word)
        if block:
            cues.append(block)
    result = [{"start": block[0]["start"], "ende": block[-1]["ende"],
               "text": wrap_caption([entry["wort"] for entry in block])} for block in cues]
    for cue, following in zip(result, result[1:]):
        cue["ende"] = min(max(cue["ende"], cue["start"] + CAPTION_MIN_SECONDS), following["start"])
    return result


def srt_time(seconds):
    milliseconds = max(0, int(round(seconds * 1000)))
    hours, rest = divmod(milliseconds, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    return "{:02d}:{:02d}:{:02d},{:03d}".format(hours, minutes, rest // 1000, rest % 1000)


def srt_text(timeline):
    blocks = ["{}\n{} --> {}\n{}\n".format(number, srt_time(cue["start"]), srt_time(cue["ende"]), cue["text"])
              for number, cue in enumerate(caption_cues(timeline), start=1)]
    return "\n".join(blocks)


TIMELINE_SCRIPT = """// Vom Motion Studio erzeugt (tools/sprecher.py). Nicht von Hand ändern.
window.ZEITLEISTE = {data};
// Sekunde, in der ein Abschnitt beginnt – oder ein Wort darin: sprechzeit('a3', 'Wort').
window.sprechzeit = (abschnitt, wort) => {{
  const eintrag = window.ZEITLEISTE.abschnitte.find((a) => a.id === abschnitt);
  if (!eintrag) throw new Error('Abschnitt fehlt in der Zeitleiste: ' + abschnitt);
  if (wort === undefined) return eintrag.start;
  const treffer = eintrag.woerter.find((w) => w.wort.replace(/[.,;:!?„“"()]/g, '') === wort);
  if (!treffer) throw new Error('Wort „' + wort + '“ wird in ' + abschnitt + ' nicht gesprochen.');
  return treffer.start;
}};
"""


def write_outputs(out_dir, audio, timeline):
    out_dir.mkdir(parents=True, exist_ok=True)
    write_wav(out_dir / "sprecher.wav", audio)
    data = json.dumps(timeline, ensure_ascii=False, indent=1)
    (out_dir / "zeitleiste.json").write_text(data, encoding="utf-8")
    (out_dir / "zeitleiste.js").write_text(TIMELINE_SCRIPT.format(data=data), encoding="utf-8")
    (out_dir / "untertitel.srt").write_text(srt_text(timeline), encoding="utf-8")


# ---------------------------------------------------------------- Befehle


def choose_service(requested):
    service = requested or os.environ.get(SERVICE_VARIABLE) or "edge"
    if service not in SERVICES:
        raise SpeakerError("Unbekannter Dienst „{}“. Möglich: {}.".format(service, ", ".join(SERVICES)))
    return service


def choose_language(requested):
    """Sprache der Stimme: Angabe beim Aufruf, sonst Einstellung im Studio, sonst Deutsch."""
    language = requested or os.environ.get(LANGUAGE_VARIABLE) or DEFAULT_LANGUAGE
    if not LANGUAGE_PATTERN.fullmatch(language):
        raise SpeakerError("Unbekannte Sprache „{}“. Beispiele: de-DE, en-US.".format(language))
    return language


def default_voice(service, language):
    voices = DEFAULT_VOICES[service]
    return voices.get(language.split("-")[0].lower(), voices["en"])


def voice_fits(voice, service, language):
    """Google-Stimmen sprechen jede Sprache; Microsoft-Stimmen tragen ihre Sprache im Namen (de-DE-…)."""
    if service == "google":
        return voice in GOOGLE_VOICES
    return voice.lower().startswith(language.split("-")[0].lower() + "-")


def choose_voice(requested, service, language):
    """Stimme: Angabe beim Aufruf, sonst die Wahl im Studio (wenn sie zu Dienst und Sprache passt), sonst Standard."""
    if requested:
        return requested
    setting = os.environ.get(VOICE_VARIABLE, "")
    return setting if setting and voice_fits(setting, service, language) else default_voice(service, language)


def read_script(path):
    try:
        return parse_script(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise SpeakerError("Der Sprechertext lässt sich nicht lesen: {}".format(error))


def command_check(args):
    sections = read_script(args.text)
    print("{} Abschnitte, etwa {:.0f} Sekunden Sprechzeit.".format(len(sections), estimated_seconds(sections)))
    setting = os.environ.get(LANGUAGE_VARIABLE)
    if setting:
        print("Sprache der Stimme laut Einstellung im Studio: {}. Der Sprechertext muss in dieser Sprache sein."
              .format(choose_language(None)))
    notes = review_script(sections)
    for note in notes:
        print("HINWEIS " + note)
    if not notes:
        print("Der Sprechertext ist gut sprechbar.")
    return 0


def command_speak(args):
    sections = read_script(args.text)
    service = choose_service(args.dienst)
    language = choose_language(args.sprache)
    voice = choose_voice(args.stimme, service, language)
    out_dir = Path(args.out)
    clips, reused = [], 0
    for section in sections:
        pcm, words, from_cache = cached_synthesis(out_dir / "zwischenspeicher", service, voice, language,
                                                  args.tempo, args.stil, section["gesprochen"])
        clips.append((pcm, words))
        reused += from_cache
        print("{} {}: {:.1f} s".format("=" if from_cache else "+", section["id"], pcm_seconds(pcm)), flush=True)
    audio, timeline = build_timeline(sections, clips, service, voice)
    write_outputs(out_dir, audio, timeline)
    print("Sprecherton fertig: {:.1f} Sekunden, Stimme {} ({}), {} von {} Abschnitten neu erzeugt.".format(
        timeline["dauer"], voice, service, len(sections) - reused, len(sections)))
    if timeline["wortzeiten"] != "genau":
        print("HINWEIS Die Wortzeiten sind geschätzt. Richte Bewegungen am Beginn eines Abschnitts aus.")
    print("Dateien in {}: sprecher.wav, zeitleiste.json, zeitleiste.js, untertitel.srt".format(out_dir))
    return 0


def mix_filter(has_music):
    """FFmpeg-Filter: Sprecher (und leise Musik) auf einheitliche Lautstärke bringen."""
    # apad verlängert den Ton mit Stille: So bestimmt das Video die Länge, und der Ausklang bleibt erhalten.
    loudness = "loudnorm=I={}:TP={}:LRA=11".format(TARGET_LUFS, TRUE_PEAK_DB)
    if not has_music:
        return "[1:a]{},apad[ton]".format(loudness)
    return ("[1:a]apad[stimme];[2:a]volume={}dB[musik];[stimme][musik]amix=inputs=2:duration=first:"
            "dropout_transition=0:normalize=0,{}[ton]").format(MUSIC_VOLUME_DB, loudness)


def command_mix(args):
    voice = Path(args.ton)
    voice = voice / "sprecher.wav" if voice.is_dir() else voice
    for needed in (Path(args.video), voice) + ((Path(args.musik),) if args.musik else ()):
        if not needed.exists():
            raise SpeakerError("Datei fehlt: {}".format(needed))
    inputs = ["-i", str(args.video), "-i", str(voice)]
    if args.musik:
        inputs += ["-stream_loop", "-1", "-i", str(args.musik)]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(inputs + ["-filter_complex", mix_filter(bool(args.musik)), "-map", "0:v:0", "-map", "[ton]",
                         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                         "-movflags", "+faststart", str(args.out)])
    print("Video mit Ton gespeichert: {}".format(args.out))
    return 0


def command_sample(args):
    """Ein kurzer Satz als WAV, damit man eine Stimme im Studio vorab anhören kann."""
    service = choose_service(args.dienst)
    language = choose_language(args.sprache)
    voice = choose_voice(args.stimme, service, language)
    text = SAMPLE_TEXTS.get(language.split("-")[0].lower(), SAMPLE_TEXTS["en"])
    pcm, _ = synthesize(service, text, voice, language, "+0%", "")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    write_wav(Path(args.out), pcm)
    print("Probe gespeichert: {} (Stimme {}, {})".format(args.out, voice, service))
    return 0


def print_voices(voices, as_json):
    if as_json:
        print(json.dumps([{"name": name, "gender": gender} for name, gender in voices]))
    else:
        for name, gender in voices:
            print("{}  ({})".format(name, gender) if gender else name)
    return 0


def command_voices(args):
    service = choose_service(args.dienst)
    if service == "google":
        if not args.json:
            print("Google-Stimmen (für alle Sprachen):")
        return print_voices([(name, "") for name in GOOGLE_VOICES], args.json)
    try:
        import asyncio
        import edge_tts
        voices = asyncio.run(edge_tts.list_voices())
    except ImportError:
        raise SpeakerError("Das Paket edge-tts fehlt. Bitte den Installer des Motion Studios erneut starten.")
    except Exception as error:
        raise SpeakerError("Die Stimmenliste ist nicht erreichbar: {}".format(str(error)[:200]))
    prefix = choose_language(args.sprache).split("-")[0].lower() + "-"
    return print_voices([(voice["ShortName"], voice.get("Gender", "")) for voice in voices
                         if voice["ShortName"].lower().startswith(prefix)], args.json)


def build_parser():
    parser = argparse.ArgumentParser(description="Sprecherstimme, Zeitleiste und Untertitel für Erklärvideos.")
    commands = parser.add_subparsers(dest="befehl", required=True)

    check = commands.add_parser("pruefen", help="Sprechertext prüfen, ohne Ton zu erzeugen")
    check.add_argument("text")
    check.set_defaults(run=command_check)

    speak = commands.add_parser("sprechen", help="Ton, Zeitleiste und Untertitel erzeugen")
    speak.add_argument("text")
    speak.add_argument("--out", required=True, help="Ordner für Ton und Zeitleiste")
    speak.add_argument("--dienst", choices=SERVICES, help="Standard: Einstellung im Studio, sonst edge")
    speak.add_argument("--stimme", help="Name der Stimme (siehe Befehl stimmen)")
    speak.add_argument("--sprache", help="z. B. de-DE oder en-US. Standard: Einstellung im Studio, sonst de-DE")
    speak.add_argument("--tempo", default="+0%", help="nur edge, z. B. +10%% oder -5%%")
    speak.add_argument("--stil", default="", help="nur google: kurze englische Sprechanweisung")
    speak.set_defaults(run=command_speak)

    mix = commands.add_parser("mischen", help="Sprecherton (und Musik) unter ein Video legen")
    mix.add_argument("video")
    mix.add_argument("--ton", required=True, help="Ordner von sprechen oder eine WAV-Datei")
    mix.add_argument("--musik", help="optionale Musikdatei, wird leise unterlegt")
    mix.add_argument("--out", required=True)
    mix.set_defaults(run=command_mix)

    voices = commands.add_parser("stimmen", help="verfügbare Stimmen auflisten")
    voices.add_argument("--dienst", choices=SERVICES)
    voices.add_argument("--sprache")
    voices.add_argument("--json", action="store_true", help="Liste als JSON ausgeben")
    voices.set_defaults(run=command_voices)

    sample = commands.add_parser("probe", help="einen kurzen Satz zum Anhören einer Stimme erzeugen")
    sample.add_argument("--out", required=True, help="Zieldatei (WAV)")
    sample.add_argument("--dienst", choices=SERVICES)
    sample.add_argument("--stimme")
    sample.add_argument("--sprache")
    sample.set_defaults(run=command_sample)
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        return args.run(args)
    except SpeakerError as error:
        print("FEHLER " + str(error))
        return 1


if __name__ == "__main__":
    sys.exit(main())
