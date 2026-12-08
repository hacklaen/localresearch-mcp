"""Öffentliche MCP-Tool-Namen, Beschreibungen und Parameter (AnythingLLM: localresearch_<name>)."""
from __future__ import annotations

from dataclasses import dataclass, field

# Zeilen: (name, typ, pflicht_ja_nein, beschreibung)
ParamRow = tuple[str, str, str, str]


@dataclass
class ToolSpec:
    description: str
    params: list[ParamRow] = field(default_factory=list)


MCP_TOOL_NAMES = (
    "server_info",
    "list_sources",
    "deep_research",
    "get_research_answer",
    "research",
    "prepare_report",
    "fetch_page",
    "get_chunk",
    "search_in_source",
    "source_index",
    "verify_citations",
    "finalize_report",
    "summarize_source",
    "export_markdown",
    "sync_local_config",
)

_NONE = [("—", "—", "—", "keine Parameter")]

MCP_TOOL_SPECS: dict[str, ToolSpec] = {
    "server_info": ToolSpec(
        "Version des laufenden Servers und Katalog aller Endpunkte (bei Versionszweifel zuerst aufrufen).",
        _NONE,
    ),
    "list_sources": ToolSpec(
        "Wie server_info, zusätzlich Profile, PubMed-Hinweis und aktive SearXNG-Engines.",
        _NONE,
    ),
    "deep_research": ToolSpec(
        "Recherche in einem Schritt: Markdown-Antwort mit [n] und ## Quellenverzeichnis; Backup last_answer.md.",
        [
            ("question", "string", "ja", "Nutzerfrage / Thema"),
            ("profile", "string", "nein", "general, wiki, medizin, news, … (Standard: general)"),
            ("max_sources", "integer", "nein", "Zielanzahl Quellen, 1–12 (Standard: 8)"),
            ("session_id", "string", "nein", "Bestehende Session fortsetzen"),
            ("new_session", "boolean", "nein", "Neue Session erzwingen"),
            ("detail", "boolean", "nein", "true = zusätzlich Quellenauszüge im Tool-Text"),
        ],
    ),
    "get_research_answer": ToolSpec(
        "Gespeicherte Markdown-Antwort nach deep_research — wörtlich ausgeben.",
        [
            ("session_id", "string", "nein", "Leer = letzte aktive Session"),
        ],
    ),
    "research": ToolSpec(
        "Recherche mit expliziten queries/urls und Engine-Steuerung.",
        [
            ("queries", "string[]", "nein", "Suchanfragen"),
            ("urls", "string[]", "nein", "Direkt abzurufende URLs"),
            ("profile", "string", "nein", "Profilname (Standard: general)"),
            ("engines", "string[]", "nein", "SearXNG-Engine-Namen"),
            ("categories", "string[]", "nein", "SearXNG-Kategorien"),
            ("session_id", "string", "nein", "Session-ID"),
            ("new_session", "boolean", "nein", "Neue Session"),
            ("question", "string", "nein", "Originalfrage für Kontext"),
            ("output", "string", "nein", "text oder json"),
            ("expand", "boolean", "nein", "Query-Expansion"),
        ],
    ),
    "prepare_report": ToolSpec(
        "Bericht-Weg Schritt 1/4 — immer neue Session, Pflichtfolge verify → finalize.",
        [
            ("question", "string", "ja", "Berichtsthema"),
            ("profile", "string", "nein", "Standard: general"),
            ("max_sources", "integer", "nein", "Standard: 8"),
        ],
    ),
    "fetch_page": ToolSpec(
        "Eine URL laden und als Quelle [n] registrieren.",
        [
            ("url", "string", "ja", "HTTP(S)-URL"),
            ("session_id", "string", "nein", "Session-ID"),
            ("new_session", "boolean", "nein", "Neue Session"),
            ("offset", "integer", "nein", "Fortsetzung langer Seiten"),
            ("max_chars", "integer", "nein", "Zeichenlimit dieses Abrufs"),
        ],
    ),
    "get_chunk": ToolSpec(
        "Einzelnen Chunk einer Quelle nachladen.",
        [
            ("session_id", "string", "ja", "Aus SESSION:-Zeile"),
            ("source_id", "integer", "ja", "Quellen-[n]"),
            ("chunk", "integer", "ja", "Chunk-Nummer"),
        ],
    ),
    "search_in_source": ToolSpec(
        "BM25-Suche innerhalb einer geladenen Quelle.",
        [
            ("session_id", "string", "ja", "Session-ID"),
            ("source_id", "integer", "ja", "Quellen-[n]"),
            ("query", "string", "ja", "Suchbegriffe"),
            ("top_k", "integer", "nein", "Trefferanzahl (Standard: 3)"),
        ],
    ),
    "source_index": ToolSpec(
        "Alle [n] der Session ohne Volltext.",
        [("session_id", "string", "nein", "Leer = letzte Session")],
    ),
    "verify_citations": ToolSpec(
        "Bericht-Weg Schritt 3 — Zitate prüfen.",
        [
            ("session_id", "string", "ja", "Session-ID"),
            ("report_text", "string", "ja", "Bericht mit [n]"),
        ],
    ),
    "finalize_report": ToolSpec(
        "Bericht-Weg Schritt 4 — Bericht + Quellenverzeichnis.",
        [
            ("session_id", "string", "ja", "Session-ID"),
            ("report_text", "string", "ja", "Gleicher Bericht wie verify"),
            ("prune", "boolean", "nein", "Nur zitierte Quellen im Verzeichnis"),
        ],
    ),
    "summarize_source": ToolSpec(
        "Faktenliste zu einer Quelle (LR_LLM_ENABLED=1, LM Studio).",
        [
            ("session_id", "string", "ja", "Session-ID"),
            ("source_id", "integer", "ja", "Quellen-[n]"),
            ("question", "string", "ja", "Fokus der Extraktion"),
        ],
    ),
    "export_markdown": ToolSpec(
        "Session nach LR_HOME/reports/ exportieren.",
        [("session_id", "string", "ja", "Session-ID")],
    ),
    "sync_local_config": ToolSpec(
        "config/ nach LR_HOME deployen — nur mit confirm=true.",
        [
            ("confirm", "boolean", "ja", "Muss true sein für Deploy"),
            ("include_searxng_settings", "boolean", "nein", "SearXNG-Settings mit deployen"),
        ],
    ),
}