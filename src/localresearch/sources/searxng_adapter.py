"""SearXNG-Integration ausschließlich über HTTP (kein ``import searx``).

Warum Subprozess
----------------
SearXNG ist AGPL, hat ein eigenes venv unter ``LR_HOME/searxng`` und eine instabile
„als Bibliothek importieren“-Story. Stabil bleibt nur die JSON-API.

``ensure_running``
------------------
* Prüft mit ``/search?format=json``, ob auf dem Port **echtes** SearXNG läuft.
* Schreibt ``settings.runtime.yml`` (Port/bind) ohne die Nutzer-``settings.yml`` zu ändern.
* ``LAST_ERROR`` wird in Tool-Hinweisen an das Modell weitergereicht.

``_log_handle`` wird in ``stop()`` geschlossen, damit der SearXNG-Subprozess keine offene
Log-Datei zurücklässt.
"""
import asyncio
import atexit
import os
import socket
import subprocess
from pathlib import Path
from urllib.parse import urlparse

import httpx
import yaml

from .. import config
from ..models import Doc

RUNNER = Path(__file__).resolve().parent / "sx_runner.py"
_proc: subprocess.Popen | None = None
_log_handle = None
_lock = asyncio.Lock()
LAST_ERROR = {"text": ""}


def _host_port() -> tuple[str, int]:
    u = urlparse(config.SEARXNG_URL)
    return u.hostname or "127.0.0.1", u.port or (443 if u.scheme == "https" else 80)

def port_in_use() -> bool:
    host, port = _host_port()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex((host, port)) == 0

def log_tail(n: int = 600) -> str:
    try:
        return config.SEARXNG_LOG.read_text(encoding="utf-8", errors="replace")[-n:].strip()
    except Exception:
        return ""

def stop() -> None:
    """Beendet den von uns gestarteten SearXNG-Prozess (wird bei Programmende und bei Signalen aufgerufen)."""
    global _proc, _log_handle
    p, _proc = _proc, None
    if p is not None and p.poll() is None:
        try:
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        except Exception:
            pass
    if _log_handle is not None:
        try:
            _log_handle.close()
        except Exception:
            pass
        _log_handle = None

atexit.register(stop)

async def _alive(client: httpx.AsyncClient) -> bool:
    """True nur, wenn dort wirklich SearXNG antwortet (gültiges JSON mit 'results')."""
    try:
        r = await client.get(f"{config.SEARXNG_URL}/search", params={"q": "test", "format": "json"}, timeout=8)
        if r.status_code != 200:
            return False
        data = r.json()
        return isinstance(data, dict) and "results" in data
    except Exception:
        return False

def write_runtime_settings() -> str:
    """Schreibt eine Kopie der settings.yml mit dem konfigurierten Port (die Nutzerdatei bleibt unverändert)."""
    data = yaml.safe_load(config.SEARXNG_SETTINGS.read_text(encoding="utf-8")) or {}
    server = data.setdefault("server", {})
    server["port"] = _host_port()[1]
    server["bind_address"] = "127.0.0.1"
    config.SEARXNG_RUNTIME_SETTINGS.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return str(config.SEARXNG_RUNTIME_SETTINGS)

async def ensure_running(client: httpx.AsyncClient) -> bool:
    global _proc, _log_handle
    async with _lock:
        LAST_ERROR["text"] = ""
        if await _alive(client):
            return True
        if not config.SEARXNG_AUTOSTART:
            LAST_ERROR["text"] = "Autostart abgeschaltet (LR_SEARXNG_AUTOSTART=0) und SearXNG nicht erreichbar."
            return False
        py = config.SEARXNG_VENV / "bin" / "python"
        if not py.exists() or not config.SEARXNG_SETTINGS.exists() or not (config.SEARXNG_BASE / "sx.ok").exists():
            LAST_ERROR["text"] = "SearXNG ist nicht installiert (Installation läuft noch oder ist fehlgeschlagen; siehe status.json/install.log)."
            return False
        if port_in_use() and (_proc is None or _proc.poll() is not None):
            host, port = _host_port()
            LAST_ERROR["text"] = (f"Port {port} auf {host} ist von einem anderen Programm belegt (keine SearXNG-Antwort). "
                                  f"Anderen Port wählen: Umgebungsvariable LR_SEARXNG_PORT.")
            return False
        env = {**os.environ, "SEARXNG_SETTINGS_PATH": write_runtime_settings()}
        _log_handle = open(config.SEARXNG_LOG, "ab")
        _proc = subprocess.Popen([str(py), str(RUNNER), str(os.getpid())], cwd=str(config.SEARXNG_DIR),
                                 env=env, stdout=_log_handle, stderr=_log_handle, stdin=subprocess.DEVNULL)
        for _ in range(40):
            await asyncio.sleep(1)
            if _proc.poll() is not None:
                LAST_ERROR["text"] = f"SearXNG beendete sich sofort (Code {_proc.returncode}). Log: {log_tail()}"
                return False
            if await _alive(client):
                return True
        LAST_ERROR["text"] = f"SearXNG antwortet nach 40 s nicht. Log: {log_tail()}"
        return False

async def fetch_available(client: httpx.AsyncClient) -> dict | None:
    """Liest über SearXNGs /config die geladenen Engines und Kategorien. None, wenn nicht verfügbar."""
    if not await ensure_running(client):
        return None
    try:
        r = await client.get(f"{config.SEARXNG_URL}/config", timeout=10)
        r.raise_for_status()
        cfg = r.json()
        engines = {e["name"]: e for e in cfg.get("engines", []) if e.get("name")}
        cats = set(cfg.get("categories", [])) or {c for e in engines.values() for c in e.get("categories", [])}
        return {"engines": engines, "categories": cats}
    except Exception as e:
        LAST_ERROR["text"] = f"/config nicht lesbar: {type(e).__name__}"
        return None

class SearXNG:
    name = "searxng"

    def __init__(self, categories: list[str] | None = None, engines: list[str] | None = None, lang: str = "all"):
        self.categories = categories or ([] if engines else ["general"])
        self.engines = engines or []
        self.lang = lang
        label = ",".join(self.engines) or ",".join(self.categories)
        self.name = f"searxng[{label}]"

    async def search(self, client: httpx.AsyncClient, query: str, *, recent: bool = False, limit: int = 10,
                     warnings: list[str] | None = None) -> list[Doc]:
        if not await ensure_running(client):
            raise RuntimeError("SearXNG nicht verfügbar: " + (LAST_ERROR["text"] or "unbekannte Ursache"))
        params = {"q": query, "format": "json", "language": self.lang}
        if self.engines:
            params["engines"] = ",".join(self.engines)
        if self.categories:
            params["categories"] = ",".join(self.categories)
        if recent:
            params["time_range"] = "month"
        r = await client.get(f"{config.SEARXNG_URL}/search", params=params, timeout=20)
        r.raise_for_status()
        out = []
        for it in r.json().get("results", [])[:limit * 2]:
            if it.get("url"):
                out.append(Doc(title=it.get("title", ""), url=it["url"], snippet=it.get("content", ""), source="searxng"))
        return out
