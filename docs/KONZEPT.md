# Konzept: localresearch-mcp

## Inhaltsverzeichnis

1. [Ziel und Problemstellung](#1-ziel-und-problemstellung)
2. [Grundidee (deterministische Pipeline)](#2-grundidee-deterministische-pipeline)
3. [Komponenten und Prozesse](#3-komponenten-und-prozesse)
4. [Datenfluss einer Recherche](#4-datenfluss-einer-recherche)
5. [Launcher: Stub, Installation, echter Server](#5-launcher-stub-installation-echter-server)
6. [SearXNG als eigener Prozess](#6-searxng-als-eigener-prozess)
7. [Quellen und Profile](#7-quellen-und-profile)
8. [Sicherheit und Datenschutz](#8-sicherheit-und-datenschutz)
9. [Grenzen des Ansatzes](#9-grenzen-des-ansatzes)
10. [Code-Orientierung](#10-code-orientierung)

---

## 1. Ziel und Problemstellung

**Ziel:** Ein lokaler MCP-Server gibt einem LLM in **AnythingLLM** (Backend z. B. **LM Studio**) zuverlässige **aktuelle** Informationen aus dem Web und aus kuratierten Quellen — ohne Cloud-APIs, ohne dass das Modell selbst „im Internet surfen“ muss.

**Ausgangslage (c't „Zukunftswissen“):** Kleine bis mittlere lokale Modelle scheitern oft an **mehrstufigen Toolketten** (suchen → Link wählen → lesen → zusammenfassen). Stattdessen führt unser Server eine **feste Pipeline** aus und liefert **einen** strukturierten Textblock zurück.

**Wichtig:** Das Modell **wertet** die Treffer weiterhin aus. Der Server ersetzt keine fachliche Leitlinienrecherche und keine klinische Entscheidung.

---

## 2. Grundidee (deterministische Pipeline)

```mermaid
flowchart LR
  subgraph client [AnythingLLM]
    Agent[Agent / LLM]
  end
  subgraph mcp [localresearch-mcp]
    Tools[research / fetch_page / list_sources]
    Pipe[Pipeline]
    Tools --> Pipe
  end
  subgraph sources [Quellen]
    SX[SearXNG HTTP]
    Wiki[Wikipedia API]
    PM[PubMed E-Utilities]
    Web[Direkt-URL]
  end
  Agent <-->|stdio MCP| Tools
  Pipe --> SX
  Pipe --> Wiki
  Pipe --> PM
  Pipe --> Web
```

| Prinzip | Umsetzung |
|---------|-----------|
| Ein Haupttool | `research` — Suchanfragen + optional URLs + Profil |
| Feste Schritte | Suchen → deduplizieren → ranken → Volltext → bereinigen → Auszug → formatieren |
| Modell-Rolle | Tool aufrufen und gelieferte Quellen **interpretieren** (nicht selbst crawlen) |
| Nicht 100 % deterministisch | Ob das Modell `research` aufruft, steuert das Modell; die **Pipeline innerhalb** des Tools ist deterministisch |

---

## 3. Komponenten und Prozesse

```mermaid
flowchart TB
  AL[AnythingLLM]
  L[launcher.py\nnur Stdlib]
  STUB[MCP-Stub JSON-RPC]
  SRV[localresearch.server\nvenv + mcp SDK]
  LR_HOME[(LR_HOME\nDaten + venvs)]
  SX_RUN[sx_runner.py]
  SX_APP[searx.webapp\nSearXNG venv]
  LM[LM Studio\nunabhängig]

  AL -->|stdio| L
  L -->|nicht bereit| STUB
  L -->|execve| SRV
  L -.->|Hintergrund --install| LR_HOME
  SRV --> LR_HOME
  SRV -->|HTTP 127.0.0.1| SX_APP
  SX_RUN --> SX_APP
  AL --> LM
```

| Komponente | Datei / Ort | Warum getrennt? |
|------------|-------------|-----------------|
| **Launcher** | `launcher.py` | AnythingLLM startet nur einen **festen Befehl**; kein pip im Chat. Launcher nutzt nur die Stdlib und kann sofort antworten (Stub). |
| **MCP-Server** | `src/localresearch/server.py` | Braucht `mcp`, `httpx`, … → eigenes **venv** unter `LR_HOME/venv`. |
| **SearXNG** | `LR_HOME/searxng/` | AGPL-Projekt, eigene Abhängigkeiten → **eigenes venv**, kein Import im MCP-Code, nur HTTP JSON. |
| **Nutzerdaten** | `LR_HOME/profiles.yml`, Logs, `status.json` | Konfiguration bleibt bei Updates des Projektordners erhalten. |

`LR_HOME` (Standard): `~/Library/Application Support/LocalResearch/` — überschreibbar mit `LR_HOME`.

---

## 4. Datenfluss einer Recherche

```mermaid
sequenceDiagram
  participant LLM as LLM AnythingLLM
  participant MCP as research Tool
  participant Prof as profiles.yml
  participant Src as Quellenmodule
  participant Fetch as fetch.py
  participant Pipe as pipeline.py

  LLM->>MCP: research queries profile
  MCP->>Prof: build_sources
  loop pro Suchanfrage
    MCP->>Src: parallel search
    Src-->>MCP: Treffer Doc title url snippet text
    Note over MCP: direct mit Text vs web ohne Text
    MCP->>Fetch: Volltext für Web-Treffer
    Fetch-->>MCP: Text oder Fehler in meta
    MCP->>Pipe: dedup filter excerpt
  end
  MCP->>Pipe: format_results MAX_TOTAL_CHARS
  MCP-->>LLM: ein großer Klartext-String
```

**`Doc`** (`models.py`): Einheitliches Datenmodell für einen Treffer (Titel, URL, Text/Snippet, Quelle, `meta` für Fehler/Flags wie `excerpted`).

**Direct vs. Web** (`research.py`):

- Quellen mit **fertigem Text** (PubMed, Wikipedia) → `direct`, kein zweiter HTTP-Abruf der Seite.
- SearXNG liefert nur **Snippets** → `web` → `fetch_text` holt die Seite.

---

## 5. Launcher: Stub, Installation, echter Server

**Problem:** Erstinstallation (pip + SearXNG-Tarball) dauert **Minuten**; AnythingLLM kann stdio-MCP-Server **timeouten**.

**Lösung:**

1. Beim Start sofort **MCP-Stub** (minimaler JSON-RPC über stdin/stdout): `tools/list`, `tools/call` mit Statustext.
2. Parallel **Hintergrund** `launcher.py --install` (eigene Session, `install.lock`).
3. Wenn `core.ok` + `sx.ok` und Importtest OK: **`os.execve`** in den echten Server (gleicher PID-Ersatz aus Sicht des Kindprozesses — AnythingLLM hält die Pipe).

```mermaid
stateDiagram-v2
  [*] --> Prüfen
  Prüfen --> Stub: venv/SearXNG fehlt oder Import fail
  Prüfen --> Server: alles OK
  Stub --> HintergrundInstall: nicht installiert
  HintergrundInstall --> Stub: weiter Stub mit status.json
  Server --> [*]: stdio MCP bis Ende AnythingLLM
```

Marker-Dateien:

- `core.ok` — Hash der pip-Anforderungen (`REQS`), Neubau wenn sich Dependencies ändern.
- `searxng/sx.ok` — SearXNG-Installation abgeschlossen.

---

## 6. SearXNG als eigener Prozess

- **Kein** `import searx` im MCP-Projekt.
- Adapter: `sources/searxng_adapter.py` spricht nur **`/search?format=json`** und **`/config`**.
- Start: Subprozess `python sx_runner.py <PPID>` → `searx.webapp`; Port aus `settings.runtime.yml` (Kopie der Nutzer-`settings.yml`).
- **Fremddienst-Erkennung:** Nur HTTP 200 + JSON mit Schlüssel `results` gilt als SearXNG (Port 18888 Standard, siehe `LR_SEARXNG_PORT`).

**Aufräumen** (keine Zombie-Prozesse):

1. MCP-Server beendet SearXNG bei Ende/Signal/Parent-Weg.
2. `sx_runner` beendet sich, wenn **PPID** nicht mehr der MCP-Server ist.
3. Manuell: `launcher.py --stop` / `--stop alle`.

---

## 7. Quellen und Profile

Drei Ebenen (von stabil bis flexibel):

| Ebene | Steuerung |
|-------|-----------|
| Geladene SearXNG-Engines | `LR_HOME/searxng/settings.yml` (Vorlage: `config/searxng-settings.yml`) |
| **Profile** | `LR_HOME/profiles.yml` — z. B. `medical`, `dermatologie`, `news` |
| Pro Aufruf | `engines` / `categories` **ersetzen** SearXNG-Anteile des Profils |

Validierung in `profiles.py`: YAML nur `safe_load`, Namen zeichenbegrenzt, optional Abgleich mit SearXNG `/config`.

**PubMed:** Bevorzugt Publikationstypen (Leitlinie, Review, …), optional `prefer` in YAML; englische Suchbegriffe empfohlen.

---

## 8. Sicherheit und Datenschutz

| Thema | Implementierung |
|-------|-----------------|
| SSRF | `security.check_url` — nur http(s), nur global routbare IPs, pro Redirect erneut |
| robots.txt | `fetch.py` vor Abruf |
| Keine Schreib-Tools | Nur lesende MCP-Tools; keine Tool-API für Config-Änderungen |
| Prompt Injection | Hinweis im Ergebnis + `config/system_prompt.md` für AnythingLLM |
| Medizin | Keine Patientendaten in Suchanfragen — gehen an Drittanbieter (PubMed, Suchmaschinen) |

---

## 9. Grenzen des Ansatzes

- Modell kann Treffer **ignorieren**, **veralten** oder **zusammenfassen** (UI zeigt oft die Antwort, nicht den Rohtext des Tools).
- Bot-Schutz (Cloudflare, Anubis) blockiert einzelne URLs.
- Auszüge (`excerpt`) sind **heuristisch** (Stichwörter), nicht semantisch.
- SearXNG-Tarball ist **gepinnt**, aber Engine-Verhalten externer Dienste kann sich ändern.

---

## 10. Code-Orientierung

| Modul | Verantwortung |
|-------|----------------|
| `launcher.py` | Einstieg, Installation, Stub, `execve` |
| `server.py` | MCP-Tool-Definitionen, Cleanup |
| `research.py` | Orchestrierung `_search_one`, `run_research` |
| `pipeline.py` | Dedup, Ranking, Auszüge, `format_results` |
| `fetch.py` | HTTP/PDF/HTML, Bot-Erkennung |
| `security.py` | SSRF, robots |
| `profiles.py` | YAML-Profile → Quellenobjekte |
| `sources/*` | Wikipedia, PubMed, SearXNG |

Tests unter `tests/` dokumentieren erwartetes Verhalten (Pipeline, Launcher-Stub, SDK 1.x/2.x).