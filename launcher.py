#!/usr/bin/env python3
"""AnythingLLM-Einstiegspunkt — bewusst nur Python-Standardbibliothek (Paketversion: siehe src/localresearch/version.py).

Warum diese Datei existiert
---------------------------
AnythingLLM startet MCP-Server als **einen festen Shell-Befehl** ohne venv-Aktivierung.
Der Launcher muss daher ohne vorinstallierte Abhängigkeiten starten und trotzdem sofort
auf stdio antworten (sonst Timeout beim ersten Start).

Zwei Phasen
-----------
1. **MCP-Stub** (dieses Skript): Minimaler JSON-RPC (initialize, tools/list, tools/call).
   Jeder Tool-Aufruf liefert einen lesbaren Statustext aus status.json / install.log.
2. **Echter Server** (``localresearch.server`` im LR_HOME-venv): Wird per ``os.execve``
   gestartet, sobald venv + SearXNG fertig sind und der Importtest grün ist.

Datenordner LR_HOME (Standard: ~/Library/Application Support/LocalResearch)
-------------------------------------------------------------------------
  venv/          MCP-Server-Pakete (mcp, httpx, …)
  searxng/       SearXNG-Quelltext + eigenes venv + deployte settings.yml
  status.json    installing | ready | failed
  *.log          Diagnose ohne Terminal

Siehe auch: docs/KONZEPT.md (Architektur), docs/GUIDE.md (Installation).

Terminal-Optionen: --install, --status, --check, --selftest, --show, --sync-config, --stop [alle]
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import traceback
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
VERSION_FILE = PROJECT / "src" / "localresearch" / "version.py"


def pkg_version() -> str:
    try:
        m = re.search(r'__version__\s*=\s*["\']([^"\']+)', VERSION_FILE.read_text(encoding="utf-8"))
        return m.group(1) if m else "unknown"
    except OSError:
        return "unknown"
HOME = Path(os.environ.get("LR_HOME") or Path.home() / "Library" / "Application Support" / "LocalResearch")
VENV = HOME / "venv"
SX = HOME / "searxng"
SX_SRC, SX_VENV, SX_SETTINGS = SX / "src", SX / "venv", SX / "settings.yml"
STATUS, LOG, LOCK = HOME / "status.json", HOME / "install.log", HOME / "install.lock"
LAUNCHER_LOG, SERVER_LOG = HOME / "launcher.log", HOME / "server.log"
CORE_OK, SX_OK = HOME / "core.ok", SX / "sx.ok"

# Pip-Anforderungen des MCP-venv. Hash in core.ok → bei Änderung automatische Neuinstallation.
REQS = ["mcp>=1.2,<3", "httpx>=0.27", "trafilatura>=1.12", "pypdf>=4.0", "pyyaml>=6.0"]
SX_BUILD = ["pip", "setuptools", "wheel", "pyyaml", "msgspec", "typing-extensions", "pybind11"]
# Gepinnt auf master-Stand 2026-12-06; andere Version: LR_SEARXNG_TARBALL (danach searxng-Ordner löschen)
SX_URL = os.environ.get(
    "LR_SEARXNG_TARBALL",
    "https://github.com/searxng/searxng/archive/41017942909eb759cf3f0ed820d7b8001582ef0a.tar.gz",
)
MIN_PY = (3, 11)
IMPORT_CHECK = "import mcp, httpx, yaml, trafilatura, pypdf, localresearch.server"
SX_PATTERNS = ("sx_runner.py", "searx.webapp")
ALL_PATTERNS = SX_PATTERNS + ("localresearch.server",)


def vpy(venv):
    return venv / "bin" / "python"

def reqs_hash():
    return hashlib.sha256("\n".join(REQS).encode()).hexdigest()[:16]

def core_ready():
    return vpy(VENV).exists() and CORE_OK.exists() and CORE_OK.read_text().strip() == reqs_hash()

def sx_ready():
    return vpy(SX_VENV).exists() and SX_OK.exists() and SX_SETTINGS.exists()

def run_deploy_config(*extra_args: str) -> int:
    """SearXNG-Deploy und Profil-Validierung (venv + PYTHONPATH nötig)."""
    if not vpy(VENV).exists():
        return 1
    cmd = [str(vpy(VENV)), "-m", "localresearch.sync_config", *extra_args]
    return subprocess.run(cmd, env=server_env(), capture_output=True, text=True).returncode

def set_status(state, step="", detail=""):
    HOME.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(json.dumps({"state": state, "step": step, "detail": detail, "time": time.strftime("%Y-%m-%d %H:%M:%S")},
                                 ensure_ascii=False), encoding="utf-8")

def get_status():
    try:
        return json.loads(STATUS.read_text(encoding="utf-8"))
    except Exception:
        return {"state": "unknown", "step": "", "detail": ""}

def _append(path, msg):
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass

def log(msg):
    _append(LOG, msg)

def llog(msg):
    _append(LAUNCHER_LOG, msg)

def run(cmd, **kw):
    log("$ " + " ".join(str(c) for c in cmd))
    with open(LOG, "a", encoding="utf-8") as f:
        subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT, check=True, **kw)

def lock_alive():
    try:
        pid = int(LOCK.read_text().strip())
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def find_processes(patterns):
    """Liefert [(pid, Befehlszeile)] aller Prozesse, deren Befehlszeile ein Muster enthält (ohne uns selbst)."""
    out = subprocess.run(["/bin/ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout
    me = os.getpid()
    found = []
    for line in out.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit() and int(parts[0]) != me and any(p in parts[1] for p in patterns):
            if "launcher.py" in parts[1] and "--stop" in parts[1]:
                continue
            found.append((int(parts[0]), parts[1]))
    return found

def stop_processes(patterns):
    procs = find_processes(patterns)
    for pid, cmd in procs:
        print(f"Beende {pid}: {cmd[:110]}")
        try:
            os.kill(pid, 15)
        except OSError:
            pass
    time.sleep(1.5)
    left = find_processes(patterns)
    for pid, _ in left:
        try:
            os.kill(pid, 9)
        except OSError:
            pass
    print(f"{len(procs)} Prozess(e) beendet." if procs else "Keine passenden Prozesse gefunden.")
    return 0


def safe_extract_strip1(tar_path, dest):
    """SearXNG-Tarball entpacken: oberstes Verzeichnis entfernen, Symlinks/Traversal verweigern."""
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    with tarfile.open(tar_path) as tf:
        for m in tf.getmembers():
            parts = Path(m.name).parts[1:]
            if not parts or m.issym() or m.islnk() or m.isdev():
                continue
            target = (dest.joinpath(*parts)).resolve()
            if root not in target.parents and target != root:
                raise RuntimeError(f"Unsicherer Pfad im Archiv: {m.name}")
            if m.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif m.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                with tf.extractfile(m) as src, open(target, "wb") as out:
                    shutil.copyfileobj(src, out)
                os.chmod(target, 0o755 if m.mode & 0o111 else 0o644)


def server_env():
    return {**os.environ, "PYTHONPATH": str(PROJECT / "src"), "LR_HOME": str(HOME)}

def check_core_importable():
    """Startet das venv-Python kurz und importiert alle Module. Gibt (ok, Fehlertext) zurück."""
    try:
        p = subprocess.run([str(vpy(VENV)), "-c", IMPORT_CHECK], capture_output=True, text=True,
                           env=server_env(), timeout=90)
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"
    if p.returncode != 0:
        return False, (p.stderr or p.stdout or f"Rückgabecode {p.returncode}").strip()[-1500:]
    return True, ""


def install():
    """Idempotente Erstinstallation (Vordergrund). Hintergrund nutzt dieselbe Logik via --install."""
    HOME.mkdir(parents=True, exist_ok=True)
    if lock_alive():
        return 0
    LOCK.write_text(str(os.getpid()))
    try:
        log(f"Start der Installation mit {sys.executable} ({sys.version.split()[0]})")
        if sys.version_info < MIN_PY:
            raise RuntimeError(f"Python {MIN_PY[0]}.{MIN_PY[1]}+ nötig, gefunden {sys.version.split()[0]} (bitte python.org-Installer verwenden)")
        if not core_ready():
            set_status("installing", "Server-Umgebung", "Pakete werden installiert (einige Minuten)")
            if not vpy(VENV).exists():
                run([sys.executable, "-m", "venv", VENV])
            run([vpy(VENV), "-m", "pip", "install", "--disable-pip-version-check", "-q", "-U", "pip"])
            run([vpy(VENV), "-m", "pip", "install", "--disable-pip-version-check", "-q", *REQS])
            ok, err = check_core_importable()
            if not ok:
                raise RuntimeError("Server-Umgebung nicht importierbar: " + err)
            CORE_OK.write_text(reqs_hash())
        if not sx_ready():
            set_status("installing", "SearXNG", "SearXNG wird heruntergeladen und eingerichtet")
            if SX.exists():
                shutil.rmtree(SX)
            SX.mkdir(parents=True)
            tar = SX / "searxng.tar.gz"
            curl = "/usr/bin/curl" if Path("/usr/bin/curl").exists() else shutil.which("curl")
            if not curl:
                raise RuntimeError("curl nicht gefunden")
            run([curl, "-fL", "--retry", "3", "-o", tar, SX_URL])
            safe_extract_strip1(tar, SX_SRC)
            tar.unlink()
            run([sys.executable, "-m", "venv", SX_VENV])
            run([vpy(SX_VENV), "-m", "pip", "install", "--disable-pip-version-check", "-q", "-U", *SX_BUILD])
            req = SX_SRC / "requirements.txt"
            if req.exists():
                run([vpy(SX_VENV), "-m", "pip", "install", "--disable-pip-version-check", "-q", "--no-build-isolation", "-r", req])
            run([vpy(SX_VENV), "-m", "pip", "install", "--disable-pip-version-check", "-q", "--no-build-isolation", "-e", SX_SRC])
            if run_deploy_config("--no-backup") != 0:
                raise RuntimeError("SearXNG settings.yml konnte nicht aus config/ deployt werden (sync_config).")
            (SX / "sx.ok").write_text(time.strftime("%Y-%m-%d"))
            (SX / ".source").write_text(f"{SX_URL} {time.strftime('%Y-%m-%d')}\n")
        elif core_ready() and vpy(SX_VENV).exists():
            run_deploy_config()
        set_status("ready", "", "Alles installiert. In AnythingLLM unter Agent Skills auf 'Refresh' klicken.")
        log("Installation abgeschlossen.")
        return 0
    except Exception as e:
        log("FEHLER: " + repr(e))
        set_status("failed", get_status().get("step", ""), str(e)[-1500:])
        return 1
    finally:
        try:
            LOCK.unlink()
        except FileNotFoundError:
            pass


def start_background_install():
    if os.environ.get("LR_NO_INSTALL") == "1" or lock_alive():
        return
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--install"], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=os.environ.copy())


# ---------- MCP-Stub (JSON-RPC, zeilenweise über stdio) ----------
# Kein MCP-SDK: AnythingLLM spricht Newline-delimited JSON. Notifications ohne id ignorieren wir.
# Tool-Schemas entsprechen dem echten Server, damit clients die gleichen Namen sehen.
_STUB_SCHEMA = {"type": "object", "properties": {}}


def _stub_tool(name: str, desc: str) -> dict:
    return {"name": name, "description": desc + " (Einrichtung läuft noch).", "inputSchema": _STUB_SCHEMA}


TOOLS = [
    _stub_tool("server_info", "Laufende Version + Tool-Katalog"),
    _stub_tool("list_sources", "Version, Tools, Profile, Engines"),
    _stub_tool("research", "Recherche"),
    _stub_tool("deep_research", "Recherche in einem Schritt"),
    _stub_tool("get_research_answer", "Gespeicherte Chat-Antwort"),
    _stub_tool("prepare_report", "Bericht Schritt 1 Recherche"),
    _stub_tool("fetch_page", "URL lesen"),
    _stub_tool("get_chunk", "Quellen-Chunk"),
    _stub_tool("search_in_source", "In Quelle suchen"),
    _stub_tool("source_index", "Quellenindex"),
    _stub_tool("verify_citations", "Zitate prüfen"),
    _stub_tool("finalize_report", "Bericht abschließen"),
    _stub_tool("summarize_source", "Quelle zusammenfassen"),
    _stub_tool("export_markdown", "Markdown exportieren"),
    {"name": "sync_local_config", "description": "LR_HOME deployen (Einrichtung läuft noch).",
     "inputSchema": {"type": "object", "properties": {"confirm": {"type": "boolean"}}, "required": ["confirm"]}},
]

EXTRA = {"text": ""}

def status_text():
    if EXTRA["text"]:
        return EXTRA["text"]
    s = get_status()
    if s["state"] == "installing":
        return (f"Die Einrichtung des Recherche-Servers läuft noch (Schritt: {s['step']}). Das dauert beim ersten Mal einige Minuten. "
                "Bitte später erneut versuchen oder in AnythingLLM unter Agent Skills auf 'Refresh' klicken. Fortschritt: " + str(LOG))
    if s["state"] == "failed":
        return f"Die Einrichtung ist fehlgeschlagen: {s['detail']}. Details in der Logdatei: {LOG}. Ein Neustart des Servers versucht es erneut."
    if s["state"] == "ready":
        return "Die Einrichtung ist abgeschlossen. Bitte in AnythingLLM unter Agent Skills auf 'Refresh' klicken (oder AnythingLLM neu starten)."
    return f"Einrichtung wird gestartet. Details: {LOG}"

def stub_server():
    """Blockiert auf stdin bis AnythingLLM die Pipe schließt; ersetzt den echten Server in der Einrichtungsphase."""
    def send(obj):
        sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        mid, method = msg.get("id"), msg.get("method")
        if mid is None:
            continue
        if method == "initialize":
            ver = (msg.get("params") or {}).get("protocolVersion", "2024-11-05")
            send({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": ver, "capabilities": {"tools": {}},
                  "serverInfo": {"name": "localresearch-setup", "version": pkg_version()}}})
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            send({"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": status_text()}], "isError": False}})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        else:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Methode nicht unterstützt: {method}"}})


def clear_stale_failure():
    """Ein früherer Fehler 'Server-Umgebung' ist erledigt, sobald der Importtest besteht."""
    s = get_status()
    if s.get("state") == "failed" and s.get("step") == "Server-Umgebung" and not lock_alive():
        set_status("ready", "", "Server-Umgebung in Ordnung (früherer Fehler behoben).")


def main():
    """Normalfall ohne CLI-Args: Stub oder execve in localresearch.server."""
    args = sys.argv[1:]
    if "--install" in args:
        return install()
    if "--status" in args:
        print(json.dumps(get_status(), ensure_ascii=False, indent=2))
        return 0
    if "--stop" in args:
        return stop_processes(ALL_PATTERNS if "alle" in args else SX_PATTERNS)
    if "--check" in args:
        print(f"# localresearch-mcp {pkg_version()}  (Launcher-Check)")
        print("Im Chat: localresearch_server_info — H1-Version muss übereinstimmen.")
        print(f"Projekt (PYTHONPATH): {PROJECT / 'src'}")
        print(f"launcher.py: {Path(__file__).resolve()}")
        print(f"Launcher-Python: {sys.executable} {sys.version.split()[0]}\nDatenordner: {HOME}")
        print(f"core_ready={core_ready()} sx_ready={sx_ready()}")
        if vpy(VENV).exists():
            ok, err = check_core_importable()
            print("Import-Test:", "OK" if ok else "FEHLER\n" + err)
            p = subprocess.run(
                [str(vpy(VENV)), "-c", "from localresearch.tool_manifest import MCP_TOOL_NAMES; print('MCP-Tools:', len(MCP_TOOL_NAMES), '→', ', '.join('localresearch_'+t for t in MCP_TOOL_NAMES))"],
                env=server_env(),
                capture_output=True,
                text=True,
                timeout=30,
            )
            if p.returncode == 0:
                print(p.stdout.strip())
            else:
                print("MCP-Tool-Liste: nicht abrufbar (alter Code?)")
        procs = find_processes(ALL_PATTERNS)
        print("Laufende Prozesse:", "keine" if not procs else "")
        for pid, cmd in procs:
            print(f"  {pid}: {cmd[:110]}")
        return 0
    if "--selftest" in args:
        return subprocess.call([str(vpy(VENV)), "-W", "ignore", str(PROJECT / "scripts" / "smoke_test.py"), *(args[1:] or ["all"])], env=server_env())
    if "--sessions" in args:
        py = str(vpy(VENV)) if vpy(VENV).exists() else sys.executable
        if "clean" in args:
            code = "from localresearch.sessions import cleanup_sessions; print('removed', cleanup_sessions())"
        else:
            code = "from localresearch.sessions import list_sessions; import json; print(json.dumps(list_sessions(), indent=2, ensure_ascii=False))"
        return subprocess.call([py, "-c", code], env=server_env())
    if "--show" in args:
        rest = args[args.index("--show") + 1:]
        return subprocess.call([str(vpy(VENV)), "-W", "ignore", str(PROJECT / "scripts" / "show.py"), *rest], env=server_env())
    if "--sync-config" in args:
        idx = args.index("--sync-config")
        allowed = {"--searxng-settings", "--no-backup", "--no-system-prompt"}
        sync_args = [a for a in args[idx + 1 :] if a in allowed]
        py = str(vpy(VENV)) if vpy(VENV).exists() else sys.executable
        return subprocess.call([py, "-m", "localresearch.sync_config", *sync_args], env=server_env())

    llog(f"Start: {sys.executable} {sys.version.split()[0]}, Projekt {PROJECT}")
    if not (core_ready() and sx_ready()):
        start_background_install()
    if core_ready():
        ok, err = check_core_importable()
        if ok:
            clear_stale_failure()
            llog("Starte echten Server")
            fd = os.open(str(SERVER_LOG), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
            os.dup2(fd, 2)
            py = str(vpy(VENV))
            os.execve(py, [py, "-m", "localresearch.server"], server_env())
        llog("Import-Test fehlgeschlagen: " + err)
        EXTRA["text"] = (f"Die Server-Umgebung ist installiert, lässt sich aber nicht starten: {err[-600:]} "
                         f"Details: {LAUNCHER_LOG}. Abhilfe: Ordner {VENV} löschen und AnythingLLM neu starten (Neuinstallation).")
        if not lock_alive():
            set_status("failed", "Server-Umgebung", err[-1500:])
    stub_server()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        tb = traceback.format_exc()
        llog("ABSTURZ:\n" + tb)
        EXTRA["text"] = f"Der Launcher ist abgestürzt: {tb[-800:]} Details: {LAUNCHER_LOG}"
        try:
            stub_server()
        except BaseException:
            pass
        sys.exit(1)
