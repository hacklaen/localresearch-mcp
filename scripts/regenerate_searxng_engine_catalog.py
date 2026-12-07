#!/usr/bin/env python3
"""Schreibt docs/searxng-engines-reference.md aus LR_HOME/searxng/src/searx/settings.yml."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "searxng-engines-reference.md"
DEFAULT_SEARX = (
    Path.home() / "Library/Application Support/LocalResearch/searxng/src/searx/settings.yml"
)
TARBALL_PIN = "41017942909eb759cf3f0ed820d7b8001582ef0a"

HINTS = {
    "pubmed": "Literatur & Abstracts (NCBI); englische Suchbegriffe.",
    "europepmc": "Europe PMC – biomedicinische Volltexte/Preprints.",
    "semantic scholar": "Literatur mit Zitationskontext.",
    "google scholar": "Wissenschaftliche Publikationen (Google).",
    "arxiv": "Preprints (u. a. q-bio).",
    "duckduckgo": "Allgemeine Websuche.",
    "startpage": "Websuche (Google-Ergebnisse, Proxy).",
    "mojeek": "Unabhängiger Web-Index.",
    "wikipedia": "Wikipedia (MCP hat zusätzlich eigene Wikipedia-Quelle).",
    "wikidata": "Strukturierte Daten (Wikidata).",
    "reuters": "Nachrichtenagentur.",
    "google news": "Nachrichten (Google).",
    "bing news": "Nachrichten (Bing).",
    "duckduckgo news": "Nachrichten (DuckDuckGo).",
    "openairepublications": "EU OpenAIRE Publikationen.",
    "openairedatasets": "EU OpenAIRE Datensätze.",
    "core.ac.uk": "Open-Access-Aggregator UK.",
}


def hint(name: str) -> str:
    k = name.lower()
    if k in HINTS:
        return HINTS[k]
    if "news" in k:
        return "Nachrichtenquelle."
    if "images" in k:
        return "Bildersuche."
    if "videos" in k:
        return "Videosuche."
    return "SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext."


INTRO = """# SearXNG-Engines — Referenz für localresearch-mcp

Diese Tabelle listet **alle Engine-Namen**, die der **gepinnte SearXNG-Stand** in diesem Projekt kennt. Sie ist **Dokumentation**, keine Laufzeit-Konfiguration.

## Wofür diese Datei da ist

| Thema | Wo konfigurieren |
|--------|------------------|
| **Welche Engines aktiv sind** (geladen) | [`config-local/searxng-settings.yml`](../config-local/searxng-settings.yml) (empfohlen, `keep_only`) oder [`config/searxng-settings.yml`](../config/searxng-settings.yml) (breiter Standard mit `use_default_settings: true`) |
| **Welche Engines eine Recherche nutzt** | [`config/profiles.yml`](../config/profiles.yml) — `type: searxng`, `categories` / `engines` |
| **Was gerade wirklich läuft** | MCP-Tool `list_sources` oder `GET http://127.0.0.1:18888/config` |

In `keep_only` und `remove` müssen die **name**-Werte aus der Spalte **name** exakt übernommen werden (Groß-/Kleinschreibung, Leerzeichen — ggf. Anführungszeichen in YAML).

Verhalten ohne eigenen `engines:`-Block: [GUIDE.md §6](GUIDE.md#use_default_settings-was-passiert-ohne-engines-block), [KONZEPT.md §6.5](KONZEPT.md#65-searxng-settings-und-engine-defaults).

## Katalog aktualisieren

Quelle: `LR_HOME/searxng/src/searx/settings.yml` (Tarball-Pin `LR_SEARXNG_TARBALL`, Commit `{pin}…`).

```bash
python3 scripts/regenerate_searxng_engine_catalog.py
```

Optional: `LR_SEARX_SETTINGS=/pfad/zu/settings.yml python3 scripts/regenerate_searxng_engine_catalog.py`

---

"""


def main() -> int:
    src = Path(os.environ.get("LR_SEARX_SETTINGS", DEFAULT_SEARX))
    if not src.is_file():
        print(f"FEHLER: {src} nicht gefunden (SearXNG installiert?)", file=sys.stderr)
        return 1
    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    engines = data.get("engines") or []
    lines = [INTRO.format(pin=TARBALL_PIN[:12]), "| name | Kategorien | Standard aktiv | Kurz |",
             "|------|------------|----------------|------|"]
    for e in engines:
        name = e.get("name", "?")
        cats = e.get("categories") or "general"
        cats_s = ", ".join(cats) if isinstance(cats, list) else str(cats)
        active = "nein" if e.get("disabled", False) else "ja"
        h = hint(name).replace("|", "/")
        lines.append(f"| {name} | {cats_s} | {active} | {h} |")
    lines.append("")
    lines.append(f"**Gesamt:** {len(engines)} Engines.")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Geschrieben: {OUT} ({len(engines)} Engines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())