# Changelog

## 1.1.10

- Extractive Antwort: Einleitungssätze wie „Willkommen zu unserem Artikel …“ aus Auszügen entfernt
- Doku: README/GUIDE/KONZEPT auf 1.1.x-Stand, Mermaid, Tests/`server_info`; kleine Tests `gaps`/`expand_queries`

## 1.1.9

- `deep_research`-Markdown: `#`-Titel vor dem ersten `###`, Leerzeile nach jeder `###`-Überschrift (Chat-Renderer)

## 1.1.8

- `server_info`: eigener Abschnitt **## Version** (Tabelle) vor **## MCP-Endpunkte**; H1 nur Produktname

## 1.1.7

- `server_info` / `list_sources`: Version als `#`-Überschrift, Parameter je Endpunkt als Markdown-Tabelle

## 1.1.6

- Neues Tool **`server_info`**: `RUNNING_VERSION` + Beschreibung aller Endpunkte (Diagnose nach Update)
- **`list_sources`**: beginnt mit demselben Version-/Tool-Block, danach Profile/SearXNG
- `launcher.py --check` verweist auf `localresearch_server_info` zum Abgleich der Chat-Version

## 1.1.5

- Quellenverzeichnis als Markdown (`##`, **je Quelle** Titel/URL/Meta auf eigenen Zeilen)
- `deep_research`: kein langer Datei-Hinweis vor dem Text (`LR_ANSWER_FILE_HINT=1` optional)
- Extractive Auszüge: Wikipedia-Fußnoten `[37]` aus dem Fließtext entfernt

## 1.1.4

- `deep_research`: kompakte Tool-Rückgabe (nur Markdown-Antwort + Quellenverzeichnis); `detail=true` für Auszüge
- Antwort zusätzlich in `LR_HOME/last_answer.md` (wenn AnythingLLM keinen Tool-Text zeigt)
- Neues Tool `get_research_answer` (gespeicherte Antwort nach fehlgeschlagenem Chat-Modell)
- GUIDE § 5.2.1: Gemma / Pseudo-Tool-Calls, Terminal-Fallback

## 1.1.3

- `deep_research`: fertiger Block `=== NUTZER_ANTWORT ===` (extractiv; mit `LR_LLM_ENABLED=1` optional LM Studio)
- System-Prompt/GUIDE: wörtlich kopieren statt selbst formulieren (AnythingLLM + schwaches Tool-Calling)

## 1.1.2

- `deep_research` / `research` (Text): fertiges **Quellenverzeichnis** am Ende der Tool-Antwort
- STATUS-Fußzeile und `system_prompt.md`: kein zweites Tool nach `deep_research`; Verzeichnis-Block wörtlich anfügen

## 1.1.1

- Tool `prepare_report` (Bericht Schritt 1), STATUS-Zeilen in Recherche-Antworten
- Schärfere Tool-Beschreibungen und `system_prompt.md` gegen Antworten ohne vorherige Recherche
- GUIDE § 5.5: klare AnythingLLM-Prompts mit Tool-Reihenfolge

## 1.1.0

- Quellenregister mit Session-Persistenz (`LR_HOME/sessions/`), stabile `[n]`-IDs über mehrere Tool-Aufrufe
- Chunking, BM25-Nachladen (`get_chunk`, `search_in_source`, `source_index`)
- `deep_research`, `verify_citations`, `finalize_report`, optional `summarize_source` / `export_markdown`
- Ranking über `config/source_quality.yml`, Lückenhinweise (`gaps`), Query-Expansion (`expand`)
- Sicherheit: Abruf-Limits pro Session/Domain, HTML-Kommentare entfernt, untrusted_content-Wrapper
- CLI: `launcher.py --sessions`, `--show` mit `--json` / `--session` / `--deep`

## 1.0.0

- Erstes Release: deterministische Recherche-Pipeline, SearXNG, PubMed, Profile, Launcher-Stub