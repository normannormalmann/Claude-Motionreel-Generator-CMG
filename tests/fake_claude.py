"""Simuliert die Claude-Code-CLI für Tests (stream-json-Ausgabe, auth-Befehle)."""

import json
import os
import re
import struct
import sys
import time
import zlib
from pathlib import Path

SESSION_ID = "test-session-1"
FOLDER_HINT = re.compile(r"Kontaktübersichten nur in ([^\n]+?)/ und alle")


def tiny_png(red, green, blue):
    """Ein einfarbiges PNG mit 16 × 9 Bildpunkten, ohne fremde Bibliothek."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\x00" + bytes((red, green, blue)) * 16 for _ in range(9))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 9, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def emit(event):
    sys.stdout.write(json.dumps(event) + "\n")
    sys.stdout.flush()


def main():
    args = sys.argv[1:]
    if args[:2] == ["auth", "status"]:
        emit({"loggedIn": True, "authMethod": "claude.ai"})
        return 0
    if args[:2] == ["auth", "login"]:
        print("Öffne https://claude.ai/oauth/authorize?test=1 im Browser")
        return 0

    message = sys.stdin.read()
    resumed = "--resume" in args
    # Wie das echte Claude: Ergebnisse in den Gesprächsordner, den das Studio vorgibt.
    match = FOLDER_HINT.search(" ".join(args))
    results = match.group(1) if match else "exports/ohne-ordner"
    folder = results.rsplit("/", 1)[-1]
    emit({"type": "system", "subtype": "init", "session_id": SESSION_ID})
    if "langsam" in message:
        time.sleep(30)
    if "umgebung" in message:
        # Zeigt, was das Studio der KI an Einstellungen mitgibt (vom Schlüssel nur die Länge).
        emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "dienst={} schluessel={} sprache={}".format(
            os.environ.get("CMG_TTS_DIENST"), len(os.environ.get("GEMINI_API_KEY", "")),
            os.environ.get("CMG_TTS_SPRACHE")) + " dateien=" + os.environ.get("CMG_DATEIEN", "")}]}})
    if "vorspann" in message:
        # Zeigt, was das Studio dem Auftrag voranstellt.
        emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "erste Zeile: " + message.split("\n")[0][:80]}]}})
    if "internet" in message:
        # Zeigt, ob das Studio der KI die Web-Werkzeuge erlaubt.
        allowed = args[args.index("--allowedTools") + 1:] if "--allowedTools" in args else []
        allowed = allowed[:allowed.index("--disallowedTools")] if "--disallowedTools" in allowed else allowed
        emit({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "web={}".format("an" if "WebFetch" in allowed else "aus")},
            {"type": "text", "text": "netz={}".format(os.environ.get("CMG_INTERNET"))},
            {"type": "tool_use", "name": "WebFetch", "input": {"url": "https://www.example.com/seite?x=1"}},
            {"type": "tool_use", "name": "WebFetch", "input": {"url": "http://[::1"}},
            {"type": "tool_use", "name": "WebSearch", "input": {"query": "Animationsstile"}}]}})
    if "werkzeuge" in message:
        # Typische Schritte eines echten Laufs: bauen, prüfen, rendern.
        python = '"C:/venv/python.exe"'
        emit({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Write", "input": {"file_path": "projekte/{}/szene.html".format(folder)}},
            {"type": "tool_use", "name": "Bash", "input": {"command": python + " tools/pruefen.py bild a.html --dauer 5"}},
            {"type": "tool_use", "name": "Bash", "input": {"command": python + " tools/rendern.py a.html --out b.mp4"}},
            {"type": "tool_use", "name": "Bash", "input": {"command": "echo fortschritt={}".format(
                "ja" if os.environ.get("CMG_FORTSCHRITT", "").endswith("fortschritt.json") else "nein")}},
        ]}})
        if "rendern" in message:
            # Wie tools/rendern.py: Fortschritt melden und eine Weile "rendern".
            Path(os.environ["CMG_FORTSCHRITT"]).write_text('{"schritt": "bilder", "fertig": 376, "gesamt": 755}',
                                                           encoding="utf-8")
            time.sleep(6)
        emit({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "session_id": SESSION_ID})
        return 0
    if "vorschlagsbilder" in message:
        # Wie tools/vorschlaege.py: ein Satz mit vier Bildern unter exports/<Gespräch>/vorschlaege/<Kennung>,
        # dazu ein älterer Satz, der nicht zur Antwort gehört. "ohne bilder": Das Aufnehmen ist gescheitert.
        current = "20261218-110000-cd34" if "ohne bilder" in message else "20261218-101500-ab12"
        older = "20261218-090000-0000"
        for name, count in ((older, 2), (current, 0 if "ohne bilder" in message else 4)):
            target = Path.cwd() / results / "vorschlaege" / name
            target.mkdir(parents=True, exist_ok=True)
            for number in range(1, count + 1):
                (target / "vorschlag_{}.png".format(number)).write_bytes(tiny_png(60 * number, 40, 200 - 40 * number))
        plan = "\n\n- Szene 1: Aufhänger\n- Szene 2: Schluss" if "mit plan" in message else ""
        emit({"type": "assistant", "message": {"content": [{"type": "text", "text":
            "1. Editorial\n2. Isometrie\n3. Linolschnitt\n4. Flat mit Schatten{}\n\n<<VORSCHLAEGE {}>>".format(plan, current)}]}})
        emit({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "session_id": SESSION_ID})
        return 0
    if "ablaufplan" in message:
        emit({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "- Szene 1: Aufhänger\n- Szene 2: Schluss\n\n<<ABLAUFPLAN>>"}]}})
        emit({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "session_id": SESSION_ID})
        return 0
    emit({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "Verstanden: **{}** (resume={})".format(message.strip()[:40], "ja" if resumed else "nein")},
        {"type": "tool_use", "name": "Write", "input": {"file_path": "{}/fake.mp4".format(results)}},
    ]}})
    exports = Path.cwd() / results
    exports.mkdir(parents=True, exist_ok=True)
    (exports / "fake.mp4").write_bytes(b"\x00" * 2048)
    if "fehler" in message:
        emit({"type": "result", "subtype": "error_during_execution", "is_error": True,
              "result": "Invalid API key · Please run /login", "session_id": SESSION_ID})
        return 1
    emit({"type": "result", "subtype": "success", "is_error": False, "result": "ok",
          "session_id": SESSION_ID, "total_cost_usd": 0.01})
    return 0


if __name__ == "__main__":
    sys.exit(main())
