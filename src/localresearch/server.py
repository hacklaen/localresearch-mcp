"""MCP-Server über stdio — Schnittstelle zwischen AnythingLLM und der Recherche-Pipeline."""
import os
import signal
import threading
import time

try:
    from mcp.server.fastmcp import FastMCP as _ServerClass  # mcp 1.x
except ImportError:
    from mcp.server.mcpserver import MCPServer as _ServerClass  # mcp 2.x

from .citations import finalize_report as _finalize_report
from .citations import verify_citations as _verify_citations
from .llm_client import export_markdown as _export_md
from .llm_client import summarize_source as _summarize_source
from .research import (
    list_sources_text,
    run_deep_research,
    run_fetch_page,
    run_get_chunk,
    run_get_research_answer,
    run_prepare_report,
    run_research,
    run_search_in_source,
    run_source_index,
)
from .sessions import load_session, resolve_session, session_footer
from .sources import searxng_adapter
from .server_info import server_info_text
from .sync_config import deploy_config
from .version import __version__

import httpx

mcp = _ServerClass("localresearch", version=__version__)


@mcp.tool()
async def research(
    queries: list[str] | None = None,
    urls: list[str] | None = None,
    profile: str = "general",
    engines: list[str] | None = None,
    categories: list[str] | None = None,
    session_id: str | None = None,
    new_session: bool = False,
    question: str = "",
    output: str = "text",
    expand: bool = False,
) -> str:
    """Pflicht-Tool für Fakten, die nicht nur aus dem Modellgewicht kommen dürfen.

    Vor jeder sachlichen Antwort zu aktuellen Themen, Städten, Medizin, Zahlen oder URLs aufrufen.
    Liefert nummerierte Quellen [n] und STATUS: QUELLEN_GELADEN.
    Parameter question = Originalfrage des Nutzers. Niemals dem Nutzer antworten, dass „in den Quellen nichts
    steht“, ohne vorher research/deep_research/prepare_report aufgerufen zu haben (Tool-Text mit SESSION:)."""
    return await run_research(
        queries or [],
        urls or [],
        profile,
        engines,
        categories,
        session_id=session_id,
        new_session=new_session,
        question=question,
        output=output if output in ("text", "json") else "text",
        expand=expand,
    )


@mcp.tool()
async def fetch_page(
    url: str,
    session_id: str | None = None,
    new_session: bool = False,
    offset: int = 0,
    max_chars: int | None = None,
) -> str:
    """Eine URL lesen und im Quellenregister führen. offset/max_chars für Fortsetzung langer Seiten."""
    return await run_fetch_page(url, session_id=session_id, new_session=new_session, offset=offset, max_chars=max_chars)


@mcp.tool()
async def get_chunk(session_id: str, source_id: int, chunk: int) -> str:
    """Einzelnen Textabschnitt einer Quelle nachladen — NUR wenn research trunc:true oder […] meldet."""
    return await run_get_chunk(session_id, source_id, chunk)


@mcp.tool()
async def search_in_source(session_id: str, source_id: int, query: str, top_k: int = 3) -> str:
    """BM25-Suche innerhalb einer Quelle — bei Detailfragen zu einer bereits geladenen [n]."""
    return await run_search_in_source(session_id, source_id, query, top_k=top_k)


@mcp.tool()
async def source_index(session_id: str | None = None) -> str:
    """Kompakte Liste aller Quellen-IDs ohne Volltext — vor gezieltem Nachladen."""
    return await run_source_index(session_id)


@mcp.tool()
async def verify_citations(session_id: str, report_text: str) -> str:
    """SCHRITT 3 im Bericht-Weg. Nur nach prepare_report oder deep_research in derselben session_id.

    Verboten als erstes Tool. Wenn noch kein Tool-Text mit STATUS: QUELLEN_GELADEN vorliegt: zuerst prepare_report."""
    try:
        session = resolve_session(session_id)
    except ValueError as e:
        return f"FEHLER: {e}"
    result = _verify_citations(session, report_text)
    return session_footer(session, "Bei ok:false Bericht korrigieren, sonst finalize_report.") + "\n\n" + result["text"]


