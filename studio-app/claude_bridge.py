"""Verbindung zu den KI-Motoren (Claude Code, Codex): Aufträge ausführen, Fortschritt sammeln, Anmeldung."""

import json
import logging
import os
import re
import signal
import subprocess
import threading
import time
from pathlib import Path

import platform_support as ps
from conversations import ConversationArchive, new_conversation_id, valid_id
from engines import RunState, engine_for, resolve_model, state_note, valid_session_id
from progress import RenderProgress
from workspace import (BRANDS_DIR, GENERAL_RESULTS, GENERAL_SOURCES, Workspace, WorkspaceError, clean_name, find_brand,
                       find_project, is_reserved, list_brands)

MAX_ITEMS = 600
MAX_STDERR_CHARS = 4000
AUTH_CACHE_SECONDS = 30
LOGIN_HINT = re.compile(r"log ?in|logged out|api key|authenticat|anmeld|unauthori[sz]ed|oauth", re.IGNORECASE)
URL_PATTERN = re.compile(r"https://\S+")
FOLDER_PATTERN = re.compile(r"\w[\w-]{0,79}")
FOLDER_SEPARATORS = re.compile(r"[^\w]+")
MAX_FOLDER_TITLE = 40


def conversation_folder_name(message, existing_dirs, now=None):
    """Ordnername für ein neues Gespräch, z. B. "2026-10-20_1412_Showreel-für-Studio-Nord"."""
    first_line = (message.strip().splitlines() or [""])[0]
    title = FOLDER_SEPARATORS.sub("-", first_line).strip("-_")
    if len(title) > MAX_FOLDER_TITLE:
        title = title[:MAX_FOLDER_TITLE].rsplit("-", 1)[0] or title[:MAX_FOLDER_TITLE]
    stamp = time.strftime("%Y-%m-%d_%H%M", time.localtime(now))
    base = "{}_{}".format(stamp, title or "Gespraech")
    name, number = base, 2
    while any((Path(folder) / name).exists() for folder in existing_dirs):
        name, number = "{}-{}".format(base, number), number + 1
    return name


LOGGER = logging.getLogger("motion-studio")


class ProjectNameError(Exception):
    """Der gewünschte Projektname eignet sich nicht als Ordner."""


class BusyError(Exception):
    """Es läuft bereits ein Auftrag."""


class EngineMissingError(Exception):
    """Der gewählte Motor (Claude Code oder Codex) wurde nicht gefunden."""

    def __init__(self, engine):
        super().__init__(engine.label)
        self.engine = engine


