# Konzept: localresearch-mcp

## Inhaltsverzeichnis

1. [Ziel und Problemstellung](#1-ziel-und-problemstellung)
2. [Grundidee (deterministische Pipeline)](#2-grundidee-deterministische-pipeline)
3. [Komponenten und Prozesse](#3-komponenten-und-prozesse)
4. [Datenfluss einer Recherche](#4-datenfluss-einer-recherche)
5. [Launcher: Stub, Installation, echter Server](#5-launcher-stub-installation-echter-server)
6. [SearXNG: Was es ist und wie wir es nutzen](#6-searxng-was-es-ist-und-wie-wir-es-nutzen)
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
    Tools[server_info / deep_research / research / …]
    Pipe[Pipeline + Sessions]
    UA[user_answer Markdown]
    Tools --> Pipe
    Pipe --> UA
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
| Standard-Chat | `deep_research(question)` — Suche + **fertiges Markdown** (`user_answer.py`) |
| Feinsteuerung | `research(queries, urls, engines, …)` — gleiche Pipeline |
| Diagnose | `server_info` / `list_sources` — laufende Version + Endpunkte |
| Feste Schritte | Suchen → Session `[n]` → Volltext → BM25-Auszug → optional LM Studio → Markdown |
| Modell-Rolle | Tool aufrufen; idealerweise Tool-Text **wörtlich** an den Nutzer (AnythingLLM ohne Passthrough) |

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
| **Konfiguration** | `config/` + optional `config-local/` im Projekt | Profile/SearXNG-Vorlagen; LR_HOME nur deployte SearXNG-`settings.yml` |
| **Laufzeitdaten** | `LR_HOME`: Logs, `status.json`, venvs | Keine `profiles.yml` in Application Support mehr |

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

### 4.1 Sessions und Markdown-Antwort (v1.1)

```mermaid
flowchart TB
  Q[deep_research question] --> P[research Pipeline]
  P --> S[(Session LR_HOME/sessions)]
  P --> C[chunks.py BM25]
  C --> E{LR_LLM_ENABLED?}
  E -->|ja| LM[LM Studio]
  E -->|nein| X[extractiv user_answer]
  LM --> M[Markdown + n]
  X --> M
  M --> B[citations bibliography_block]
  B --> F[last_answer.md]
  B --> T[Tool-Rückgabe]
```

Jede Recherche läuft in einer **Session** (`sessions.py`). Pro URL stabile **Zitier-ID** `[n]`. Volltexte als **Chunks**; Nachladen: `get_chunk`, `search_in_source`. `deep_research` liefert kompaktes Markdown (nicht `detail=true`). Bericht mit Prüfung: `prepare_report` → `verify_citations` → `finalize_report`.

**AnythingLLM + LM Studio (optional):** `LR_LLM_ENABLED=1` — zweiter OpenAI-Aufruf während `deep_research` (gleiche oder andere Modell-ID am Port). Unabhängig vom Chat-Agent.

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

## 6. SearXNG: Was es ist und wie wir es nutzen

### 6.1 Was SearXNG ist

**SearXNG** ist eine **Meta-Suchmaschine** (Such-Aggregator): ein Programm, das **lokal auf Ihrem Rechner** läuft und eine Suchanfrage an **mehrere Suchdienste gleichzeitig** weiterleitet — z. B. allgemeine Websuche (DuckDuckGo, Google CSE), Wissenschaft (arXiv, Semantic Scholar, Europe PMC) oder Nachrichten.

| Eigenschaft | Bedeutung |
|-------------|-----------|
| **Meta-Suche** | Sie sprechen **einmal** mit SearXNG; SearXNG fragt viele **Engines** ab und fasst Treffer zusammen |
| **Lokal** | Instanz nur auf `127.0.0.1` (bei uns Port **18888**), keine SearXNG-Cloud |
| **Kein Volltext-Crawler** | SearXNG liefert pro Treffer typischerweise **Titel, URL, kurzes Snippet** — nicht den kompletten Artikel |
| **AGPL** | Eigenes Open-Source-Projekt; deshalb getrenntes venv unter `LR_HOME/searxng`, nicht im MCP-Python-Paket |

Offizielle Dokumentation: [docs.searxng.org](https://docs.searxng.org/)

### 6.2 Rolle in localresearch-mcp

SearXNG ist unsere **Websuche und breite Quellensuche**. Es ersetzt **nicht** PubMed oder Wikipedia — die haben **eigene APIs** mit strukturiertem Text (Abstracts, Intro-Absätze).

```mermaid
flowchart TB
  Q[Suchanfrage aus research]
  subgraph parallel [Parallel im Profil]
    PM[PubMed API]
    WI[Wikipedia API]
    WD[WikiDoc MediaWiki API]
    SX[SearXNG lokal]
  end
  subgraph engines [SearXNG fragt externe Engines ab]
    E1[DuckDuckGo / Google CSE …]
    E2[Semantic Scholar / arXiv …]
    E3[PubMed als Engine optional]
  end
  SX --> E1
  SX --> E2
  SX --> E3
  SX --> SN[Treffer: URL + Titel + Snippet]
  SN --> FETCH[localresearch fetch_text]
  FETCH --> PIPE[Auszug + Formatierung]
  PM --> PIPE
  WI --> PIPE
  WD --> PIPE
```

**Ablauf konkret:**

1. `searxng_adapter` ruft `GET /search?format=json&q=…` auf (optional `categories`, `engines`, `language`).
2. SearXNG leitet die Anfrage an die konfigurierten Engines weiter und gibt eine **JSON-Liste** `results[]` zurück.
3. Unser Server behandelt diese Treffer als **`web`** (nur Snippet): `research.py` lädt die **Ziel-URLs** nach (`fetch.py`), extrahiert HTML/PDF-Text, wählt Auszüge, dedupliziert.
4. PubMed-, Wikipedia- und **WikiDoc**-Treffer mit fertigem Text umgehen diesen zweiten Schritt (**`direct`**).

**Was SearXNG bei uns nicht tut:**

- Keine Bewertung medizinischer Evidenz (das bleibt beim LLM + Mensch).
- Kein Ersatz für gezielte PubMed-Strategie (`prefer`-Typen in `profiles.yml`).
- Kein Umgehen von Bot-Schutz auf Zielseiten — wenn `fetch_text` scheitert, erscheint ein Hinweis im Tool-Ergebnis.

### 6.3 Engines, Kategorien, drei Konfigurationsebenen

| Begriff | Bedeutung |
|---------|-----------|
| **Engine** | Ein einzelner Such-Backend-Name in SearXNG (z. B. `duckduckgo`, `google scholar`, `pubmed`) — muss in SearXNG **geladen** sein |
| **Kategorie** | Gruppe von Engines (z. B. `general`, `science`, `news`) — bequem für Profile |
| **`settings.yml`** | Legt fest, **welche Engines überhaupt verfügbar** sind (`remove`/`keep_only`, disabled) |
| **`profiles.yml`** | Legt fest, **welche Kategorien/Engines ein Profil** für `research` nutzt |
| **`engines` / `categories` im Tool-Aufruf** | Ersetzen **nur** die SearXNG-Einträge des gewählten Profils für diesen einen Aufruf |

Live-Liste: Tool `list_sources` (nach Start von SearXNG) — Kategorien und aktive Engine-Namen von `/config`. Details zu Defaults: [§ 6.5](#65-searxng-settings-und-engine-defaults).

Beispiel Profil `medizin`: PubMed + **WikiDoc** (Arzt- und Patientenartikel) + Wikipedia **plus** SearXNG `science`/`general` für Leitlinien-Websites, Register und Nachrichten außerhalb von PubMed.

### 6.4 Technische Einbindung (Prozess & API)

- **Kein** `import searx` im MCP-Projekt — nur HTTP von `searxng_adapter.py`.
- **Installation:** Launcher lädt SearXNG-Quelltext als Tarball nach `LR_HOME/searxng/src`, eigenes venv, startet `searx.webapp` über `sx_runner.py <MCP-PID>`.
- **Port:** Standard **18888** (`LR_SEARXNG_PORT`); `settings.runtime.yml` setzt Port/`bind_address` beim Start, Nutzer-`settings.yml` bleibt unverändert.
- **Erkennung:** Nur Antworten mit HTTP 200 und JSON-Schlüssel `results` gelten als SearXNG (Schutz vor „fremdem“ Dienst auf dem Port).

**Aufräumen** (keine Zombie-Prozesse):

1. MCP-Server beendet den SearXNG-Subprozess bei Ende/Signal/Parent-Weg.
2. `sx_runner` beendet sich, wenn die MCP-PID nicht mehr der Parent ist.
3. Manuell: `launcher.py --stop` / `--stop alle`.

**Datenschutz:** Suchbegriffe aus `research` gehen von SearXNG an die **konfigurierten externen Suchanbieter** (wie bei manueller Websuche). Keine Patientendaten in Anfragen verwenden.

### 6.5 SearXNG-`settings` und Engine-Defaults

Unsere Vorlage [`config/searxng-settings.yml`](../config/searxng-settings.yml) wird nach `LR_HOME/searxng/settings.yml` **deployt** (`launcher.py --sync-config`); der SearXNG-Prozess liest zur Laufzeit zusätzlich `settings.runtime.yml` (Port/`bind_address`).

**Merge-Modell:** Steht in der deployten Datei `use_default_settings: true` (Boolean) und **kein** eigener Block `use_default_settings: engines:`, lädt SearXNG zuerst den **vollständigen** Engine-Katalog aus dem SearXNG-Paket (`searx/settings.yml` im Tarball unter `LR_HOME/searxng/src`). Ihre Datei überschreibt nur die Abschnitte, die Sie setzen (`server`, `search`, `general`, …). Es gibt dann **keine leere Engine-Liste**: alle Engines aus dem Paket sind bekannt; **aktiv** sind die Einträge ohne `disabled: true` im SearXNG-Standard (beim aktuellen Pin **ca. 123 von 359**). Die übrigen ~236 sind im Upstream-Katalog bereits `disabled: true`, bis Sie sie explizit aktivieren oder `keep_only`/`remove` anders setzen.

```mermaid
flowchart LR
  subgraph proj [Projekt]
    tpl[config/searxng-settings.yml]
    loc[config-local optional]
  end
  subgraph lr [LR_HOME]
    deployed[searxng/settings.yml]
    runtime[settings.runtime.yml]
  end
  subgraph sx [SearXNG Prozess]
    upstream[searx/settings.yml im Paket]
    active[Aktive Engines]
  end
  tpl --> deployed
  loc --> deployed
  deployed --> sx
  upstream -->|"use_default_settings: true"| active
  deployed -->|merge server search| sx
  runtime --> sx
```

**Einschränken der geladenen Engines** (optional, in `config-local/searxng-settings.yml` empfohlen):

| Mechanismus | Effekt |
|-------------|--------|
| `use_default_settings: engines: keep_only: [namen]` | Nur diese Engines bleiben nutzbar. |
| `use_default_settings: engines: remove: [namen]` | Entfernt Engines vom Standard-Aktivsatz. |

YAML erlaubt pro Datei **entweder** `use_default_settings: true` **oder** `use_default_settings:` als Mapping mit `engines:` — nicht beides als gleichwertige Zeilen nebeneinander.

**Zwei Ebenen — oft verwechselt:**

1. **Geladen / aktiv** (SearXNG-`settings`): Welche Backends die Instanz anbietet.
2. **Pro `research`-Aufruf** (`profiles.yml`, optional `engines`/`categories` im Tool): Welche Kategorien oder Engine-Namen SearXNG für **diese eine** Suche verwendet. Ein Profil `categories: [science]` fragt nicht automatisch alle 123 aktiven Engines ab, sondern die zur Kategorie `science` gehörenden **und** aktiven.

**Ist-Zustand ermitteln:** Der MCP-Code ruft `GET {LR_SEARXNG_URL}/config` auf (`searxng_adapter.fetch_available`) und gibt die aktiven Namen in `list_sources` aus (Anzeige begrenzt auf 120 Namen). Maßgeblich ist immer die **laufende** Instanz nach Deploy und Neustart, nicht allein der Markdown-Katalog [`docs/searxng-engines-reference.md`](../docs/searxng-engines-reference.md) (Referenz zum Tarball-Pin).

---

## 7. Quellen und Profile

Drei Ebenen (von stabil bis flexibel) — Details zu SearXNG siehe [Abschnitt 6](#6-searxng-was-es-ist-und-wie-wir-es-nutzen):

| Ebene | Steuerung |
|-------|-----------|
| Geladene SearXNG-Engines | Bearbeiten: `config/searxng-settings.yml` oder `config-local/`; Laufzeit: deploy nach `LR_HOME/searxng/settings.yml` (`--sync-config`) |
| **Profile** | `config/profiles.yml` bzw. `config-local/profiles.yml` — z. B. `medizin`, `medical`, `news` |
| Pro Aufruf | `engines` / `categories` **ersetzen** SearXNG-Anteile des Profils |

Validierung in `profiles.py`: YAML nur `safe_load`, Namen zeichenbegrenzt, optional Abgleich mit SearXNG `/config`.

**PubMed:** Bevorzugt Publikationstypen (Leitlinie, Review, …), optional `prefer` in YAML; englische Suchbegriffe empfohlen.

**WikiDoc** ([wikidoc.org](https://www.wikidoc.org)): Eigenständiger Quelltyp `wikidoc` (kein SearXNG-Umweg). Suche über `action=opensearch`, Inhalt über `action=parse` (HTML → Text). Zu vielen Themen gibt es eine **Arztseite** (Basis-Titel) und eine **Patientenseite** mit Suffix `(patient information)`; in `profiles.yml` steuert `audience: physician | patient | both`. Die Seite ist **englisch** — Suchanfragen wie bei PubMed möglichst auf Englisch.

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
| `server_info.py` / `tool_manifest.py` | Version, Endpunkt-Katalog, Parameter |
| `research.py` | `run_research`, `run_deep_research`, `list_sources_text` |
| `user_answer.py` | Markdown-Antwort (extractiv / optional LM Studio) |
| `sessions.py` | Session-Persistenz, `[n]`, Footer |
| `chunks.py` / `citations.py` | BM25, Zitatprüfung, Quellenverzeichnis |
| `pipeline.py` | Dedup, Ranking, Auszüge |
| `format_output.py` | Session-Ausgabe, untrusted-Wrapper |
| `fetch.py` | HTTP/PDF/HTML, Bot-Erkennung |
| `security.py` | SSRF, robots |
| `gaps.py` / `expand_queries.py` | Lückenhinweise, Query-Expansion |
| `profiles.py` | YAML-Profile → Quellenobjekte |
| `sources/*` | Wikipedia, WikiDoc, PubMed, SearXNG |

Tests: siehe [docs/README.md](README.md#tests--abdeckung). Live-Recherche: `launcher.py --selftest`, `--show --deep`.