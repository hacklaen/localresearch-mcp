# Anleitung: Installation und Bedienung

## Inhaltsverzeichnis

1. [Voraussetzungen](#1-voraussetzungen)
2. [Schnellinstallation macOS ohne Terminal](#2-schnellinstallation-macos-ohne-terminal)
3. [AnythingLLM einrichten](#3-anythingllm-einrichten)
4. [Erster Start und Hintergrundinstallation](#4-erster-start-und-hintergrundinstallation)
5. [Tools im Chat nutzen](#5-tools-im-chat-nutzen) (inkl. [Was SearXNG macht](#was-searxng-in-diesem-projekt-macht))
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

   `@agent Rufe das Tool localresearch_list_sources auf und gib die Rückgabe unverändert wieder.`

Tool-Namen haben das Präfix `localresearch_` (Servername in der JSON-Config).

---

## 5. Tools im Chat nutzen

| Tool | Wann | Parameter |
|------|------|-----------|
| `localresearch_list_sources` | Profile/Engines anzeigen | — |
| `localresearch_research` | Aktuelle Fakten, Leitlinien, Studien | `queries`, `profile`, optional `urls`, `engines`, `categories` |
| `localresearch_fetch_page` | Eine URL vollständiger lesen | `url` |
| `localresearch_sync_local_config` | SearXNG nach LR_HOME deployen + Profile validieren (nur wenn gewünscht) | `confirm: true` |

**Beispiel-Prompts (Deutsch):**

- „`@agent` Recherchiere mit Profil `medizin` und englischer PubMed-Anfrage: basal cell carcinoma treatment guideline.“
- „Nutze `localresearch_research` mit `profile=news` für aktuelle Meldungen zu …“

**Limits (Standard):** bis 3 Suchanfragen, bis 3 direkte URLs, ~6 Treffer pro Suche — siehe [Umgebungsvariablen](#8-umgebungsvariablen-lr_).

**Keine Patientendaten** oder vertraulichen Inhalte in `queries` eintragen.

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

- Wann `research` / `list_sources` nutzen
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
python3 launcher.py --sync-config   # SearXNG deployen + Profile validieren
python3 launcher.py --stop          # SearXNG beenden
python3 launcher.py --stop alle     # SearXNG + MCP-Server (nur nach Cmd+Q AnythingLLM)
python3 -m pytest                   # nach pip install -e ".[dev]"
```

`--show` schreibt die **Rohausgabe** des Servers in stdout (ideal zum Vergleich mit der Chat-UI).

---

## 10. Updates und Wartung

| Aufgabe | Vorgehen |
|---------|----------|
| **Projektcode** aktualisieren | Ordner ersetzen/clonen; AnythingLLM Cmd+Q, ggf. `--stop alle`, neu starten, Refresh |
| **Server-venv** neu | `LR_HOME/venv` und `core.ok` löschen → Neuinstallation |
| **SearXNG** neu | `LR_HOME/searxng` löschen → Refresh |
| **Alles entfernen** | Gesamten Ordner `LocalResearch` löschen |

Version prüfen: `python3 launcher.py --check` (erste Zeile), Tool `list_sources` (erste Zeile: `localresearch-mcp 1.0.0`), oder `src/localresearch/version.py` (einzige Quelle beim Release).

---

## 11. Fehlersuche

| Symptom | Maßnahme |
|---------|----------|
| „Einrichtung läuft“ endlos | `status.json`, `install.log`; Internet; ggf. `python3 launcher.py --install` |
| „Connection closed“ | `launcher.log`, `server.log` |
| SearXNG / Port belegt | `LR_SEARXNG_PORT` ändern; `launcher.py --check`; Fremdprogramm auf Port |
| Tool nicht aufgerufen | Agent-Modus, Skills aktiv, Modell mit Tool-Calling, System-Prompt |
| Alte Version läuft | Cmd+Q, `--stop alle`, Refresh, neuer Chat |
| PySocks-Warnung | Harmlos ohne SOCKS-Proxy |

Logordner öffnen (Finder **Cmd+Shift+G**):  
`~/Library/Application Support/LocalResearch`

---

## 12. Was das Modell vs. was Sie sehen

- Das Tool liefert einen **langen Klartext** (mit Auszügen und `[…]`).
- Die **Chat-Antwort** ist fast immer eine **Zusammenfassung** durch das LLM.
- In AnythingLLM: **Agent-Aktivität aufklappen** für Tool-Schritte; Rohausgabe mit `--show` vergleichen.
- Mehr Kontext: höhere `LR_MAX_*` und ausreichend **Max Output Tokens** in LM Studio.

Details: [KONZEPT.md](KONZEPT.md#9-grenzen-des-ansatzes).

---

## 13. Medizinischer Hinweis

Der Server liefert **Quellen und Auszüge**, keine Bewertung. Antworten des Modells müssen an den **Originalquellen** geprüft werden. Keine personenbezogenen Patientendaten in Suchanfragen verwenden.