@mcp.tool()
async def finalize_report(session_id: str, report_text: str, prune: bool = False) -> str:
    """SCHRITT 4 im Bericht-Weg. Nur nach verify_citations mit ok:true (oder korrigiertem Bericht).

    Den zurückgegebenen Text ab der Zeile nach SESSION:/STATUS unverändert als einzige Nutzer-Antwort senden."""
    try:
        session = resolve_session(session_id)
    except ValueError as e:
        return f"FEHLER: {e}"
    text = _finalize_report(session, report_text, prune=prune)
    return session_footer(session, "Fertig — Text an Nutzer senden.") + "\n\n" + text


@mcp.tool()
async def deep_research(
    question: str,
    profile: str = "general",
    max_sources: int = 8,
    session_id: str | None = None,
    new_session: bool = False,
    detail: bool = False,
) -> str:
    """Recherche + fertige Chat-Antwort (Markdown mit [n] und Quellenverzeichnis).

    Rückgabe ist die vollständige Nutzerantwort — wörtlich im Chat ausgeben, kein zweites Tool.
    detail=true: zusätzlich Quellenauszüge (für Nacharbeit). Bei erneutem Fehlschlag: get_research_answer."""
    return await run_deep_research(
        question,
        profile,
        max_sources,
        session_id=session_id,
        new_session=new_session,
        detail=detail,
    )


@mcp.tool()
async def get_research_answer(session_id: str | None = None) -> str:
    """Letzte fertige Antwort nach deep_research (gleiche Session). Wörtlich an den Nutzer senden.

    Nutzen, wenn deep_research schon erfolgreich war, das Chat-Modell aber keinen Text geliefert hat."""
    return await run_get_research_answer(session_id)


@mcp.tool()
async def prepare_report(
    question: str,
    profile: str = "general",
    max_sources: int = 8,
) -> str:
    """SCHRITT 1 von 4 — Bericht mit Quellenprüfung (AnythingLLM).

    Bei Nutzerwünschen wie „ausführlicher Bericht“, „verify_citations“, „finalize_report“, „jede Tatsache [n]“:
    IMMER zuerst dieses Tool aufrufen (nicht verify_citations/finalize_report).
    Liefert SESSION:, STATUS: QUELLEN_GELADEN und nummerierte Auszüge; die Fußzeile listet Schritte 2–4."""
    return await run_prepare_report(question, profile, max_sources)


@mcp.tool()
async def summarize_source(session_id: str, source_id: int, question: str) -> str:
    """Optional (LR_LLM_ENABLED=1): Faktenliste via LM Studio — nur bei Bedarf für lange Quellen."""
    try:
        session = resolve_session(session_id)
    except ValueError as e:
        return f"FEHLER: {e}"
    async with httpx.AsyncClient(headers={"User-Agent": "localresearch"}) as client:
        return await _summarize_source(session, source_id, question, client)


@mcp.tool()
async def export_markdown(session_id: str) -> str:
    """Speichert Session-Quellen nach LR_HOME/reports/ (Archiv)."""
    session = load_session(session_id)
    if not session:
        return f"FEHLER: Session {session_id} nicht gefunden."
    return _export_md(session)


@mcp.tool()
async def server_info() -> str:
    """Laufende Server-Version (RUNNING_VERSION) und Beschreibung aller MCP-Endpunkte.

    Bei Versionszweifel oder nach Update: zuerst aufrufen; erste Zeile muss zur erwarteten Version passen.
    Ausgabe wörtlich an den Nutzer oder selbst prüfen."""
    return await server_info_text()


@mcp.tool()
async def list_sources() -> str:
    """Wie server_info, plus Profile und aktive SearXNG-Engines.

    Bei Bitte um Profile/Engines/Version: Tool aufrufen und Rückgabe wörtlich ausgeben."""
    return await list_sources_text()


@mcp.tool()
async def sync_local_config(
    confirm: bool = False,
    include_searxng_settings: bool = True,
) -> str:
    """Deployt SearXNG-Settings nach LR_HOME. NUR bei expliziter Nutzeranweisung."""
    if not confirm:
        return (
            "Keine Änderung: confirm=False. Nur fortfahren, wenn der Nutzer nach einem Update "
            "Laufzeit-Konsistenz will — dann confirm=True setzen."
        )
    return deploy_config(searxng=include_searxng_settings, validate=True, backup=True)


def shutdown(*_):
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