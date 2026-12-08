# localresearch-mcp

Lokaler **MCP-Server** (Python) für **AnythingLLM** + **LM Studio**: deterministische Web-/PubMed-Recherche über SearXNG (eigener Prozess), Wikipedia, WikiDoc und URL-Abruf. Liefert nummerierte Quellen `[n]`, Sessions, Markdown-Antworten und optionale Zitatprüfung.

**Aktuelle Version:** siehe `src/localresearch/version.py` und Tool `localresearch_server_info` (Abschnitt **Version**).

| Dokument | Inhalt |
|----------|--------|
| [docs/GUIDE.md](docs/GUIDE.md) | Installation, AnythingLLM, Chat-Recherche, Fehlersuche |
| [docs/KONZEPT.md](docs/KONZEPT.md) | Architektur, Datenfluss, SearXNG |
| [CHANGELOG.md](CHANGELOG.md) | Release-Historie |
| [config/system_prompt.md](config/system_prompt.md) | Workspace-System-Prompt (AnythingLLM) |

Lizenz: **AGPL-3.0** — siehe [LICENSE](LICENSE).

## Kurzüberblick (1.1.x)

```mermaid
flowchart LR
  U[Nutzer AnythingLLM] --> A[@agent / LLM]
  A -->|stdio MCP| MCP[localresearch]
  MCP --> SX[SearXNG]
  MCP --> API[Wikipedia / PubMed / URLs]
  MCP -->|optional| LM[LM Studio LR_LLM_*]
  MCP --> OUT[Markdown + last_answer.md]
  A --> U
```

| Baustein | Zweck |
|----------|--------|
| `deep_research` | Standard: eine Frage → Suche + Markdown-Antwort + Quellenverzeichnis |
| `server_info` / `list_sources` | Laufende **Version**, Tool-Katalog (+ Profile/Engines) |
| Sessions | `LR_HOME/sessions/`, stabile `[n]` über Tool-Aufrufe |
| `prepare_report` → `verify_citations` → `finalize_report` | Geprüfter Bericht |

## Installation ohne Terminal (macOS)

1. Python von [python.org/downloads/macos](https://www.python.org/downloads/macos/) installieren (3.11+, empfohlen 3.13).
2. Ordner `localresearch-mcp` entpacken.
3. AnythingLLM: **Agent Skills → MCP Servers → Edit MCP config** — Vorlage `config/anythingllm_mcp_servers.example.json`, Pfade zu `python3` und `launcher.py` anpassen.
4. MCP-Tools aktivieren, AnythingLLM neu starten, **Refresh**.
5. Test: `@agent Rufe localresearch_server_info auf und gib die Antwort wörtlich aus.`

Daten: `~/Library/Application Support/LocalResearch/` (`LR_HOME`) — `venv/`, `searxng/`, `sessions/`, `last_answer.md`, Logs.

Details: [GUIDE § 2–4](docs/GUIDE.md#2-schnellinstallation-macos-ohne-terminal).

## Terminal

```bash
python3 launcher.py --check      # Version, Pfade, Import, Prozesse
python3 launcher.py --show --deep "Ihre Frage" general
python3 launcher.py --sync-config
python3 -m pytest                # Tests (ohne test_cleanup auf Sandbox-CI optional)
```

## Version prüfen

| Methode | Erwartung |
|---------|-----------|
| `launcher.py --check` | `# localresearch-mcp x.y.z` |
| `localresearch_server_info` | Tabelle **Release (laufend)** = `x.y.z` |
| `src/localresearch/version.py` | Kanonische Versionsquelle beim Release |

Nach `git pull`: AnythingLLM **Cmd+Q**, MCP **Refresh**, `server_info` erneut aufrufen — sonst oft **alter** Prozess mit altem Code.

## Wichtige `LR_*`-Variablen (MCP-`env`)

Siehe [GUIDE § 8](docs/GUIDE.md#8-umgebungsvariablen-lr_) und `src/localresearch/config.py`. Auswahl:

- `LR_LLM_ENABLED=1` — LM Studio für flüssigere `deep_research`-Texte
- `LR_NCBI_EMAIL` — empfohlen für PubMed
- `LR_ANSWER_FILE_HINT=0` — kein Datei-Hinweis vor Tool-Text (Standard)

## Fehlersuche (kurz)

- Alte Version / falsches Verhalten → `server_info`, MCP-Pfad in JSON, `--stop alle`, Neustart.
- Keine MCP-Tools im Chat → Agent-Modus, Häkchen bei Skills, System-Prompt aus `config/system_prompt.md`.
- Gemma/Pseudo-Tool-Calls → [GUIDE § 5.2.1](docs/GUIDE.md#521-gemma--pseudo-tool-calls-nach-deep_research), anderes Agent-Modell oder `last_answer.md`.

Vollständig: [GUIDE § 11](docs/GUIDE.md#11-fehlersuche).