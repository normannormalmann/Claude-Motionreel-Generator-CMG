"""Motion Studio – lokale Oberfläche für Claude Code und Codex.

Startet einen kleinen Webserver auf 127.0.0.1 und öffnet ihn im Browser.
Nur die Python-Standardbibliothek wird benötigt.

Zugriffsschutz: Der Starter öffnet den Browser mit einer geheimen Startkennung
(/?k=...). Diese wird gegen ein HttpOnly-Cookie getauscht. Ohne Cookie gibt es
keinen Zugriff – auch nicht für andere Programme oder Benutzer auf dem Rechner.
"""

import json
import logging
import os
import secrets
import sys
import threading
import time
import urllib.request
import webbrowser
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

import media_files as media  # noqa: E402
from app_settings import AppSettings, AppSettingsError  # noqa: E402
import platform_support as ps  # noqa: E402
from claude_bridge import BusyError, EngineMissingError, ProjectNameError, StudioBridge  # noqa: E402
from conversations import ConversationNotFoundError  # noqa: E402
from engines import ENGINES, answer_language  # noqa: E402
from presets import PresetError, PresetStore  # noqa: E402
from updates import UpdateChecker, UpdateUnavailableError  # noqa: E402
from voice_settings import VoiceSettings, VoiceSettingsError  # noqa: E402
from voice_tools import SampleBusyError, VoiceToolError, VoiceTools, spoken_language  # noqa: E402
import workspace  # noqa: E402
from workspace import WorkspaceError  # noqa: E402

IDLE_SHUTDOWN_SECONDS = 180
UPDATE_SHUTDOWN_DELAY_SECONDS = 1.0
APP_DIR = Path(__file__).resolve().parent
STARTUP_GRACE_SECONDS = 90
LONG_POLL_SECONDS = 20
MAX_UPLOAD_BYTES = 500 * 1024 * 1024
MAX_JSON_BYTES = 200 * 1024
COOKIE_NAME = "motion_studio"
STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_FILES = {
    "app.css": "text/css; charset=utf-8", "app.js": "text/javascript; charset=utf-8",
    "presets.js": "text/javascript; charset=utf-8", "i18n.js": "text/javascript; charset=utf-8",
    "progress.js": "text/javascript; charset=utf-8", "feedback.js": "text/javascript; charset=utf-8",
    "choices.js": "text/javascript; charset=utf-8", "brands.js": "text/javascript; charset=utf-8",
    "settings.js": "text/javascript; charset=utf-8", "timeline.js": "text/javascript; charset=utf-8",
    "styles.js": "text/javascript; charset=utf-8", "styles-data.js": "text/javascript; charset=utf-8", "styles.jpg": "image/jpeg",
    "favicon.png": "image/png", "apple-touch-icon.png": "image/png",
}
MAX_IMPORT_BYTES = 2 * 1024 * 1024
PAGE_CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            "media-src 'self' blob:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
MEDIA_CSP = "sandbox; default-src 'none'"
LOCKED_PAGE = (
    "<!doctype html><meta charset='utf-8'><title>Motion Studio</title>"
    "<link rel='icon' type='image/png' href='/static/favicon.png'>"
    "<body style='font-family:system-ui;max-width:32rem;margin:15vh auto;padding:0 16px'>"
    "<h1>Motion Studio</h1><p>Bitte öffne das Studio über das Symbol <strong>„Motion Studio“</strong> "
    "auf deinem Desktop bzw. Schreibtisch.</p>"
    "<p lang='en'>Please open the studio using the <strong>“Motion Studio”</strong> icon "
    "on your desktop.</p></body>"
)


class UnknownEngineError(Exception):
    """Die Anfrage nennt einen Dienst, den das Studio nicht kennt."""


class StudioServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, bridge, studio_dir):
        super().__init__(address, StudioHandler)
        self.bridge = bridge
        self.studio_dir = Path(studio_dir)
        self.presets = PresetStore(studio_dir)
        self.updates = UpdateChecker(APP_DIR, bridge.data_dir, studio_dir)
        self.voice = VoiceSettings(bridge.data_dir)
        self.voice_tools = VoiceTools(studio_dir)
        bridge.extra_environment = self.voice.environment
        self.settings = AppSettings(bridge.data_dir, studio_dir)
        bridge.internet_allowed = self.settings.internet
        bridge.three_d_allowed = self.settings.three_d
        self.updating = False
        # Schützt "Auftrag starten" und "Update starten" gegeneinander.
        self.job_lock = threading.Lock()
        self.launch_key = secrets.token_urlsafe(32)
        self.session_token = secrets.token_urlsafe(32)
        self.last_seen = time.time() + STARTUP_GRACE_SECONDS

    def handle_error(self, request, client_address):
        """Ein geschlossener Browser-Tab ist kein Fehler; alles andere landet im Protokoll."""
        if isinstance(sys.exc_info()[1], (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        logging.exception("Fehler bei einer Anfrage von %s", client_address[0])

    @property
    def allowed_hosts(self):
        port = self.server_address[1]
        return {"127.0.0.1:{}".format(port), "localhost:{}".format(port)}

    @property
    def launch_url(self):
        return "http://127.0.0.1:{}/?k={}".format(self.server_address[1], self.launch_key)


def tokens_match(supplied, expected):
    return secrets.compare_digest((supplied or "").encode("utf-8"), expected.encode("utf-8"))


class StudioHandler(BaseHTTPRequestHandler):
    server_version = "MotionStudio/1.0"

    def log_message(self, fmt, *args):
        logging.debug("%s - %s", self.address_string(), fmt % args)

    # ------------------------------------------------------------ Antworten

    def _security_headers(self, csp=PAGE_CSP):
        self.send_header("Content-Security-Policy", csp)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")

    def _send_bytes(self, body, content_type, status=HTTPStatus.OK, extra_headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self._security_headers()
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, data, status=HTTPStatus.OK):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send_bytes(body, "application/json; charset=utf-8", status)

    def _send_error(self, status, message):
        self._send_json({"error": message}, status)

    def _discard_body(self):
        """Liest den Inhalt einer abgelehnten Anfrage, bevor die Antwort geht.

        Bleibt er ungelesen, bricht Windows die Verbindung gelegentlich ab, ehe die Gegenseite die
        Antwort gelesen hat. Große oder unklare Inhalte werden nicht gelesen; dann endet die Verbindung.
        """
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if 0 <= length <= MAX_JSON_BYTES:
            self.rfile.read(length)
        else:
            self.close_connection = True

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_JSON_BYTES:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    # ------------------------------------------------------------ Sicherheit

    def _is_trusted_origin(self):
        """Wehrt fremde Webseiten ab (DNS-Rebinding, Cross-Site-Anfragen, Einbetten)."""
        if self.headers.get("Host") not in self.server.allowed_hosts:
            return False
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin.replace("http://", "", 1) in self.server.allowed_hosts

    def _has_session(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie") or "")
        except CookieError:
            return False
        morsel = cookie.get(COOKIE_NAME)
        return morsel is not None and tokens_match(morsel.value, self.server.session_token)

    # ------------------------------------------------------------ Routing

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if not self._is_trusted_origin():
            return self._send_error(HTTPStatus.FORBIDDEN, "Zugriff verweigert")
        if url.path == "/api/hello":
            return self._send_json({"app": "motion-studio"})
        if url.path == "/":
            return self._serve_index(query)
        if url.path == "/favicon.ico":
            # Manche Browser fragen ohne Blick ins HTML direkt danach.
            return self._send_bytes((STATIC_DIR / "favicon.png").read_bytes(), "image/png")
        if url.path.startswith("/static/"):
            name = url.path[len("/static/"):]
            if name in STATIC_FILES:
                return self._send_bytes((STATIC_DIR / name).read_bytes(), STATIC_FILES[name])
            return self._send_error(HTTPStatus.NOT_FOUND, "Nicht gefunden")
        if not self._has_session():
            return self._send_error(HTTPStatus.FORBIDDEN, "Zugriff verweigert")
        self.server.last_seen = time.time()
        if url.path.startswith("/media/"):
            return self._send_media(url.path)
        routes = {
            "/api/state": lambda: self._state(query),
            "/api/auth": lambda: self._send_json(self.server.bridge.auth_status(
                self._engine_param((query.get("engine") or ["claude"])[0]), force="force" in query)),
            "/api/files": self._list_files,
            "/api/progress": lambda: self._send_json({"render": self.server.bridge.render_progress()}),
            "/api/login": lambda: self._send_json(self.server.bridge.login_snapshot()),
            "/api/presets": lambda: self._send_json({"presets": self.server.presets.list_all()}),
            "/api/presets/export": self._export_presets,
            "/api/update": lambda: self._send_json(self.server.updates.status(force="force" in query)),
            "/api/voice": lambda: self._send_json(self.server.voice.status()),
            "/api/settings": lambda: self._send_json(self.server.settings.status()),
            "/api/brands": lambda: self._send_json(self._brands()),
            "/api/voice/voices": lambda: self._voice_list((query.get("lang") or [""])[0]),
            "/api/conversations": lambda: self._send_json({
                "conversations": self.server.bridge.list_conversations((query.get("q") or [""])[0][:200])}),
        }
        handler = routes.get(url.path)
        if handler is None:
            return self._send_error(HTTPStatus.NOT_FOUND, "Nicht gefunden")
        try:
            return handler()
        except UnknownEngineError:
            return self._send_error(HTTPStatus.BAD_REQUEST, "Unbekannter Dienst.")
        except PresetError as error:
            return self._send_error(HTTPStatus.SERVICE_UNAVAILABLE, str(error))
        except VoiceToolError as error:
            return self._send_error(HTTPStatus.BAD_GATEWAY, str(error))

    def do_POST(self):
        url = urlparse(self.path)
        # Der eigene Kopf-Eintrag erzwingt bei fremden Seiten eine CORS-Vorabprüfung, die wir nie erlauben.
        if not (self._is_trusted_origin() and self._has_session() and self.headers.get("X-Studio-Request") == "1"):
            self._discard_body()
            return self._send_error(HTTPStatus.FORBIDDEN, "Zugriff verweigert")
        self.server.last_seen = time.time()
        try:
            return self._dispatch_post(url.path)
        except BusyError:
            return self._send_error(HTTPStatus.CONFLICT, "Es läuft gerade noch ein Auftrag. Bitte warten oder abbrechen.")
        except UpdateUnavailableError:
            return self._send_error(HTTPStatus.BAD_REQUEST, "Es gibt gerade kein Update.")
        except EngineMissingError as error:
            return self._send_error(HTTPStatus.SERVICE_UNAVAILABLE, "{} wurde nicht gefunden. Bitte den Installer "
                                    "erneut starten.".format(error.engine.label))
        except UnknownEngineError:
            return self._send_error(HTTPStatus.BAD_REQUEST, "Unbekannter Dienst.")
        except (PresetError, VoiceSettingsError, AppSettingsError, WorkspaceError) as error:
            return self._send_error(HTTPStatus.BAD_REQUEST, str(error))
        except ProjectNameError:
            return self._send_error(HTTPStatus.BAD_REQUEST, "Der Projektname eignet sich nicht als Ordner. Erlaubt sind "
                                    "Buchstaben, Ziffern, Leerzeichen und Bindestriche, höchstens {} Zeichen."
                                    .format(workspace.MAX_NAME))
        except VoiceToolError as error:
            return self._send_error(HTTPStatus.BAD_GATEWAY, str(error))
        except SampleBusyError:
            return self._send_error(HTTPStatus.CONFLICT, "Es wird gerade schon eine Hörprobe erzeugt.")

    @staticmethod
    def _engine_param(value):
        if value not in ENGINES:
            raise UnknownEngineError(value)
        return value

    def _dispatch_post(self, path):
        bridge = self.server.bridge
        if path.startswith("/api/presets/"):
            return self._preset_action(path)
        if path == "/api/update/start":
            return self._start_update()
        if path == "/api/voice":
            data = self._read_json()
            return self._send_json(self.server.voice.update(data.get("service"), data.get("google_key"),
                                                                  data.get("language"), data.get("voice")))
        if path == "/api/settings":
            data = self._read_json()
            return self._send_json(self.server.settings.update(data.get("internet"), data.get("drei_d")))
        if path == "/api/brands/create":
            if bridge.busy:
                raise BusyError()
            bridge.set_brand(workspace.create_brand(self.server.studio_dir, self._read_json().get("name")))
            return self._send_json(self._brands())
        if path == "/api/brand":
            name = self._read_json().get("name")
            bridge.set_brand(name if isinstance(name, str) else None)
            return self._send_json(self._brands())
        if path == "/api/voice/sample":
            return self._voice_sample(self._read_json())
        if path == "/api/conversations/open":
            try:
                bridge.open_conversation(str(self._read_json().get("id", "")))
            except ConversationNotFoundError:
                return self._send_error(HTTPStatus.NOT_FOUND, "Dieses Gespräch gibt es nicht mehr.")
            return self._send_json({"ok": True})
        if path == "/api/update/ack":
            self.server.updates.acknowledge_result()
            return self._send_json({"ok": True})
        if path == "/api/chat":
            data = self._read_json()
            message = str(data.get("message", "")).strip()
            if not message:
                return self._send_error(HTTPStatus.BAD_REQUEST, "Bitte einen Auftrag eingeben.")
            with self.server.job_lock:
                if self.server.updating:
                    return self._send_error(HTTPStatus.CONFLICT, "Das Studio wird gerade aktualisiert.")
                project = data.get("project") if isinstance(data.get("project"), str) else ""
                bridge.start_chat(message, str(data.get("model", "")), answer_language(data.get("lang")),
                                  project.strip() or None)
        elif path == "/api/stop":
            bridge.stop()
        elif path == "/api/reset":
            bridge.reset()
        elif path == "/api/upload":
            return self._upload()
        elif path == "/api/open":
            self._open_folder(self._read_json().get("target"))
        elif path == "/api/login":
            bridge.start_login(self._engine_param(str(self._read_json().get("engine", "claude"))))
        elif path == "/api/login/code":
            bridge.send_login_code(str(self._read_json().get("code", "")))
        elif path != "/api/ping":
            return self._send_error(HTTPStatus.NOT_FOUND, "Nicht gefunden")
        return self._send_json({"ok": True})

    # ------------------------------------------------------------ Endpunkte

    def _preset_action(self, path):
        store = self.server.presets
        if path == "/api/presets/save":
            return self._send_json({"preset": store.save(self._read_json().get("preset"))})
        if path == "/api/presets/delete":
            store.delete(str(self._read_json().get("id", "")))
            return self._send_json({"ok": True})
        if path == "/api/presets/import":
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_IMPORT_BYTES:
                raise PresetError("Die Datei ist leer oder zu groß.")
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
            except (ValueError, RecursionError):
                raise PresetError("Die Datei ist keine gültige Vorlagen-Datei.")
            imported, skipped = store.import_presets(data)
            return self._send_json({"imported": imported, "skipped": skipped})
        return self._send_error(HTTPStatus.NOT_FOUND, "Nicht gefunden")

    def _start_update(self):
        """Startet den Update-Helfer und beendet das Studio kurz danach – nie während eines Auftrags."""
        server = self.server
        with server.job_lock:
            if server.updating:
                return self._send_error(HTTPStatus.CONFLICT, "Das Update läuft bereits.")
            if server.bridge.busy:
                raise BusyError()
            server.updates.start()
            server.updating = True
        threading.Timer(UPDATE_SHUTDOWN_DELAY_SECONDS, server.shutdown).start()
        return self._send_json({"ok": True})

    def _export_presets(self):
        body = json.dumps(self.server.presets.export(), ensure_ascii=False, indent=2).encode("utf-8")
        headers = {"Content-Disposition": 'attachment; filename="motion-studio-vorlagen.json"'}
        return self._send_bytes(body, "application/json; charset=utf-8", extra_headers=headers)

    def _serve_index(self, query):
        supplied_key = (query.get("k") or [""])[0]
        if supplied_key and tokens_match(supplied_key, self.server.launch_key):
            cookie = "{}={}; HttpOnly; SameSite=Strict; Path=/".format(COOKIE_NAME, self.server.session_token)
            return self._send_bytes(b"", "text/plain", HTTPStatus.SEE_OTHER, {"Location": "/", "Set-Cookie": cookie})
        if not self._has_session():
            return self._send_bytes(LOCKED_PAGE.encode("utf-8"), "text/html; charset=utf-8", HTTPStatus.FORBIDDEN)
        self.server.last_seen = time.time()
        return self._send_bytes((STATIC_DIR / "index.html").read_bytes(), "text/html; charset=utf-8")

    def _voice_list(self, ui_language):
        """Stimmen des gewählten Dienstes in der Sprache der Stimme (oder der Oberfläche)."""
        voice = self.server.voice
        status = voice.status()
        language = spoken_language(status["language"], ui_language)
        voices = self.server.voice_tools.voices(status["service"], language, voice.environment())
        return self._send_json({"voices": voices, "language": language})

    def _voice_sample(self, data):
        voice = self.server.voice
        status = voice.status()
        name = data.get("voice") if isinstance(data.get("voice"), str) else ""
        sample = self.server.voice_tools.sample(status["service"], name,
                                                spoken_language(status["language"], data.get("lang")),
                                                voice.environment())
        return self._send_bytes(sample, "audio/wav")

    def _state(self, query):
        try:
            start = max(0, int((query.get("from") or ["0"])[0]))
        except ValueError:
            start = 0
        bridge = self.server.bridge
        if "wait" in query:
            return self._send_json(bridge.wait_for_items(start, LONG_POLL_SECONDS))
        return self._send_json(bridge.snapshot(start))

    def _brands(self):
        studio, brand = self.server.studio_dir, self.server.bridge.brand
        return {"brands": workspace.list_brands(studio), "current": brand,
                "projects": workspace.list_projects(studio, brand)}

    def _list_files(self):
        """Rechts erscheinen nur die Ergebnisse des aktuellen Gesprächs und die Dateien seiner Marke."""
        bridge = self.server.bridge
        studio, place = self.server.studio_dir, bridge.workspace
        if place.results_media:
            exports = media.list_media(studio, *place.results_media, hidden=media.HIDDEN_SUBFOLDERS)
        elif bridge.items and not place.brand:
            # Gespräch aus einer älteren Version ohne eigenen Ordner: dessen Videos liegen direkt in exports.
            exports = media.list_media(studio, "exports", top_level_only=True)
        else:
            exports = []
        return self._send_json({"exports": exports, "assets": media.list_media(studio, *place.files_media),
                                "conversation": bridge.folder, "project": bridge.folder, "brand": place.brand,
                                "files_dir": place.files_dir})

    def _open_folder(self, target):
        studio, place = self.server.studio_dir, self.server.bridge.workspace
        folder = studio
        if target == "conversation":
            folder = self.server.bridge.folder_path or studio / (
                "{}/{}".format(workspace.BRANDS_DIR, place.brand) if place.brand else "exports")
        elif target == "assets":
            folder = studio / place.files_dir
        elif target in media.MEDIA_ROOTS:
            folder = studio / target
        folder.mkdir(parents=True, exist_ok=True)
        ps.open_in_file_manager(folder)

    def _upload(self):
        name = media.safe_upload_name(self.headers.get("X-Filename"))
        length = int(self.headers.get("Content-Length") or 0)
        if not name or Path(name).suffix.lower() not in media.MEDIA_TYPES:
            return self._send_error(HTTPStatus.BAD_REQUEST, "Dieser Dateityp wird nicht unterstützt.")
        if length <= 0 or length > MAX_UPLOAD_BYTES:
            return self._send_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Die Datei ist zu groß (max. 500 MB).")
        target_dir = self.server.studio_dir / self.server.bridge.workspace.files_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        try:
            media.save_upload(self.rfile, length, target_dir / name)
        except media.UploadError:
            return self._send_error(HTTPStatus.BAD_REQUEST, "Der Upload wurde unterbrochen. Bitte erneut versuchen.")
        return self._send_json({"ok": True, "name": name})

    def _send_media(self, path):
        file_path = media.resolve_media(self.server.studio_dir, path)
        if file_path is None:
            return self._send_error(HTTPStatus.NOT_FOUND, "Datei nicht gefunden")
        size = file_path.stat().st_size
        byte_range = media.parse_range(self.headers.get("Range"), size)
        if byte_range is None:
            self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
            self.send_header("Content-Range", "bytes */{}".format(size))
            self.end_headers()
            return None
        start, end, partial = byte_range
        self.send_response(HTTPStatus.PARTIAL_CONTENT if partial else HTTPStatus.OK)
        self.send_header("Content-Type", media.MEDIA_TYPES[file_path.suffix.lower()])
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self._security_headers(MEDIA_CSP)
        if partial:
            self.send_header("Content-Range", "bytes {}-{}/{}".format(start, end, size))
        self.end_headers()
        try:
            with open(file_path, "rb") as handle:
                handle.seek(start)
                remaining = end - start + 1
                while remaining > 0:
                    chunk = handle.read(min(media.CHUNK_SIZE, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass
        return None


# ---------------------------------------------------------------- Start


def write_private_json(path, data):
    """Schreibt eine Datei, die nur der eigene Benutzer lesen darf."""
    path.write_text(json.dumps(data), encoding="utf-8")
    if not ps.IS_WINDOWS:
        os.chmod(path, 0o600)


def running_instance_url(info_file):
    """Läuft das Studio schon? Dann dessen Startadresse (mit Startkennung) zurückgeben."""
    try:
        info = json.loads(info_file.read_text(encoding="utf-8"))
        base = "http://127.0.0.1:{}/".format(int(info["port"]))
        with urllib.request.urlopen(base + "api/hello", timeout=2) as response:
            if json.loads(response.read().decode("utf-8")).get("app") == "motion-studio":
                return "{}?k={}".format(base, info["key"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def create_server(studio_dir, data_dir, port=0):
    """Port 0 = zufälliger freier Port; so kann kein anderes Programm ihn vorab belegen."""
    bridge = StudioBridge(studio_dir, data_dir)
    return StudioServer(("127.0.0.1", port), bridge, studio_dir)


def watch_idle(server):
    """Beendet das Studio, wenn der Browser geschlossen wurde und nichts mehr läuft."""
    while True:
        time.sleep(10)
        idle = time.time() - server.last_seen
        if idle > IDLE_SHUTDOWN_SECONDS and not server.bridge.busy:
            logging.info("Keine Verbindung mehr – Studio wird beendet.")
            server.shutdown()
            return


def main():
    data_dir = ps.app_data_dir()
    logging.basicConfig(
        filename=str(data_dir / "studio-app.log"), level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8",
    )
    info_file = data_dir / "server.json"
    existing = running_instance_url(info_file)
    if existing:
        webbrowser.open(existing)
        return 0

    studio = ps.studio_dir()
    for folder in ("exports", "assets"):
        (studio / folder).mkdir(parents=True, exist_ok=True)
    server = create_server(studio, data_dir)
    write_private_json(info_file, {"port": server.server_address[1], "key": server.launch_key})
    logging.info("Motion Studio läuft auf Port %s (Studio-Ordner: %s)", server.server_address[1], studio)
    print("Motion Studio läuft – dieses Fenster kann offen bleiben.")

    if "--no-browser" not in sys.argv and os.environ.get("CMG_NO_BROWSER") != "1":
        threading.Timer(0.5, webbrowser.open, args=(server.launch_url,)).start()
    threading.Thread(target=watch_idle, args=(server,), daemon=True).start()
    try:
        server.serve_forever()
    finally:
        server.server_close()
        try:
            info_file.unlink()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
