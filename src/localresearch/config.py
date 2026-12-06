"""Zentrale Parameter und Pfade.

Konvention: Umgebungsvariablen ``LR_<NAME>`` überschreiben Zahlenwerte (siehe ``_i``).
Pfade trennen **Projekt** (``ROOT``, Code + Vorlagen) von **LR_HOME** (venv, Daten, Logs).

In AnythingLLM werden ``env``-Einträge in der MCP-Server-JSON gesetzt — sie gelten nur
für den vom Launcher gestarteten Serverprozess, nicht für den Launcher selbst.
"""
import os
from pathlib import Path

def _i(name, default):
    return int(os.environ.get(f"LR_{name}", default))

ROOT = Path(__file__).resolve().parents[2]
HOME = Path(os.environ.get("LR_HOME") or Path.home() / "Library" / "Application Support" / "LocalResearch")

MAX_SEARCHES = _i("MAX_SEARCHES", 3)
MAX_URLS_TO_TRY = _i("MAX_URLS_TO_TRY", 10)
MAX_RESULTS_TARGET = _i("MAX_RESULTS_TARGET", 6)
MAX_URL_TRIGGERS = _i("MAX_URL_TRIGGERS", 3)
MAX_CHARS_PER_PAGE = _i("MAX_CHARS_PER_PAGE", 6000)
MAX_TOTAL_CHARS = _i("MAX_TOTAL_CHARS", 24000)
MAX_PDF_PAGES = _i("MAX_PDF_PAGES", 40)
FETCH_TIMEOUT = _i("FETCH_TIMEOUT", 10)
MAX_BYTES = _i("MAX_BYTES", 5 * 1024 * 1024)
MIN_TEXT_CHARS = _i("MIN_TEXT_CHARS", 200)
MAX_REDIRECTS = 5
CONCURRENCY = _i("CONCURRENCY", 8)
MAX_OVERRIDE_NAMES = 10

SEARXNG_PORT = _i("SEARXNG_PORT", 18888)
SEARXNG_URL = os.environ.get("LR_SEARXNG_URL", f"http://127.0.0.1:{SEARXNG_PORT}")
SEARXNG_AUTOSTART = os.environ.get("LR_SEARXNG_AUTOSTART", "1") == "1"
SEARXNG_BASE = HOME / "searxng"
SEARXNG_DIR = SEARXNG_BASE / "src"
SEARXNG_VENV = SEARXNG_BASE / "venv"
SEARXNG_SETTINGS = SEARXNG_BASE / "settings.yml"
SEARXNG_RUNTIME_SETTINGS = SEARXNG_BASE / "settings.runtime.yml"
SEARXNG_LOG = SEARXNG_BASE / "searxng.log"

PROFILES_USER = HOME / "profiles.yml"
PROFILES_DEFAULT = ROOT / "config" / "profiles.yml"

USER_AGENT = "Mozilla/5.0 (compatible; localresearch-mcp/0.3; +local)"
NEWS_WORDS = ("news", "neues", "aktuell", "latest", "neueste", "heute")
NCBI_EMAIL = os.environ.get("LR_NCBI_EMAIL", "")
