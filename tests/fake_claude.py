"""Simuliert die Claude-Code-CLI für Tests (stream-json-Ausgabe, auth-Befehle)."""

import json
import os
import re
import sys
import time
from pathlib import Path

SESSION_ID = "test-session-1"
FOLDER_HINT = re.compile(r"exports/([\w-]+)/")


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
    folder = match.group(1) if match else "ohne-ordner"
    emit({"type": "system", "subtype": "init", "session_id": SESSION_ID})
    if "langsam" in message:
        time.sleep(30)
    if "umgebung" in message:
        # Zeigt, was das Studio der KI an Einstellungen mitgibt (vom Schlüssel nur die Länge).
        emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "dienst={} schluessel={} sprache={}".format(
            os.environ.get("CMG_TTS_DIENST"), len(os.environ.get("GEMINI_API_KEY", "")),
            os.environ.get("CMG_TTS_SPRACHE"))}]}})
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
    if "ablaufplan" in message:
        emit({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "- Szene 1: Aufhänger\n- Szene 2: Schluss\n\n<<ABLAUFPLAN>>"}]}})
        emit({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "session_id": SESSION_ID})
        return 0
    emit({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "Verstanden: **{}** (resume={})".format(message.strip()[:40], "ja" if resumed else "nein")},
        {"type": "tool_use", "name": "Write", "input": {"file_path": "exports/{}/fake.mp4".format(folder)}},
    ]}})
    exports = Path.cwd() / "exports" / folder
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
