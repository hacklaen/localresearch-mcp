"""Zentrale Parameter und Pfade.

Konvention: Umgebungsvariablen ``LR_<NAME>`` überschreiben Zahlenwerte (siehe ``_i``).
Pfade trennen **Projekt** (``ROOT``, ``config/`` + optional ``config-local/``) von **LR_HOME**
(venv, SearXNG-Binary-Baum, Logs — keine Profile mehr).

In AnythingLLM werden ``env``-Einträge in der MCP-Server-JSON gesetzt — sie gelten nur
für den vom Launcher gestarteten Serverprozess, nicht für den Launcher selbst.
"""
import os
from pathlib import Path

def _i(name, default):
    return int(os.environ.get(f"LR_{name}", default))


def _f(name, default):
    return float(os.environ.get(f"LR_{name}", default))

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

CONFIG_DIR = ROOT / "config"
CONFIG_LOCAL_DIR = ROOT / "config-local"

PROFILES_DEFAULT = CONFIG_DIR / "profiles.yml"
PROFILES_LOCAL = CONFIG_LOCAL_DIR / "profiles.yml"
PROFILES_LEGACY = HOME / "profiles.yml"

SEARXNG_TEMPLATE = CONFIG_DIR / "searxng-settings.yml"
SEARXNG_TEMPLATE_LOCAL = CONFIG_LOCAL_DIR / "searxng-settings.yml"
SEARXNG_SECRET_FILE = CONFIG_LOCAL_DIR / "searxng-secret.txt"

SYSTEM_PROMPT_DEFAULT = CONFIG_DIR / "system_prompt.md"


def _prefer_local(local: Path, default: Path) -> Path:
    return local if local.is_file() else default


def profiles_effective_path() -> Path:
    """``config-local/profiles.yml`` hat Vorrang vor ``config/profiles.yml``."""
    return _prefer_local(PROFILES_LOCAL, PROFILES_DEFAULT)


def searxng_template_path() -> Path:
    return _prefer_local(SEARXNG_TEMPLATE_LOCAL, SEARXNG_TEMPLATE)


# Abwärtskompatibilität (Tests/Doku-Migration); nicht mehr für load_profiles.
PROFILES_USER = PROFILES_LEGACY

from .version import __version__

USER_AGENT = f"Mozilla/5.0 (compatible; localresearch-mcp/{__version__}; +local)"
NEWS_WORDS = ("news", "neues", "aktuell", "latest", "neueste", "heute")
NCBI_EMAIL = os.environ.get("LR_NCBI_EMAIL", "")

CHUNK_CHARS = _i("CHUNK_CHARS", 1400)
CHUNK_OVERLAP = _i("CHUNK_OVERLAP", 200)
SESSION_TTL_HOURS = _i("SESSION_TTL_HOURS", 24)
CACHE_TTL_HOURS = _i("CACHE_TTL_HOURS", 24)
MAX_FETCHES_PER_SESSION = _i("MAX_FETCHES_PER_SESSION", 80)
MAX_FETCHES_PER_DOMAIN = _i("MAX_FETCHES_PER_DOMAIN", 15)
MAX_EXPANDED_QUERIES = _i("MAX_EXPANDED_QUERIES", 6)

LLM_ENABLED = os.environ.get("LR_LLM_ENABLED", "0") == "1"
LLM_BASE_URL = os.environ.get("LR_LLM_BASE_URL", "http://127.0.0.1:1234/v1")
LLM_MODEL = os.environ.get("LR_LLM_MODEL", "local-model")
LLM_TIMEOUT = _i("LLM_TIMEOUT", 120)
# 1 = Dateipfad-Hinweis vor der Tool-Antwort (stört wörtliches Kopieren → Standard aus)
ANSWER_FILE_HINT = os.environ.get("LR_ANSWER_FILE_HINT", "0") == "1"

SOURCE_QUALITY_DEFAULT = CONFIG_DIR / "source_quality.yml"
SOURCE_QUALITY_LOCAL = CONFIG_LOCAL_DIR / "source_quality.yml"