class StudioBridge:
    def __init__(self, studio_dir, data_dir):
        self.studio_dir = Path(studio_dir)
        self.data_dir = Path(data_dir)
        self._lock = threading.Condition()
        self._process = None
        self._stderr = ""
        self._auth_cache = {}
        self._login_process = None
        self._login_engine = None
        self._login_lines = []
        self._login_state = "idle"
        self.items = self._load_json("chat.json", [])
        self._dropped = 0  # vorn gekürzte Einträge; die Zählung für die Browser läuft fortlaufend weiter
        self.sessions, self.engine_key, self.folder = self._load_sessions()
        session = self._load_json("session.json", {})
        session = session if isinstance(session, dict) else {}
        self.brand = self._known_brand(session.get("brand"))
        self.conversation_id = session.get("id") if valid_id(session.get("id")) else None
        self.updated = session.get("updated") if isinstance(session.get("updated"), (int, float)) else 0
        self.archive = ConversationArchive(data_dir)
        self.epoch = 0
        self.busy = False
        self._stopped = False
        # Zusätzliche Umgebungsvariablen für die KI (z. B. die Einstellungen der Sprecherstimme).
        self.extra_environment = dict
        self.internet_allowed = lambda: False
        self.three_d_allowed = lambda: False
        self.progress = RenderProgress(data_dir)

    # ------------------------------------------------------------ Persistenz

    def _load_json(self, name, default):
        try:
            return json.loads((self.data_dir / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return default

    def _load_sessions(self):
        data = self._load_json("session.json", {})
        data = data if isinstance(data, dict) else {}
        sessions = data.get("sessions")
        engine_key = data.get("engine")
        if not isinstance(sessions, dict):
            # Ältere Versionen kannten nur Claude: {"session_id": "..."}
            sessions = {"claude": data.get("session_id")}
            engine_key = "claude" if data.get("session_id") else None
        sessions = {key: value for key, value in sessions.items() if valid_session_id(value)}
        folder = data.get("folder")
        folder = folder if isinstance(folder, str) and self._valid_folder(folder) else None
        return sessions, engine_key, folder

    def _save_json(self, name, data):
        target = self.data_dir / name
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, target)

    def _persist(self):
        excess = max(0, len(self.items) - MAX_ITEMS)
        self.items = self.items[excess:]
        self._dropped += excess
        self._save_json("chat.json", self.items)
        self._save_json("session.json", {"sessions": self.sessions, "engine": self.engine_key, "folder": self.folder,
                                         "id": self.conversation_id, "updated": self.updated, "brand": self.brand})

    def _add(self, item):
        with self._lock:
            self.items.append(item)
            self._lock.notify_all()

    def _known_brand(self, name):
        """Eine Marke, die es im Studio-Ordner gibt – sonst None („Allgemein“)."""
        return find_brand(self.studio_dir, name) if isinstance(name, str) else None

    @property
    def workspace(self):
        return Workspace(self.brand, self.folder)

    @property
    def folder_path(self):
        """Ordner der Ergebnisse dieses Gesprächs (oder None vor dem ersten Auftrag)."""
        results = self.workspace.results_dir
        return self.studio_dir / results if results else None

    def _project_folder(self, message, project):
        """Name des Projektordners: der gewünschte (ein vorhandenes Projekt wird fortgesetzt) oder ein neuer mit Datum."""
        if project:
            name = clean_name(project)
            if name is None:
                raise ProjectNameError()
            return find_project(self.studio_dir, self.brand, name) or name
        bases = ([self.studio_dir / BRANDS_DIR / self.brand] if self.brand else
                 [self.studio_dir / GENERAL_RESULTS, self.studio_dir / GENERAL_SOURCES])
        return conversation_folder_name(message, bases)

    @staticmethod
    def _valid_folder(folder):
        """Ordnername aus gespeicherten Daten: automatisch vergeben (mit Datum) oder ein Projektname."""
        if is_reserved(folder):
            return False
        return bool(FOLDER_PATTERN.fullmatch(folder)) or clean_name(folder) == folder

    # ------------------------------------------------------------ Status

    def snapshot(self, start):
        """Einträge ab der fortlaufenden Position start; sie zählt auch gekürzte Einträge mit."""
        with self._lock:
            return {"items": self.items[max(0, start - self._dropped):], "next": self._dropped + len(self.items),
                    "busy": self.busy, "epoch": self.epoch, "brand": self.brand, "project": self.folder}

    def render_progress(self):
        """Stand des laufenden Renderns für die Oberfläche (None, wenn gerade nichts rendert)."""
        return self.progress.read() if self.busy else None

    def wait_for_items(self, start, timeout):
        with self._lock:
            self._lock.wait_for(lambda: self._dropped + len(self.items) > start or not self.busy, timeout=timeout)
        return self.snapshot(start)

    def auth_status(self, engine_key="claude", force=False):
        engine = engine_for(engine_key)
        checked_at, cached = self._auth_cache.get(engine.key, (0.0, None))
        if cached is not None and not force and time.time() - checked_at < AUTH_CACHE_SECONDS:
            return cached
        command = engine.command()
        if not command:
            result = {"engine": engine.key, "installed": False, "logged_in": False}
        else:
            try:
                output = subprocess.run(
                    command + engine.auth_args(), capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=30, env=ps.tool_environment(),
                    **ps.hidden_process_flags()
                )
                logged_in = engine.parse_auth(output.returncode, output.stdout, output.stderr)
            except (OSError, subprocess.SubprocessError):
                logged_in = False
            result = {"engine": engine.key, "installed": True, "logged_in": logged_in}
        self._auth_cache[engine.key] = (time.time(), result)
        return result

    # ------------------------------------------------------------ Aufträge

    def start_chat(self, message, model_choice, lang="de", project=None):
        engine, model = resolve_model(model_choice)
        command = engine.command()
        if not command:
            raise EngineMissingError(engine)
        with self._lock:
            if self.busy:
                raise BusyError()
            folder = self.folder or self._project_folder(message, project)
            self.busy = True
            self.progress.clear()
            if self.items and self.engine_key and self.engine_key != engine.key:
                self.items.append({"kind": "note", "text": "Ab hier arbeitet {0}. {0} kennt den bisherigen "
                                   "Verlauf dieses Gesprächs nicht.".format(engine.label)})
            self.engine_key = engine.key
            if not self.folder:
                self.folder = folder
                if self.items:
                    # Gespräch aus einer älteren Version: Bisherige Videos liegen direkt in exports.
                    self.items.append({"kind": "note", "text": "Neue Videos dieses Gesprächs landen ab jetzt im "
                                       "Ordner {}.".format(self.workspace.results_dir)})
            self._ensure_conversation_id()
            self.items.append({"kind": "user", "text": message})
            self._lock.notify_all()

        session_flags = {} if ps.IS_WINDOWS else {"start_new_session": True}
        try:
            place = self.workspace
            for relative in (place.results_dir, place.sources_dir, place.files_dir):
                (self.studio_dir / relative).mkdir(parents=True, exist_ok=True)
            internet = self.internet_allowed() is True
            three_d = self.three_d_allowed() is True
            session = self.sessions.get(engine.key)
            args = command + engine.chat_args(model, session, place, lang, internet, three_d)
            # Ein fortgesetztes Gespräch erfährt den aktuellen Stand mit dem Auftrag; angezeigt wird nur der Auftrag.
            sent = state_note(internet, three_d) + "\n\n" + message if session else message
            self._process = subprocess.Popen(
                args, cwd=str(self.studio_dir), env=dict(ps.tool_environment(), **self.extra_environment(), **self.progress.environment(),
                                           CMG_INTERNET="1" if internet else "0", CMG_DATEIEN=place.files_dir),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                **ps.hidden_process_flags(), **session_flags
            )
        except OSError as error:
            self._finish({"kind": "error", "text": "{} konnte nicht gestartet werden: {}".format(engine.label, error)})
            return
        threading.Thread(target=self._run, args=(self._process, sent, engine), daemon=True).start()

    def _run(self, process, message, engine):
        self._stderr = ""
        threading.Thread(target=self._collect_stderr, args=(process,), daemon=True).start()
        try:
            process.stdin.write(message.encode("utf-8"))
            process.stdin.close()
        except OSError:
            pass

        run = RunState(self._add)
        for raw_line in process.stdout:
            event = self._parse(raw_line)
            if event is None:
                continue
            try:
                engine.consume(event, run)
            except Exception:  # noqa: BLE001 – eine unlesbare Meldung darf den Auftrag nie hängen lassen
                LOGGER.exception("Meldung von %s ließ sich nicht verarbeiten", engine.label)
                continue
            if run.session_id:
                self.sessions[engine.key] = run.session_id
        process.stdout.close()
        process.wait()
        self._finish(self._final_item(process.returncode, run, engine))

    def _collect_stderr(self, process):
        for raw_line in process.stderr:
            self._stderr = (self._stderr + raw_line.decode("utf-8", "replace"))[-MAX_STDERR_CHARS:]
        process.stderr.close()

    @staticmethod
    def _parse(raw_line):
        try:
            event = json.loads(raw_line.decode("utf-8", "replace"))
        except ValueError:
            return None
        return event if isinstance(event, dict) else None

    def _final_item(self, return_code, run, engine):
        if run.success:
            return {"kind": "done", "cost": run.cost}
        if self._stopped or (return_code is not None and return_code < 0):
            return {"kind": "error", "text": "Auftrag abgebrochen."}
        text = (run.error_text or self._stderr.strip()
                or "{} hat den Auftrag mit einem Fehler beendet.".format(engine.label))
        needs_login = bool(LOGIN_HINT.search(text))
        if needs_login:
            self._auth_cache.pop(engine.key, None)
        return {"kind": "error", "text": text[-1500:], "needs_login": needs_login, "engine": engine.key}

    def _finish(self, item):
        with self._lock:
            self.items.append(item)
            self.updated = time.time()
            self.busy = False
            self.progress.clear()
            self._process = None
            self._stopped = False
            self._persist()
            self._lock.notify_all()

    def stop(self):
        process = self._process
        if not process or process.poll() is not None:
            return
        self._stopped = True
        self._kill_tree(process)

    @staticmethod
    def _kill_tree(process):
        """Beendet einen Prozess samt Kindprozessen (Codex startet unter Node einen eigenen Prozess)."""
        if ps.IS_WINDOWS:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                           capture_output=True, **ps.hidden_process_flags())
        else:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except OSError:
                process.terminate()

    def reset(self):
        """Beginnt ein neues Gespräch; das bisherige wandert ins Archiv."""
        with self._lock:
            if self.busy:
                raise BusyError()
            self._archive_current()
            self._load_record(self._empty_record(self.brand))

    def set_brand(self, name):
        """Wechselt die Marke (None: „Allgemein“). Das laufende Gespräch wandert ins Archiv, es beginnt ein neues."""
        with self._lock:
            if self.busy:
                raise BusyError()
            brand = None if name is None else self._known_brand(name)
            if name is not None and brand is None:
                raise WorkspaceError("Diese Marke gibt es nicht.")
            if brand == self.brand and not self.items:
                return
            self._archive_current()
            self._load_record(self._empty_record(brand))

    @staticmethod
    def _empty_record(brand):
        return {"items": [], "sessions": {}, "engine": None, "folder": None, "id": None, "updated": 0, "brand": brand}

    # ------------------------------------------------------------ Gesprächsarchiv

    def _ensure_conversation_id(self):
        """Jedes Gespräch bekommt eine eigene Kennung, die im Archiv noch nicht vergeben ist."""
        if not self.conversation_id:
            self.conversation_id = self.archive.unique_id(new_conversation_id(self.folder))

    def _current_record(self):
        if not self.items:
            return None
        self._ensure_conversation_id()
        return {"id": self.conversation_id, "items": list(self.items), "sessions": dict(self.sessions),
                "engine": self.engine_key, "folder": self.folder, "updated": self.updated or time.time(),
                "brand": self.brand}

    def _archive_current(self):
        record = self._current_record()
        if record:
            self.archive.save(record)

    def _load_record(self, record):
        sessions = record.get("sessions") if isinstance(record.get("sessions"), dict) else {}
        folder = record.get("folder")
        self.items = [item for item in record.get("items") or [] if isinstance(item, dict)]
        self.sessions = {key: value for key, value in sessions.items() if valid_session_id(value)}
        self.engine_key = record.get("engine") if record.get("engine") in ("claude", "codex") else None
        self.brand = self._known_brand(record.get("brand"))
        lost_brand = isinstance(record.get("brand"), str) and self.brand is None
        # Gibt es den Markenordner nicht mehr, bekommt das Gespräch beim nächsten Auftrag einen neuen Ordner –
        # sonst landete es im gleichnamigen Projekt von „Allgemein“.
        valid = isinstance(folder, str) and self._valid_folder(folder) and not lost_brand
        self.folder = folder if valid else None
        self.conversation_id = record.get("id") if valid_id(record.get("id")) else None
        self.updated = record.get("updated") if isinstance(record.get("updated"), (int, float)) else 0
        self._dropped = 0
        self.epoch += 1  # andere offene Browser-Tabs laden das Gespräch dann neu
        self._persist()
        self._lock.notify_all()

    def list_conversations(self, query=""):
        with self._lock:
            current = self._current_record()
            brand = self.brand
        # Das Durchsuchen der Archivdateien darf laufende Aufträge nicht ausbremsen.
        # Gespräche einer Marke, deren Ordner es nicht mehr gibt, erscheinen unter „Allgemein“.
        known = {name.casefold(): name for name in list_brands(self.studio_dir)}
        return self.archive.search(query, current,
                                   accept=lambda entry: known.get((entry.get("brand") or "").casefold()) == brand)

    def open_conversation(self, conversation_id):
        """Holt ein archiviertes Gespräch zurück; das aktuelle wird vorher archiviert."""
        with self._lock:
            if self.busy:
                raise BusyError()
            if conversation_id == self.conversation_id and self.items:
                self.archive.remove(conversation_id)  # Überbleibsel, falls das Studio mittendrin beendet wurde
                return
            record = self.archive.load(conversation_id)
            self._archive_current()
            self._load_record(record)
            self.archive.remove(conversation_id)

    # ------------------------------------------------------------ Anmeldung

    def start_login(self, engine_key="claude"):
        engine = engine_for(engine_key)
        command = engine.command()
        if not command:
            raise EngineMissingError(engine)
        session_flags = {} if ps.IS_WINDOWS else {"start_new_session": True}
        with self._lock:
            previous = self._login_process
            if previous and previous.poll() is None:
                if self._login_engine == engine.key:
                    return
                # Ein laufendes "codex login" hält Port 1455 belegt – vor dem Wechsel sicher beenden.
                self._kill_tree(previous)
                try:
                    previous.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    pass
            self._login_lines = []
            self._login_engine = engine.key
            try:
                self._login_process = subprocess.Popen(
                    command + engine.login_args(), env=ps.tool_environment(),
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    **ps.hidden_process_flags(), **session_flags
                )
            except OSError as error:
                self._login_process = None
                self._login_state = "failed"
                self._login_lines.append("{} konnte nicht gestartet werden: {}".format(engine.label, error))
                return
            self._login_state = "running"
        threading.Thread(target=self._run_login, args=(self._login_process, engine.key), daemon=True).start()

    def _run_login(self, process, engine_key):
        lines = self._login_lines
        for raw_line in process.stdout:
            line = raw_line.decode("utf-8", "replace").rstrip()
            if line:
                lines.append(line)
        process.wait()
        process.stdout.close()
        process.stdin.close()
        self._auth_cache.pop(engine_key, None)
        with self._lock:
            if process is self._login_process:
                self._login_state = "done" if process.returncode == 0 else "failed"

    def send_login_code(self, code):
        process = self._login_process
        if process and process.poll() is None:
            process.stdin.write((code.strip() + "\n").encode("utf-8"))
            process.stdin.flush()

    def login_snapshot(self):
        text = "\n".join(self._login_lines[-30:])
        urls = URL_PATTERN.findall(text)
        return {"state": self._login_state, "engine": self._login_engine,
                "output": text, "url": urls[-1] if urls else None}
