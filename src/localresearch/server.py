"""MCP-Server über stdio — Schnittstelle zwischen AnythingLLM und der Recherche-Pipeline.

Start
-----
Wird nicht direkt von Nutzern gestartet, sondern vom ``launcher.py`` per ``execve``,
sobald ``LR_HOME/venv`` bereit ist. Läuft als Kindprozess von AnythingLLM.

MCP-SDK-Kompatibilität
----------------------
``mcp`` 1.x nutzt ``FastMCP``, 2.x ``MCPServer``. Import-Fallback vermeidet Pinning
auf eine Hauptversion; siehe ``tests/test_server_compat.py``.

Tools
-----
* ``research`` — Hauptpfad, ruft ``run_research`` auf.
* ``fetch_page`` — eine URL ohne Suchpipeline (gleiche Formatierung).
* ``list_sources`` — Profile + live SearXNG-Engineliste (nur lesend).
* ``sync_local_config`` — Vorlagen aus dem Projekt nach LR_HOME (nur bei expliziter Nutzeranweisung).

Tool-Docstrings sind Teil des Produkts: Sie steuern, wann lokale Modelle das Tool
aufrufen und wie sie PubMed/Profile nutzen sollen.

Prozess-Lebensdauer
-------------------
AnythingLLM beendet den Server beim Schließen der stdio-Pipe. Zusätzlich:
Signal SIGTERM/SIGHUP, Parent-Watcher und ``sx_runner`` verhindern hängende
SearXNG-Prozesse (siehe ``install_cleanup`` und ``sources/sx_runner.py``).
"""
import os
import signal
import threading
import time

try:
    from mcp.server.fastmcp import FastMCP as _ServerClass      # mcp 1.x
except ImportError:
    from mcp.server.mcpserver import MCPServer as _ServerClass  # mcp 2.x

from .research import run_research, list_sources_text
from .sources import searxng_adapter
from .sync_config import sync_local_config as do_sync_local_config

mcp = _ServerClass("localresearch")

@mcp.tool()
async def research(queries: list[str] | None = None, urls: list[str] | None = None, profile: str = "general",
                   engines: list[str] | None = None, categories: list[str] | None = None) -> str:
    """Aktuelle Recherche im Internet und in Wissensquellen. IMMER aufrufen, wenn die Frage
    aktuelle Ereignisse, Zahlen, Versionen, Studien, Leitlinien oder Fakten nach dem
    Wissensstichtag betrifft oder der Nutzer eine URL nennt. Liefert Textauszüge (bei langen Dokumenten die zur Anfrage
    passenden Absätze, Auslassungen mit […]) mit Quellen-URL und heutigem Datum. Die Antwort MUSS auf diesen Quellen beruhen.
    Regeln für die Antwort: Nenne zu jeder Quelle Art (Leitlinie, Review, Studie, Patienteninformation) und Jahr.
    Gibt es mehrere Fassungen derselben Leitlinie, nutze die neueste. Widersprechen sich Quellen (z. B. Zulassungsstatus
    eines Medikaments), weise darauf hin und nenne die jeweilige Quelle und Behörde.

    Args:
        queries: bis zu 3 kurze Suchanfragen (Stichwörter, keine Patientendaten oder Vertrauliches).
                 Für PubMed (Profile medizin, medical, science) möglichst ENGLISCHE Fachbegriffe verwenden,
                 z. B. "basal cell carcinoma treatment guideline".
        urls: bis zu 3 vollständige URLs, die direkt gelesen werden sollen.
        profile: Name eines Quellenprofils (z. B. general, wiki, medizin, medical, science, news, deutsch).
                 Mit list_sources abrufbar.
        engines: optional; ersetzt die SearXNG-Quellen des Profils durch diese Engines (nur geladene Engines).
        categories: optional; ersetzt die SearXNG-Quellen des Profils durch diese Kategorien.
    """
    return await run_research(queries or [], urls or [], profile, engines, categories)

@mcp.tool()
async def fetch_page(url: str) -> str:
    """Liest genau eine Webseite (HTML/Text/PDF) und liefert den bereinigten Text mit Quelle."""
    # Keine Suchanfrage → kein keyword-basierter excerpt; nur MAX_CHARS_PER_PAGE am Anfang.
    return await run_research([], [url])

@mcp.tool()
async def list_sources() -> str:
    """Listet verfügbare Quellenprofile sowie SearXNG-Kategorien und -Engines (nur lesend)."""
    return await list_sources_text()


@mcp.tool()
async def sync_local_config(
    confirm: bool = False,
    include_searxng_settings: bool = False,
    include_system_prompt: bool = True,
) -> str:
    """Aktualisiert die lokale LR_HOME-Konfiguration aus den mitgelieferten Projekt-Vorlagen.

    Standard: profiles.yml (und optional system_prompt.md nach LR_HOME). Vorhandene Dateien werden
    vor dem Überschreiben als profiles.yml.bak.<Zeitstempel> gesichert.

    NUR aufrufen, wenn der Nutzer das ausdrücklich wünscht (z. B. nach einem Server-Update mit neuen
    Profilen). Nicht proaktiv oder „zur Sicherheit“ ausführen — damit gehen eventuelle manuelle
    Anpassungen in profiles.yml verloren (Backups bleiben erhalten).

    Args:
        confirm: Muss True sein, sonst wird nichts geändert.
        include_searxng_settings: Wenn True, searxng/settings.yml aus der Vorlage (secret_key bleibt).
        include_system_prompt: Wenn True, system_prompt.md nach LR_HOME kopieren.
    """
    if not confirm:
        return (
            "Keine Änderung: confirm=False. Nur fortfahren, wenn der Nutzer die Vorlagen "
            "bewusst über seine LR_HOME-Dateien legen will — dann confirm=True setzen."
        )
    return do_sync_local_config(
        profiles=True,
        system_prompt=include_system_prompt,
        searxng_settings=include_searxng_settings,
        backup=True,
    )


def shutdown(*_):
    """Beendet SearXNG und diesen Prozess sofort (kein normales Python-Shutdown bei MCP)."""
    try:
        searxng_adapter.stop()
    finally:
        os._exit(0)

def _watch_parent(ppid: int, interval: float = 3.0):
    """AnythingLLM-Prozess verschwunden → aufräumen (zusätzlich zu sx_runner PPID-Watch)."""
    while True:
        time.sleep(interval)
        if os.getppid() != ppid:
            shutdown()

def install_cleanup():
    for sig in (signal.SIGTERM, signal.SIGHUP):
        try:
            signal.signal(sig, shutdown)
        except (ValueError, OSError):
            pass
    threading.Thread(target=_watch_parent, args=(os.getppid(),), daemon=True).start()

def main():
    install_cleanup()
    try:
        mcp.run(transport="stdio")
    finally:
        searxng_adapter.stop()

if __name__ == "__main__":
    main()