# Dokumentation localresearch-mcp

| Dokument | Inhalt |
|----------|--------|
| [GUIDE.md](GUIDE.md) | Installation, AnythingLLM, `deep_research`, Fehlersuche, `LR_*` |
| [KONZEPT.md](KONZEPT.md) | Architektur, Datenfluss, SearXNG, Sessions |
| [../README.md](../README.md) | Schnellstart |
| [../CHANGELOG.md](../CHANGELOG.md) | Releases |
| [../config/system_prompt.md](../config/system_prompt.md) | Workspace-System-Prompt |
| [searxng-engines-reference.md](searxng-engines-reference.md) | SearXNG-Engine-Namen |
| [../PLAN.md](../PLAN.md) | Historischer Projektplan (nicht Versionsstand) |

## Empfohlene Lesereihenfolge

1. [README](../README.md) → [GUIDE § 3–5](GUIDE.md#3-anythingllm-einrichten)
2. [KONZEPT § 2–4](KONZEPT.md#2-grundidee-deterministische-pipeline)
3. Code: `launcher.py` → `src/localresearch/server.py` → `research.py` → `user_answer.py`

## Tests & Abdeckung

```bash
python3 -m pip install -e ".[dev]"   # pytest, pytest-cov
python3 -m pytest                    # Unit-Tests (93+)
python3 -m pytest --cov=localresearch --cov-report=term-missing --ignore=tests/test_cleanup.py
```

| Bereich | Tests (Auswahl) |
|---------|-----------------|
| Sessions, Chunks, Zitate | `test_sessions.py`, `test_chunks_citations.py` |
| `user_answer`, Markdown | `test_user_answer.py` |
| `server_info`, MCP-Import | `test_server_info.py`, `test_server_compat.py` |
| Pipeline, Profile, Sources | `test_pipeline.py`, `test_profiles.py`, `test_pubmed.py`, … |
| Launcher-Stub | `test_launcher.py` |
| Prozess-Cleanup | `test_cleanup.py` (lokal, nicht Sandbox) |

Vollständige Integration von `research.py` / Live-SearXNG: `launcher.py --selftest`, `scripts/smoke_test.py`, `launcher.py --show --deep`.