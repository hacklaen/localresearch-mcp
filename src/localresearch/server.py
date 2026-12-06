"""MCP-Server (stdio) für AnythingLLM. Wird vom launcher.py gestartet, sobald die Umgebung fertig ist.

Kompatibel mit dem MCP-Python-SDK 1.x (FastMCP) und 2.x (MCPServer, Modul mcp.server.mcpserver).
Aufräumen: SearXNG wird beendet, wenn dieser Server endet (Programmende, SIGTERM/SIGHUP oder Verlust des Elternprozesses
AnythingLLM); zusätzlich beendet sich SearXNG selbst, wenn dieser Server verschwindet (sx_runner.py)."""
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
                 Für PubMed (Profile medical, science, dermatologie) möglichst ENGLISCHE Fachbegriffe verwenden,
                 z. B. "basal cell carcinoma treatment guideline".
        urls: bis zu 3 vollständige URLs, die direkt gelesen werden sollen.
        profile: Name eines Quellenprofils (z. B. general, wiki, medical, science, dermatologie, news, deutsch).
                 Mit list_sources abrufbar.
        engines: optional; ersetzt die SearXNG-Quellen des Profils durch diese Engines (nur geladene Engines).
        categories: optional; ersetzt die SearXNG-Quellen des Profils durch diese Kategorien.
    """
    return await run_research(queries or [], urls or [], profile, engines, categories)

@mcp.tool()
async def fetch_page(url: str) -> str:
    """Liest genau eine Webseite (HTML/Text/PDF) und liefert den bereinigten Text mit Quelle."""
    return await run_research([], [url])

@mcp.tool()
async def list_sources() -> str:
    """Listet verfügbare Quellenprofile sowie SearXNG-Kategorien und -Engines (nur lesend)."""
    return await list_sources_text()


def shutdown(*_):
    """Beendet SearXNG und diesen Prozess sofort."""
    try:
        searxng_adapter.stop()
    finally:
        os._exit(0)

def _watch_parent(ppid: int, interval: float = 3.0):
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
