# Anleitung: Installation und Bedienung

## Inhaltsverzeichnis

1. [Voraussetzungen](#1-voraussetzungen)
2. [Schnellinstallation macOS ohne Terminal](#2-schnellinstallation-macos-ohne-terminal)
3. [AnythingLLM einrichten](#3-anythingllm-einrichten)
4. [Erster Start und Hintergrundinstallation](#4-erster-start-und-hintergrundinstallation)
5. [Recherchen im Chat](#5-recherchen-im-chat-anleitung) — [@agent](#50-anythingllm-agent--kein-zweiter-agent-name) · [einfach](#52-einfache-recherche-empfohlen) · [Bericht](#55-ausführlicher-bericht-mit-quellen) · [SearXNG](#was-searxng-in-diesem-projekt-macht)
6. [Quellenprofile anpassen](#6-quellenprofile-anpassen)
7. [System-Prompt für das Modell](#7-system-prompt-für-das-modell)
8. [Umgebungsvariablen LR_*](#8-umgebungsvariablen-lr_)
9. [Terminal-Befehle](#9-terminal-befehle)
10. [Updates und Wartung](#10-updates-und-wartung)
11. [Fehlersuche](#11-fehlersuche)
12. [Was das Modell vs. was Sie sehen](#12-was-das-modell-vs-was-sie-sehen)
13. [Medizinischer Hinweis](#13-medizinischer-hinweis)

---

## 1. Voraussetzungen

| Komponente | Empfehlung |
|------------|------------|
| Betriebssystem | macOS (getestet: Apple Silicon, python.org-Python) |
| Python | 3.11+ (Installer von [python.org/downloads/macos](https://www.python.org/downloads/macos/)), Pfad oft `/usr/local/bin/python3` |
| AnythingLLM | Desktop ≥ 1.8.0 mit MCP-Agent-Skills |
| LM Studio | Lokaler Server (z. B. Port 1234), Modell mit **Tool-Calling**, Kontext ≥ 32K |
| Netzwerk | Internet für Erstinstallation (pip, SearXNG-Tarball) und Recherche |

**Nicht nötig:** Docker, Homebrew, git, Xcode (sofern Wheels für alle Pakete verfügbar sind).

---

## 2. Schnellinstallation macOS ohne Terminal

1. Python-`.pkg` von python.org installieren (Administratorrechte).
2. Projektordner `localresearch-mcp` entpacken (z. B. unter `~/localresearch-mcp`).
3. Weiter mit [AnythingLLM einrichten](#3-anythingllm-einrichten).

Daten und installierte Pakete landen **nicht** im Projektordner, sondern unter  
`~/Library/Application Support/LocalResearch/` (`LR_HOME`).

---

## 3. AnythingLLM einrichten

1. **Agent Skills** → **MCP Servers** → **Edit MCP config**.
2. Inhalt aus `config/anythingllm_mcp_servers.example.json` übernehmen.
3. Pfade anpassen:
   - `command`: Python-Interpreter (z. B. `/usr/local/bin/python3`)
   - `args`: absoluter Pfad zu `launcher.py` (Finder: Option + Rechtsklick → Pfadname kopieren)
4. Optional `env` für Limits, z. B.:

```json
{
  "mcpServers": {
    "localresearch": {
      "command": "/usr/local/bin/python3",
      "args": ["/Users/IHRNAME/localresearch-mcp/launcher.py"],
      "env": {
        "LR_MAX_CHARS_PER_PAGE": "6000",
        "LR_MAX_TOTAL_CHARS": "24000",
        "LR_NCBI_EMAIL": "ihre-adresse@example.com"
      }
    }
  }
}
```

5. MCP-Tools unter **Agent Skills aktivieren** (Häkchen), sonst ruft das Modell sie nicht auf.
6. Nach **jedem Code-Update** dieses Projekts: AnythingLLM **Cmd+Q**, neu starten → **Agent Skills → Refresh** (MCP-Prozess neu, Tool-Liste neu).

**AnythingLLM cached die MCP-Tool-Liste.** Nach jedem Update: App neu starten, **Refresh**, neue Tools aktivieren (Präfix `localresearch_`).

| Prüfung | Erwartung |
|---------|-----------|
| Terminal: `python3 launcher.py --check` | `# localresearch-mcp` + **15** MCP-Tools inkl. `server_info` |
| Chat: `@agent Rufe localresearch_server_info auf` | `# localresearch-mcp`, Abschnitt **Version** (Tabelle), **MCP-Endpunkte** mit Parametertabellen |
| Chat: `@agent Rufe localresearch_list_sources auf` | Wie `server_info`, plus Profile und SearXNG-Engines |
| Agent Skills | u. a. `server_info`, `deep_research`, `get_research_answer`, `prepare_report` |

Falscher `launcher.py`-Pfad in der MCP-JSON (altes ZIP-Verzeichnis) → AnythingLLM läuft mit **altem Code**, auch wenn Sie den Ordner woanders aktualisiert haben. Pfad in `anythingllm_mcp_servers.json` muss zum **aktuellen** Projekt zeigen.

---

## 4. Erster Start und Hintergrundinstallation

```mermaid
flowchart LR
  A[AnythingLLM startet launcher.py] --> B{venv + SearXNG?}
  B -->|nein| C[Stub antwortet sofort]
  C --> D[Hintergrund --install]
  B -->|ja + Import OK| E[execve echter Server]
  D --> F[status.json installing]
  F --> G[Refresh / Neustart]
  G --> E
```

1. Chat öffnen oder Agent-Skills-Seite — AnythingLLM startet den MCP-Prozess.
2. **Erste Minuten:** Tools melden „Einrichtung läuft“ (Stub). Fortschritt: `install.log`, `status.json` in `LR_HOME`.
3. Wenn `status.json` → `"state": "ready"`:
   - AnythingLLM mit **Cmd+Q** beenden
   - Neu starten, **Refresh** bei MCP, **neuer Chat**
4. **Test:**

   `@agent Rufe localresearch_server_info auf und gib die Rückgabe wörtlich aus.`

Tool-Namen haben das Präfix `localresearch_` (Servername in der JSON-Config).

---

## 5. Recherchen im Chat (Anleitung)

### 5.0 AnythingLLM: `@agent` — kein zweiter Agent-Name

| Frage | Antwort |
|-------|---------|
| Muss nach `@agent` ein Agent-Name folgen? | **Nein.** In AnythingLLM heißt die Direktive immer **`@agent`** (ein gemeinsamer Agent). Es gibt kein `@prepare_report` oder `@localresearch`. |
| Wo Parameter hin? | **Normaler Satz** in derselben Nachricht (Frage, Profil, „Bericht mit Quellen“). Das Modell mappt das auf Tool-Parameter — Sie müssen kein JSON schicken. |
| Woher kommen die Quellen? | **Nicht** aus hochgeladenen Workspace-Dokumenten, sondern aus **MCP-Tools** (`localresearch_*`), die live Web/PubMed laden. |
| Woran erkenne ich, dass MCP läuft? | Im Chat-Log: **`Agent @agent invoked`**; aufklappbare **Agent-Aktivität** mit Einträgen wie `localresearch_list_sources`. |

Wenn das Modell schreibt *„keine Quelltexte im Workspace“* oder *„in den bereitgestellten Quellen …“*, hat es **kein Recherche-Tool aufgerufen** (oder die Tools sind in Agent Skills deaktiviert). Das ist **kein** Prompt-Format-Problem, sondern fehlender Agent-/MCP-Schritt — siehe [§ 5.1](#51-bevor-sie-recherchieren) und [Fehlersuche](#11-fehlersuche).

Sie müssen **keine Tool-Namen** auswendig lernen. Sie schreiben eine normale Frage in AnythingLLM; das Modell ruft im Hintergrund die Recherche-Tools auf (wenn **Agent Skills** und der **System-Prompt** aus `config/system_prompt.md` aktiv sind).

```mermaid
sequenceDiagram
  participant U as Nutzer
  participant LLM as AnythingLLM LLM
  participant DR as deep_research
  participant SR as SearXNG APIs
  participant UA as user_answer
  participant F as last_answer.md

  U->>LLM: Frage @agent
  LLM->>DR: question profile
  DR->>SR: Suche + URL-Abruf
  SR-->>DR: Quellen mit n
  DR->>UA: Markdown Abschnitte + Verzeichnis
  DR->>F: persist
  DR-->>LLM: Tool-Text Markdown
  LLM-->>U: Chat idealerweise wörtlich
```

**Empfohlen:** Nutzerfrage kurz halten; `config/system_prompt.md` verlangt **wörtliche** Ausgabe des Tool-Texts. Backup: `LR_HOME/last_answer.md`.

**Session:** `session_id` steht am Ende des Markdown (Fußnote) — für `get_chunk` / Nachfragen im selben Chat.

**Datenschutz:** Keine **Patientendaten** oder vertraulichen Inhalte in Fragen oder Suchbegriffe schreiben (Suchanfragen gehen an PubMed bzw. über SearXNG an Websuchdienste).

---

### 5.1 Bevor Sie recherchieren

| Schritt | Was Sie prüfen |
|---------|----------------|
| Agent-Modus | Nachricht mit **`@agent`** beginnen oder den Agent-/Skills-Chat nutzen |
| MCP aktiv | Unter **Agent Skills** sind die **localresearch**-Tools angeschaltet |
| System-Prompt | Inhalt von `config/system_prompt.md` im Workspace hinterlegt (nach Updates neu einfügen) |
| Modell | LM Studio: Tool-Calling funktioniert, Kontext groß genug (≥ 32K empfohlen) |

**Kontrolle, ob der Server lebt und aktuell ist:**

`@agent Rufe localresearch_server_info auf.` → Tabelle **Release (laufend)** muss zu Ihrem Projektstand passen.

---

### 5.2 Einfache Recherche (empfohlen)

Für die meisten Fragen reicht ein **klarer Auftrag in einem Satz**. Formulieren Sie **Thema**, optional **Profil** und wie ausführlich die Antwort sein soll. Das Modell soll dafür **`localresearch_deep_research`** nutzen (alles in einem Schritt: Suchen, Seiten laden, Quellen nummerieren).

**Allgemeine Wissensfrage (Profil `general`):**

```text
@agent Recherchiere aktuell und ausführlich: Gib mir einen Überblick über die Stadt Solingen
(Sehenswürdigkeiten, Geschichte, Wirtschaft). Nutze Profil general und zitiere jede Tatsache mit [n].
```

**Medizin / Leitlinien (Profil `medizin` — PubMed, WikiDoc, Wikipedia, Web):**

```text
@agent Recherchiere zur Therapie des Basalzellkarzinoms nach aktuellen Leitlinien.
Profil medizin, englische Fachbegriffe für PubMed. Nenne Art und Jahr jeder Quelle und zitiere mit [n].
```

**Aktuelles / News (Profil `news`):**

```text
@agent Was sind die jüngsten Meldungen zu [Thema]? Profil news. Quellen mit Datum und [n].
```

**Eine konkrete Webseite lesen:**

```text
@agent Lies diese URL und fasse den Inhalt sachlich zusammen, mit Quellenangabe [n]:
https://…
```

**Was Sie in der Antwort erwarten können**

- Im Chat: eine **lesbare Zusammenfassung** mit **`[1]`**, **`[2]`**, … im Text sowie **Quellenverzeichnis** (wenn das Chat-Modell den Tool-Text ausgibt).
- **Server (1.1.x):** `deep_research` liefert kompaktes **Markdown** (`#` Titel, `###` Abschnitte, `## Quellenverzeichnis` mit je Quelle eigene Zeilen). Keine langen Rohauszüge außer `detail=true`.
- **Boilerplate** („Willkommen zu unserem Artikel …“) wird serverseitig aus Auszügen entfernt (extractiv).
- **Prompt:** Kurze Frage reicht; System-Prompt (`config/system_prompt.md`) steuert den Ablauf.
- Geprüfte Berichte: `prepare_report` → … → `finalize_report`. Gemma-Problem: [§ 5.2.1](#521-gemma--pseudo-tool-calls-nach-deep_research).

---

### 5.2.1 Gemma / Pseudo-Tool-Calls nach `deep_research`

**Symptom:** Agent-Aktivität: *MCP deep_research completed successfully*, im Chat danach Müll wie  
`localresearch_deep_research{question:<|"|>…}<tool_call|>`.

Die Recherche ist **fertig**; AnythingLLM lässt das Chat-Modell die Tool-Antwort noch einmal „ausgeben“ — Gemma scheitert dabei oft.

| Schritt | Aktion |
|--------|--------|
| 1 | **Datei öffnen:** `~/Library/Application Support/LocalResearch/last_answer.md` (nach jedem `deep_research`; enthält die komplette Antwort). |
| 2 | Terminal: `python3 launcher.py --show --deep "Frage" general` |
| 3 | `@agent Rufe localresearch_get_research_answer auf` (gleicher Chat, falls das Modell Tool-Text anzeigen kann). |
| 4 | Agent-Modell wechseln oder `LR_LLM_ENABLED=1` (LM Studio) für bessere Server-Texte. |

---

### 5.3 Welches Profil wann?

Sie können das Profil **in der Frage** nennen (`Profil medizin`, `Profil news`, …). Das Modell übergibt es als Parameter `profile`.

| Profil | Typische Nutzung |
|--------|-------------------|
| `general` | Städte, Organisationen, breite Themen, gemischtes Web |
| `wiki` | Überblick, Definitionen (stärker Wikipedia) |
| `deutsch` | Deutschsprachige Quellen-Schwerpunkt |
| `science` | Studien, Fachweb (engl. Suche hilfreich) |
| `medizin` / `medical` | PubMed-Leitlinien, WikiDoc, Wikipedia, Web für Register/PDFs |
| `news` | Aktuelle Meldungen |

Unklar, welche Engines geladen sind?  
`@agent Zeige mit localresearch_list_sources die Profile und aktiven SearXNG-Engines.`

**Gezieltere Suche (optional):** Wenn Sie **mehrere Suchbegriffe** oder **mehrere URLs** steuern wollen, kann das Modell `localresearch_research` mit `queries` / `urls` aufrufen — für Sie weiterhin nur als präzise Formulierung der Frage.

---

### 5.4 Nachfragen und Vertiefen

Im **selben Chat** baut der Server oft auf der **letzten Session** auf (gleiche Quellen-IDs `[n]`).

**Beispiele:**

```text
@agent Vertiefe nur Quelle [2]: Welche Therapieempfehlungen gelten für lokal fortgeschrittene BCC?
```

```text
@agent In der letzten Recherche fehlten Details zur Einwohnerzahl — lade nach, was in den Quellen dazu steht.
```

Wenn im Tool-Text **`truncated:true`** oder **`[…]`** steht, soll das Modell **`search_in_source`** oder **`get_chunk`** nutzen, statt die ganze Recherche von vorn zu starten.

**Neues Thema im selben Chat:**

```text
@agent Neues Thema (neue Session): Recherchiere …
```

(Das Modell setzt `new_session=true`, damit alte Quellen-IDs nicht vermischt werden.)

---

### 5.5 Ausführlicher Bericht mit Quellen

Der häufige Fehler: Das Modell springt zu **`verify_citations`** / **`finalize_report`**, **ohne vorher Quellen zu laden** — dann kommt „keine belastbare Information“. Lösung: **Schritt 1** muss immer ein **Recherche-Tool** sein (am klarsten: **`localresearch_prepare_report`**).

| Schritt | Tool (AnythingLLM-Name) | Zweck |
|--------|---------------------------|--------|
| **1** | `localresearch_prepare_report` | Quellen laden, `SESSION:` + `STATUS: QUELLEN_GELADEN` |
| 2 | *(Modell schreibt Bericht)* | Nur Fakten aus Schritt 1, jede mit `[n]` |
| **3** | `localresearch_verify_citations` | `session_id` aus Schritt 1 |
| **4** | `localresearch_finalize_report` | **Nur diesen Text** an Sie ausgeben |

**Empfohlener Prompt (copy & paste) — Solingen:**

```text
@agent Bericht mit Quellenprüfung — strikte Tool-Reihenfolge:
1) Zuerst NUR localresearch_prepare_report aufrufen:
   question="Stadt Solingen: Geografie, Geschichte, Wirtschaft, Sehenswürdigkeiten, Einwohnerzahl"
   profile=general
2) Warten bis STATUS: QUELLEN_GELADEN und [1],[2],… im Tool-Ergebnis stehen.
3) Bericht ausschließlich aus diesen Auszügen, jede Tatsache mit [n].
4) localresearch_verify_citations mit session_id aus Schritt 1.
5) localresearch_finalize_report — nur diesen kompletten Text unverändert an mich senden.
Nicht antworten, bevor Schritt 1 ein Tool-Ergebnis mit SESSION: geliefert hat.
```

**Kürzer (wenn System-Prompt aus config/system_prompt.md aktiv ist):**

```text
@agent prepare_report für Thema „Stadt Solingen“ (Profil general), danach Bericht mit [n],
verify_citations und finalize_report — nur finalize_report an mich ausgeben.
```

**Wenn die Antwort trotzdem ohne Recherche kommt:** Agent-Aktivität prüfen — wurde `prepare_report` oder `deep_research` aufgerufen? System-Prompt im Workspace aktualisieren; Modell mit zuverlässigem Tool-Calling wählen.

Optional (Terminal/Archiv): Das Modell kann `export_markdown` anstoßen — die Datei liegt unter `LR_HOME/reports/`.

---

### 5.6 Tool-Referenz (falls Sie gezielt steuern wollen)

| Tool | Wann |
|------|------|
| `localresearch_prepare_report` | **Bericht Schritt 1:** Recherche + klare STATUS-Zeile für Folgetools |
| `localresearch_deep_research` | **Standard:** eine Nutzerfrage → Quellen in einem Schritt |
| `localresearch_research` | Mehrere Suchanfragen (`queries`), URLs, `expand` |
| `localresearch_source_index` | Übersicht aller `[n]` ohne Volltext |
| `localresearch_search_in_source` / `get_chunk` | Detail aus einer bereits geladenen Quelle |
| `localresearch_verify_citations` / `finalize_report` | Bericht mit Prüfung und Quellenverzeichnis |
| `localresearch_fetch_page` | Einzel-URL, ggf. mit `offset` weiterlesen |
| `localresearch_server_info` | **Version** + alle Endpunkte mit Parametertabellen |
| `localresearch_list_sources` | Wie `server_info` + Profile + SearXNG-Engines |
| `localresearch_get_research_answer` | Gespeicherte `deep_research`-Antwort erneut holen |
| `localresearch_sync_local_config` | Nur nach Server-/Config-Update (`confirm: true`) |

**Limits (Standard):** bis 3 Suchanfragen, bis 3 direkte URLs, begrenzte Gesamtlänge der Tool-Ausgabe — siehe [Umgebungsvariablen](#8-umgebungsvariablen-lr_).

Rohausgabe ohne Chat (Vergleich/Debug): `python3 launcher.py --show "Ihre Frage" medizin --deep` im Projektordner.

---

### Was SearXNG in diesem Projekt macht

**SearXNG** ist die **lokale Meta-Suchmaschine** für Websuche und weitergefasste Quellen. Sie läuft nur auf Ihrem Mac (`127.0.0.1:18888`), wird vom MCP-Server bei Bedarf gestartet und ist **nicht** dasselbe wie PubMed oder Wikipedia.

| Frage | Kurzantwort |
|-------|-------------|
| Was liefert SearXNG? | Liste von **Links** mit Titel und **kurzem Snippet** (Vorschautext) |
| Was liefert unser Server danach? | Für diese Links holt `localresearch` den **Seitentext** (HTML/PDF), kürzt intelligent und gibt alles an das LLM weiter |
| Warum nicht nur PubMed? | Leitlinien-PDFs, Behörden, Nachrichten, Register — vieles steht **nicht** als PubMed-Abstract bereit |
| Wer sieht meine Suchbegriffe? | SearXNG leitet sie an die **eingebauten Such-Engines** weiter (DuckDuckGo, Scholar, …) — wie bei normaler Websuche |

**Typischer Ablauf im Profil `medizin` / `medical`:**

1. **PubMed** — strukturierte Abstracts (Leitlinien-Typen bevorzugt).
2. **WikiDoc** — klinische Übersichten (optional Arzt- und Patientenfassung, `audience: both` in der Vorlage).
3. **Wikipedia** — Einstiegsartikel (de/en).
4. **SearXNG** — breite Suche (`science` / `general`), dann Volltext-Abruf der besten URLs durch unseren Server.

Engines und Kategorien einsehen: `localresearch_list_sources`. Tiefergehend: [KONZEPT.md § 6](KONZEPT.md#6-searxng-was-es-ist-und-wie-wir-es-nutzen).

---

## 6. Konfiguration im Projektordner

Zwei Ordner nebeneinander im MCP-Projekt:

| Ordner | Inhalt |
|--------|--------|
| **`config/`** | Server-Defaults (versioniert): `profiles.yml`, `searxng-settings.yml`, `system_prompt.md` |
| **`config-local/`** | Ihre Overrides (gitignored, siehe README dort): z. B. `profiles.yml` ersetzt die Default-Datei vollständig |

**Profile:** effektive Datei = `config-local/profiles.yml` falls vorhanden, sonst `config/profiles.yml`. Änderungen gelten beim **nächsten** Tool-Aufruf ohne Neustart.

**SearXNG-Engines:** primär [`config-local/searxng-settings.yml`](../config-local/searxng-settings.yml) (mitgeliefert, `keep_only`); ohne diese Datei gilt [`config/searxng-settings.yml`](../config/searxng-settings.yml) (breiter Standard). Namen: [searxng-engines-reference.md](searxng-engines-reference.md). `secret_key` optional in `config-local/searxng-secret.txt`. Deploy: `python3 launcher.py --sync-config`.

**Nach `git pull`:** `config/` und `config-local/` vorher sichern; danach `launcher.py --sync-config` und System-Prompt aus `config/system_prompt.md` in AnythingLLM prüfen.

**Migration:** Alte `~/Library/Application Support/LocalResearch/profiles.yml` wird ignoriert — Inhalt nach `config-local/profiles.yml` kopieren.

Mitgelieferte Profile u. a.: `general`, `wiki`, `medizin`, `medical`, `science`, `news`, `deutsch`.

**WikiDoc in `profiles.yml`:**

```yaml
- {type: wikidoc, audience: both}      # Arzt + Patient
- {type: wikidoc, audience: physician} # nur Arztseiten
```

**SearXNG vs. Profil (zwei Ebenen):**

| Ebene | Datei | Frage |
|-------|--------|--------|
| **1. Geladene Engines** | `config/searxng-settings.yml` oder `config-local/searxng-settings.yml` | Welche Such-Backends hat SearXNG **überhaupt** angebunden? (PubMed, DuckDuckGo, Semantic Scholar, …) |
| **2. Nutzung pro Recherche** | `profiles.yml` | Welche **Kategorien/Engines** nutzt ein Profil für diesen Aufruf? (`categories: [science]`, `engines: [...]`) |

Ebene 1 ist die **SearXNG-`settings.yml`** (YAML wie bei jeder SearXNG-Instanz). Bei uns editieren Sie die Vorlage im Projekt und deployen sie:

```bash
python3 launcher.py --sync-config
python3 launcher.py --stop    # SearXNG neu laden (oder AnythingLLM-Verbindung refresh)
```

Kontrolle: Tool `list_sources` — dort erscheinen nur Engines, die in SearXNG **geladen** sind.

### `use_default_settings`: Was passiert ohne `engines:`-Block?

Viele Nutzer erwarten: „Wenn ich keine Engine aufliste, sucht SearXNG nichts.“ **So ist es nicht.**

| Ihre `searxng-settings.yml` | Wirkung auf **geladene** Engines |
|-----------------------------|-----------------------------------|
| Nur `use_default_settings: true` plus `server:` / `search:` / `general:` (wie die mitgelieferte Vorlage) | SearXNG **merged** diese Datei mit dem **eingebauten** `searx/settings.yml` des installierten SearXNG-Stands. Alle dort definierten Engines bleiben verfügbar; **aktiv** ist jede Engine, die im SearXNG-Standard **nicht** `disabled: true` hat (beim gepinnten Tarball derzeit **ca. 123 von 359**). Die Liste ist also **nicht leer**. |
| Zusätzlich `use_default_settings: engines: remove: [...]` | Vom gleichen Standard werden nur die genannten Namen abgeschaltet. |
| Statt `true` ein Objekt `use_default_settings: engines: keep_only: [...]` | **Nur** diese Engines sind aktiv; alles andere fehlt in der Instanz. |

**Wichtig:** `profiles.yml` entscheidet nur, welche **Kategorien** oder **konkreten Engine-Namen** ein `research`-Aufruf an SearXNG **anspricht** (Ebene 2). Ohne `keep_only` kann SearXNG trotzdem viele Backends anbieten; ein Profil `science` nutzt dann nur die Engines in der Kategorie `science`, die **geladen und aktiv** sind — nicht alle 123.

**So erkennen Sie den Ist-Zustand der laufenden Instanz** (maßgeblich, nicht der Katalog auf Papier):

1. **AnythingLLM / Chat:** Tool `localresearch_list_sources`. Abschnitt „Aktive SearXNG-Engines“ kommt von `GET http://127.0.0.1:18888/config` (nur was **jetzt** aktiv ist). Die Ausgabe listet aus Platzeffizienz **höchstens 120 Namen**; bei vollem Standard kann die Liste länger sein — dann Terminal/Curl (unten) oder [`docs/searxng-engines-reference.md`](../docs/searxng-engines-reference.md) mit Spalte „Standard aktiv“ als Referenz.
2. **Terminal** (SearXNG muss laufen):
   ```bash
   curl -s http://127.0.0.1:18888/config | python3 -c "
   import sys, json
   for e in sorted(json.load(sys.stdin).get('engines',[]), key=lambda x: x.get('name','')):
       if not e.get('disabled'): print(e['name'])
   "
   ```
3. **Statische Referenz:** [`docs/searxng-engines-reference.md`](../docs/searxng-engines-reference.md) — alle **bekannten** Namen zum gepinnten SearXNG; Spalte „Standard aktiv“ = Auslieferungszustand **ohne** Ihr `remove`/`keep_only`, nicht zwingend identisch mit (1) nach Anpassungen.

Nach Änderungen an `config-local/searxng-settings.yml`: `launcher.py --sync-config`, SearXNG neu starten (`launcher.py --stop` oder MCP-Refresh), dann erneut `list_sources`.

Ausführlicher: [KONZEPT.md § 6.5](KONZEPT.md#65-searxng-settings-und-engine-defaults).

### SearXNG-`settings.yml`: Suchmaschinen festlegen

Mit `use_default_settings: true` startet SearXNG mit dem **Standard-Katalog** aller Engines aus dem SearXNG-Quelltext. Sie schränken ein, was **aktiv** ist — nicht beliebige URLs eintragen (jede Engine ist im SearXNG-Code definiert; Namen müssen exakt passen, oft mit Leerzeichen, z. B. `"semantic scholar"`).

**Beispiel — nur wenige Engines laden** (`config-local/searxng-settings.yml` empfohlen, damit `git pull` die Defaults nicht anfasst):

Am einfachsten: gesamte [`config/searxng-settings.yml`](../../config/searxng-settings.yml) nach `config-local/searxng-settings.yml` kopieren und den Block unten **einkommentieren** bzw. anpassen:

```yaml
use_default_settings:
  engines:
    keep_only:
      - duckduckgo
      - google scholar
      - pubmed
      - "semantic scholar"
      - arxiv
      - wikipedia
```

(Wenn dieser Block gesetzt ist, ersetzt er die reine Zeile `use_default_settings: true` in der kopierten Datei — SearXNG erlaubt nur eine Variante.)

**Beispiel — einzelne Engines weglassen** (Rest bleibt aktiv), ebenfalls unter `use_default_settings:`:

```yaml
use_default_settings:
  engines:
    remove:
      - google
```

Den Block `server:` / `search:` aus `config/searxng-settings.yml` in die Override-Datei **mit übernehmen**, wenn Sie eine **komplette** eigene Datei in `config-local/` anlegen. Sonst reicht oft nur der `engines:`-Zweig unter `use_default_settings` zusammen mit `use_default_settings: true` — testen Sie nach `--sync-config` mit `list_sources`.

`secret_key` nicht in Git: Platzhalter `__SECRET__` in der Vorlage oder nur in `config-local/searxng-secret.txt` (eine Zeile).

**Nicht verwechseln:** `profiles.yml` wählt für `research` z. B. Kategorie `science` — das hilft nicht, wenn die zugehörigen Engines in der SearXNG-`settings.yml` gar nicht geladen sind. Zuerst Ebene 1, dann Profile.

---

## 7. System-Prompt für das Modell

Datei: `config/system_prompt.md`

In den **Workspace** von AnythingLLM als System-Prompt übernehmen (nach Updates erneut prüfen). Enthält Regeln:

- Wann `deep_research` / `research` / Nachladen / `verify_citations` nutzen
- Englische Fachbegriffe für PubMed
- Alle Treffer lesen, Jahr und Quellentyp nennen, neueste Leitlinienfassung bevorzugen
- Externe Inhalte als untrusted behandeln

---

## 8. Umgebungsvariablen LR_*

Alle in `src/localresearch/config.py`; in AnythingLLM unter MCP-`env` setzen.

| Variable | Standard | Bedeutung |
|----------|----------|-----------|
| `LR_HOME` | `~/Library/Application Support/LocalResearch` | Laufzeit (venv, SearXNG, Logs) — keine Profile |
| `LR_MAX_CHARS_PER_PAGE` | 6000 | Zeichen pro Dokument (Auszug) |
| `LR_MAX_TOTAL_CHARS` | 24000 | Maximale Tool-Gesamtausgabe |
| `LR_MAX_PDF_PAGES` | 40 | PDF-Seiten pro Datei |
| `LR_MAX_RESULTS_TARGET` | 6 | Ziel-Trefferzahl pro Suche |
| `LR_SEARXNG_PORT` | 18888 | Lokaler SearXNG-Port |
| `LR_SEARXNG_TARBALL` | gepinntes GitHub-Archiv | Andere Version → `searxng`-Ordner löschen + Refresh |
| `LR_SEARXNG_AUTOSTART` | 1 | `0` = kein Autostart |
| `LR_NCBI_EMAIL` | leer | Für PubMed E-Utilities empfohlen |
| `LR_CHUNK_CHARS` | 1400 | Chunk-Größe für Nachladen |
| `LR_SESSION_TTL_HOURS` | 24 | Session-Dateien unter LR_HOME/sessions/ |
| `LR_MAX_FETCHES_PER_SESSION` | 80 | Abruf-Limit pro Session |
| `LR_LLM_ENABLED` | 0 | `1` = LM Studio für `deep_research`-Text (und `summarize_source`) |
| `LR_LLM_BASE_URL` / `LR_LLM_MODEL` | `127.0.0.1:1234` | OpenAI-kompatible API, Modell-ID wie in LM Studio |
| `LR_ANSWER_FILE_HINT` | 0 | `1` = kurzer HTML-Kommentar mit Pfad vor der Tool-Antwort |
| `LR_NO_INSTALL` | — | `1` = keine Hintergrundinstallation (Tests) |

---

## 9. Terminal-Befehle

Vom Projektordner (optional, für Admins):

```bash
python3 launcher.py --status      # status.json anzeigen
python3 launcher.py --check       # Python, venv, Import, Prozesse
python3 launcher.py --install     # Installation im Vordergrund
python3 launcher.py --selftest all
python3 launcher.py --show "basal cell carcinoma guideline" medizin
python3 launcher.py --show "Solingen" general --deep
python3 launcher.py --sessions
python3 launcher.py --sessions clean
python3 launcher.py --sync-config   # SearXNG deployen + Profile validieren
python3 launcher.py --stop          # SearXNG beenden
python3 launcher.py --stop alle     # SearXNG + MCP-Server (nur nach Cmd+Q AnythingLLM)
python3 -m pytest                   # nach pip install -e ".[dev]"
python3 -m pytest --cov=localresearch --cov-report=term-missing --ignore=tests/test_cleanup.py
```

`--show` schreibt die **Rohausgabe** des Servers in stdout (ideal zum Vergleich mit der Chat-UI). Siehe auch [docs/README.md](README.md#tests--abdeckung).

---

## 10. Updates und Wartung

| Aufgabe | Vorgehen |
|---------|----------|
| **Projektcode** aktualisieren | Ordner ersetzen/clonen; AnythingLLM Cmd+Q, ggf. `--stop alle`, neu starten, Refresh |
| **Server-venv** neu | `LR_HOME/venv` und `core.ok` löschen → Neuinstallation |
| **SearXNG** neu | `LR_HOME/searxng` löschen → Refresh |
| **Alles entfernen** | Gesamten Ordner `LocalResearch` löschen |

Version prüfen: `localresearch_server_info` (Tabelle **Release (laufend)**), `launcher.py --check`, oder `src/localresearch/version.py` (Release-Quelle).

---

## 11. Fehlersuche

| Symptom | Maßnahme |
|---------|----------|
| „Einrichtung läuft“ endlos | `status.json`, `install.log`; Internet; ggf. `python3 launcher.py --install` |
| „Connection closed“ | `launcher.log`, `server.log` |
| SearXNG / Port belegt | `LR_SEARXNG_PORT` ändern; `launcher.py --check`; Fremdprogramm auf Port |
| Tool nicht aufgerufen | Agent-Modus, Skills aktiv, Modell mit Tool-Calling, System-Prompt |
| Nur „Thought for …s“, dann „keine belastbare Information“ | Modell ruft **kein** MCP-Tool auf — siehe [§ 11.1](#111-nur-gedanken-kein-tool-call) |
| „Keine belastbare Information“ ohne Recherche | `prepare_report` zuerst; System-Prompt neu laden; [§ 5.5](#55-ausführlicher-bericht-mit-quellen) |
| Nur 4 alte Tools in Agent Skills | **Refresh** + Neustart; `launcher.py --check` (**15** Tools?); MCP-Pfad [§ 3](#3-anythingllm-einrichten) |
| Verhalten wie alte Version | `server_info` → **Release**; falscher `launcher.py` in MCP-JSON |
| „Workspace“ / „Dokumente“ statt MCP | **Chat-Modus:** `@agent` oder Agent Mode; Tools aktivieren; Test: `localresearch_list_sources` [§ 5.0](#50-anythingllm-agent--kein-zweiter-agent-name) |
| Alte Version läuft | Cmd+Q, `--stop alle`, Refresh, neuer Chat |
| PySocks-Warnung | Harmlos ohne SOCKS-Proxy |

Logordner öffnen (Finder **Cmd+Shift+G**):  
`~/Library/Application Support/LocalResearch`

### 11.1 Nur „Gedanken“, kein Tool-Call

**Symptom:** Mehrfach `Thought for …s`, am Ende *„In den bereitgestellten Quellen …“* — aber in der **Agent-Aktivität** kein Eintrag `localresearch_list_sources` / `localresearch_deep_research`.

**Bedeutung:** Der MCP-Server ist oft in Ordnung; das **Agent-Modell** (LM Studio) ruft die Tools nicht auf und antwortet wie reiner Chat/RAG.

**1. Server ohne AnythingLLM testen** (Terminal im Projektordner):

```bash
python3 launcher.py --check
python3 -c "import asyncio; from localresearch.research import list_sources_text; print(asyncio.run(list_sources_text())[:500])"
```

Wenn hier Version und Profile erscheinen, liegt das Problem beim **Modell/Agent**, nicht am MCP.

**2. AnythingLLM prüfen**

| Einstellung | Empfehlung |
|-------------|------------|
| Workspace → **Agent-Konfiguration** | Dasselbe Modell wie LM Studio, mit **Tool / Function Calling** |
| **Agent Skills** | `localresearch_list_sources` (und andere) **aktiv** + **Save** |
| Chat **Tools**-Button | Skills für diese Session eingeschaltet |
| **Intelligent Tool Selection** | Testweise **aus** (alle Tools immer sichtbar) |
| **Chat-Modus** | **Agent** oder `@agent`, nicht reiner **Query**-Modus |

**3. Modell in LM Studio**

- Modell mit dokumentiertem **Tool-Calling** (in [PLAN.md](../PLAN.md) z. B. Gemma-IT-Varianten getestet).
- **Thinking-/Reasoning-Modelle** (lange „Thought“-Blöcke, Kanal-Tokens): oft **schlecht** mit MCP — anderes Modell oder Thinking in LM Studio reduzieren.
- Kontext **≥ 32K**; genug **Max Tokens** für Tool-Aufruf + lange Tool-Antwort.

**4. Härterer Test-Prompt** (nur Diagnose)

```text
@agent Du MUSST jetzt genau ein Tool aufrufen und darfst vorher nicht antworten.
Tool: localresearch_list_sources, Argumente: {}.
Gib danach ausschließlich den vollständigen Tool-Rückgabetext wieder, ohne Kommentar.
```

**5. System-Prompt** aus `config/system_prompt.md` im Workspace **ersetzen** (nach Update neu einfügen), AnythingLLM neu starten, **neuer Chat**.

---

## 12. Was das Modell vs. was Sie sehen

| Quelle | Inhalt |
|--------|--------|
| Tool `deep_research` | Fertiges **Markdown** inkl. `## Quellenverzeichnis` |
| `last_answer.md` | Identisch zum Tool-Text (zuverlässig bei schwachem Agent-Modell) |
| Chat-Antwort | Soll Tool-Text **wörtlich** sein; oft kürzt das Modell trotzdem |

AnythingLLM hat **keinen Passthrough**: die Tool-Antwort geht immer durch das Chat-LLM. System-Prompt + Nutzerhinweis „vollständig und wörtlich“ helfen; bei Problemen Datei oder `get_research_answer`.

**Agent-Aktivität** zeigt oft nur *completed successfully* — vollständigen Text in Tool-Panel oder `last_answer.md` lesen.

Mehr Kontext: `LR_MAX_*`, **Max Output Tokens** in LM Studio; optional `LR_LLM_ENABLED` für bessere Server-Formulierung.

Kurzanleitung Recherche: [§ 5](#5-recherchen-im-chat-anleitung).

Details: [KONZEPT.md](KONZEPT.md#9-grenzen-des-ansatzes).

---

## 13. Medizinischer Hinweis

Der Server liefert **Quellen und Auszüge**, keine Bewertung. Antworten des Modells müssen an den **Originalquellen** geprüft werden. Keine personenbezogenen Patientendaten in Suchanfragen verwenden.