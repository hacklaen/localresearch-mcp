# Projektplan: Lokaler Recherche-MCP-Server (Arbeitstitel "localresearch-mcp")

Stand: 06.12.2026 | Version: 1.2 (Plan) / **Release 1.0.0** | Status: Paket **1.0.0** (83 Unit-Tests ok). Konfiguration in `config/` + `config-local/`, WikiDoc, Profil `medizin`, `deploy_config` / `--sync-config`, Versionsanzeige über `version.py`, `list_sources`, `--check`, MCP `serverInfo`.

## 1. Ziel
Ein eigener MCP-Server in Python, der einem lokalen LLM (LM Studio) in AnythingLLM verlässliche Recherche im Internet und in
Wissensquellen ermöglicht – ohne externen Server, ohne API-Schlüssel, ohne Cloud-KI.
Ein Nutzer bringt den Server OHNE sichtbares Terminal zum Laufen: Python per Finder (python.org-.pkg); der MCP-Server richtet sich
und SearXNG (als separates Projekt) selbst ein. Die durchsuchten Quellen sind per Profildatei und per Aufrufparameter anpassbar.
Anlass: c't 2026, Heft 23, "Zukunftswissen" (deterministischer Such-Proxy mit SearXNG).

## 2. Umgebung
- Mac, Apple M5, 32 GB Unified Memory, macOS 27
- AnythingLLM (Desktop, MCP ab v1.8.0), Backend: LM Studio (lokaler Server, Port 1234)
- Modell: mit zuverlässigem Tool-Calling, ca. 27–31B, Kontext >= 32K (im Test: gemma-4-26b-a4b-it-qat-mlx)
- Nutzer: Arzt (Dermatologie/Teledermatologie) -> keine Patientendaten in Suchanfragen
- Praxis-Setup des Nutzers: Projekt unter /Users/tom/ai-models/mcp/localresearch-mcp, Startbefehl /usr/local/bin/python3 (Python 3.15.2), mcp 2.x

## 3. Kernidee aus dem Artikel
- Recherche NICHT dem Modell überlassen (kleine Modelle scheitern an mehrstufigen Toolketten).
- Deterministisch: feste Pipeline: suchen -> deduplizieren -> ranken -> Volltext holen -> bereinigen -> auszugsweise kürzen -> mit Datum und Quellen zurückgeben.
- Über MCP: EIN Haupttool `research`; Auslösung in AnythingLLM über `@agent` + klare Tool-Beschreibung/System-Prompt
  (MCP = Modell ruft Tool auf, daher nicht 100 % deterministisch). AnythingLLM nennt Tools mit Servernamen-Präfix (localresearch_research ...)
  und die Tools müssen unter Agent Skills aktiviert sein.
- Grenze des Ansatzes: Die Auswertung der Treffer macht weiterhin das Modell (beobachtet: veraltete Fassung gewählt, Widerspruch ignoriert).

## 4. Architektur
AnythingLLM --(stdio, MCP)--> launcher.py (nur Standardbibliothek, python.org-Python)
  - Server-Umgebung fertig UND importierbar -> exec des echten Servers im venv (<LR_HOME>/venv): localresearch.server (stderr -> server.log)
  - sonst -> MCP-Stub (mit Fehler-/Statustext) + ggf. Hintergrundinstallation
Echter Server (Prozess 1):
  - Tools: `research(queries[], urls[], profile, engines[], categories[])`, `fetch_page(url)`, `list_sources()` (nur lesend)
  - MCP-SDK-Kompatibilität: Import `mcp.server.fastmcp.FastMCP` (SDK 1.x), Fallback `mcp.server.mcpserver.MCPServer` (SDK 2.x)
  - Quellenmodule: searxng_adapter (HTTP/JSON), wikipedia (API), pubmed (NCBI E-Utilities)
  - profiles.py: Profile aus profiles.yml, Validierung, Aufbau der Quellenliste
  - Pipeline: dedup, keyword_filter, fetch, extract, excerpt, format
  - Sicherheit: SSRF-Schutz, robots.txt, Größen-/Zeitlimits, Injection-Hinweis
SearXNG (Prozess 2, eigenes Projekt/venv unter <LR_HOME>/searxng, gestartet über sources/sx_runner.py) <--HTTP/JSON 127.0.0.1:18888-- searxng_adapter
LM Studio (Port 1234) bleibt unabhängig; der MCP-Server spricht nicht mit dem LLM.

### 4.1 Selbstinstallation und Robustheit (Launcher)
Problem: AnythingLLM startet MCP-Server nur mit einem lokal vorhandenen Befehl und installiert nichts selbst; die Erst-Installation
dauert Minuten (Timeout-Risiko). Lösung: `launcher.py` ist der einzige Eintrag in der MCP-Konfiguration.
1. Prüfen: core_ready und sx_ready; Profile aus `config/` bzw. `config-local/`; SearXNG-`settings.yml` per deploy_config nach LR_HOME.
2. Falls etwas fehlt und keine Installation läuft: Hintergrundprozess `launcher.py --install` (eigene Session, ohne Terminal; Sperre `install.lock` mit PID).
3. Server-Umgebung fertig: Importtest (`import mcp, httpx, yaml, trafilatura, pypdf, localresearch.server` im venv-Python);
   bei Erfolg: veralteten Fehler "Server-Umgebung" in status.json löschen, dann `os.execve` in den echten Server (stderr in server.log);
   bei Fehler bleibt der Stub aktiv und nennt den Fehler im Tool-Ergebnis (status=failed, nur wenn keine Installation läuft).
4. Stub (JSON-RPC über stdio): initialize, tools/list (research, fetch_page, list_sources), tools/call (Statusmeldung mit Schritt/Fehler/Logpfad), ping.
5. Ein Absturz des Launchers selbst wird in launcher.log protokolliert; der Stub meldet dann den Traceback (statt "Connection closed").
6. Nach Abschluss: AnythingLLM mit Cmd+Q beenden, neu starten, Refresh, neuer Chat.
Installationsschritte (`--install`, idempotent, `status.json`, `install.log`):
- venv `<LR_HOME>/venv` mit sys.executable; pip install mcp, httpx, trafilatura, pypdf, pyyaml; danach Importtest.
- SearXNG: Tarball per `/usr/bin/curl` (kein git/Xcode), sichere Extraktion (Pfadprüfung, Symlinks verworfen) nach `<LR_HOME>/searxng/src`;
  eigenes venv `<LR_HOME>/searxng/venv`; Build-Pakete + requirements.txt + `pip install --no-build-isolation -e`; `settings.yml` aus Vorlage mit eigenem secret_key.
Update SearXNG: Ordner `<LR_HOME>/searxng` löschen + Refresh. Server-Umgebung neu aufbauen: `venv` und `core.ok` löschen + Neustart. Entfernen: Ordner `<LR_HOME>` löschen.
Terminal-Optionen: `--install`, `--status`, `--check` (Python, Zustand, Importtest, laufende Prozesse), `--selftest`, `--show "Anfrage" [Profil]`, `--stop [alle]`.
Logs in <LR_HOME>: status.json, install.log, launcher.log, server.log, searxng/searxng.log.

### 4.2 SearXNG-Integration
- SearXNG-Code liegt NICHT im Projekt-`src/`, wird nicht importiert, sondern läuft als eigener Prozess aus `<LR_HOME>/searxng/` (Start: `sx_runner.py <PID>` -> `searx.webapp`).
- `sources/searxng_adapter.py` kapselt alles SearXNG-Spezifische; Start bei Bedarf nur, wenn `sx.ok` vorhanden; Abfrage über `/search?format=json`, Engine-/Kategorieliste über `/config`.
- Port: Standard 18888 (LR_SEARXNG_PORT; MCP-Konfiguration "env"). Der Server schreibt beim Start `searxng/settings.runtime.yml` (Kopie der settings.yml mit Port und bind_address 127.0.0.1);
  die erzeugte settings.yml bleibt unverändert.
- Erkennung von Fremddiensten: Als SearXNG gilt nur eine Antwort mit HTTP 200 und gültigem JSON mit Schlüssel "results". Ist der Port belegt, aber keine SearXNG-Antwort da,
  meldet der Server das (Hinweis LR_SEARXNG_PORT). Beendet sich SearXNG sofort oder antwortet nach 40 s nicht, steht ein Log-Auszug im Tool-Ergebnis.
  Auslöser: Port 8888 antwortete beim Nutzer auf alle Pfade mit "OK" (Fremdprogramm); später lauschte dort niemand mehr, die Ursache blieb ungeklärt.
- Beim Nutzer geladene Engines u. a.: pubmed, europepmc, semantic scholar, arxiv, google scholar, duckduckgo, google cse, reuters; Kategorien u. a. general, science, scientific publications, news.
  Ob die Kategorie general ausreichend Websuchmaschinen enthält, ist ungeprüft (keine eigene bing/brave-Websuche in der Liste, nur duckduckgo/google cse sichtbar).
- Warum eigener Prozess: keine stabile Bibliotheks-API; getrennte venvs; nur die JSON-Schnittstelle muss stabil bleiben.
- Konfiguration vs. Code: settings.yml bestimmt, welche Engines GELADEN sind (disabled/inactive, `remove`/`keep_only`); Parser stecken im Code (`searx/engines/`).
- Tarball-Stand = "master vom Installationstag" (Datum in `<LR_HOME>/searxng/.source`), nicht per Commit gepinnt.

### 4.3 Quellenauswahl
1. Geladene Engines: `<LR_HOME>/searxng/settings.yml` (Vorlage config/searxng-settings.yml). Für Fortgeschrittene.
2. Profile: `config/profiles.yml` + optional `config-local/profiles.yml` (Overrides). Deploy: `--sync-config` (SearXNG nach LR_HOME).
   Quellentypen: `wikipedia` (lang), `pubmed` (prefer), `searxng` (categories und/oder engines, lang).
   Mitgeliefert: general, wiki, medizin, medical, science, news, deutsch (+ WikiDoc in medizin/medical).
3. Aufrufparameter: `research(profile=..., engines=[...], categories=[...])`. engines/categories ERSETZEN die SearXNG-Einträge des Profils; PubMed/Wikipedia bleiben.
Validierung: Namen nur [A-Za-z0-9 ._+-], max. 60 Zeichen, max. 10 Namen; Abgleich mit SearXNGs `/config` (sonst nur formale Prüfung + Hinweis);
Profilname muss existieren; unbekannte Quellentypen werden abgelehnt; YAML nur per safe_load; PubMed-`prefer` wird wie Namen geprüft (verhindert Einschleusen in die Abfrage).
Es gibt KEIN Tool zum Ändern von Konfigurationsdateien; `list_sources` ist rein lesend. Optional später: lokaler Editor nur für profiles.yml.
Ungeprüft: ob SearXNG `engines=` auch für `disabled` Engines akzeptiert; Schreibweise von Engine-Namen mit Leerzeichen.

### 4.4 PubMed-Qualität (v0.3.4, beim Nutzer bestätigt)
Beobachtung (Test "Basalzellkarzinom Therapie", deutsche Anfrage): Treffer 2 hatte den Titel "[Not Available]", Treffer 3 war eine Fallserie mit schwacher Evidenz.
Maßnahmen: Originaltitel (VernacularTitle); standardmäßig zuerst Suche mit Publikationstypen Practice Guideline, Guideline, Systematic Review, Meta-Analysis, Review und Auffüllen mit normalen Treffern
(konfigurierbar mit `prefer`); Publikationstyp und Abstract-Hinweis im Text; englische Suchbegriffe über Tool-Beschreibung und System-Prompt.
Ergebnis beim Nutzer (englische Anfrage, Profil medizin): Treffer 1 war das Leitlinien-Update 2023 (Practice Guideline, Review), Treffer 4 die Fassung 2019, Treffer 5 die AAD-Leitlinie 2018.
Offen: Volltext aus PubMed Central/Leitlinienregister (AWMF) als Quelle; Evidenzstufen.

### 4.5 Aufräumen von Prozessen (v0.3.4, beim Nutzer bestätigt)
Schichten: (1) Server beendet SearXNG bei Ende/SIGTERM/SIGHUP/Verlust des Elternprozesses; (2) `sx_runner.py` beendet sich selbst, wenn der Elternprozess wechselt (Prüfung alle 2 s, `LR_WATCH_INTERVAL`);
(3) `launcher.py --stop [alle]` und `--check`. Bewusst nicht beendet: die Hintergrundinstallation.
Beobachtung: Mit v0.3.3 gestartete Terminal-Tests ließen SearXNG laufen (Auslöser dieser Maßnahme); nach v0.3.4 war nach Cmd+Q von AnythingLLM binnen 5 s nichts mehr aktiv.

### 4.6 Auszüge statt Anfangs-Kürzung (v0.3.5)
Beobachtung (Ausgabe `--show`, 17 Treffer, ca. 48.000 Zeichen): Lange Dokumente wurden am Anfang abgeschnitten (6000 Zeichen); bei der Leitlinie als PDF blieben nur Autorenliste und Abstract übrig, die Empfehlungen fehlten.
Außerdem: Eine Bot-Schutzseite (Anubis, "Dein Browser wird geprüft") der S2k-Leitlinie 2023 kam als "Treffer" durch; PDFs wurden nur bis Seite 15 gelesen; pypdf schrieb Schriftwarnungen in die Ausgabe.
Maßnahmen:
- `pipeline.excerpt(text, query, n)`: Text in Absätze (<= 700 Zeichen) zerlegen, Absätze nach Treffern der Suchbegriffe (Wortstamm: erste 6 Zeichen) bewerten, den ersten Absatz immer behalten,
  die besten bis zum Budget (LR_MAX_CHARS_PER_PAGE, 6000) auswählen, in Originalreihenfolge ausgeben, Auslassungen mit […] kennzeichnen; ohne Suchbegriffe Rückfall auf Kürzung am Anfang.
- `fetch.looks_like_bot_page`: kurze Texte (< 4000 Zeichen) mit typischen Markern (Anubis, Proof of Work, Just a moment, Captcha, "Dein Browser wird geprüft", ...) werden verworfen; Hinweis "Seite nicht lesbar (Bot-Schutz)" im Ergebnis.
- PDF-Seiten bis `LR_MAX_PDF_PAGES` (40); pypdf-Warnungen unterdrückt.
- System-Prompt und Tool-Beschreibung: ALLE Treffer lesen; Art und Jahr nennen; neueste Fassung einer Leitlinie nutzen; Widersprüche (Zulassung, Behörde) benennen; Leitlinie von Patientenseiten trennen; bei "[…]" fetch_page nutzen.
Beobachtetes Modellverhalten (vor 0.3.5): Antwort zitierte nur zwei Quellen, wählte die Leitlinie 2019 statt des gelieferten Updates 2023, nannte PD-1-Therapie "in klinischen Studien", obwohl eine Quelle die FDA-Zulassung von Cemiplimab (2021) nennt, und führte eine Patienteninformation als "Review".
Offen/bekannt: Wikipedia-Treffer bei englischer Anfrage teils themenfremd (Brachytherapie, Nierenzellkarzinom); Gesamtausgabe bleibt lang (viele Treffer); Wirkung der Maßnahmen auf das Modell ungetestet.

## 5. Lizenz
- SearXNG: AGPL-3.0. Unser Repository: AGPL-3.0 (frei veröffentlicht); Copyright-Hinweise von SearXNG erhalten.
- Lose Kopplung (eigener Prozess, nur HTTP); AGPL ist trotzdem die einfache, sichere Wahl.
- Bei späterem Netzwerkdienst für Dritte (z. B. Telemedizin-Plattform): AGPL-Pflichten beachten.
- LICENSE im Projekt: GNU Affero GPL v3 (Volltext).

## 6. Parameter (Startwerte aus dem Artikel, für 32 GB angehoben; per LR_* änderbar)
MAX_SEARCHES 3 | MAX_URL_TRIGGERS 3 | MAX_URLS_TO_TRY 10 | MAX_RESULTS_TARGET 6 (Artikel: 5) | MAX_CHARS_PER_PAGE 6000 (Artikel: 3500; jetzt als Auszug) | MAX_PDF_PAGES 40 |
Timeout 10 s | nur HTTP 200 | min. 200 Zeichen | max. 5 MB | Keyword-Filter: Titeltreffer doppelt, Wörter < 4 Zeichen ignoriert, Treffer ohne Suchbegriff verworfen |
News-Signalwörter -> time_range=month | Tagesdatum im Ergebnis | Dedup ohne Tracking-Parameter | max. 10 Override-Namen | SEARXNG_PORT 18888 | PubMed: 5 Treffer je Anfrage, davon bis zu 3 bevorzugte Typen.

## 7. Sicherheit und Datenschutz
- Keine Patientendaten oder Vertrauliches in Suchanfragen (gehen an Suchdienste).
- SSRF-Schutz: nur http/https, private/lokale IPs blockiert, Redirects geprüft (DNS-Rebinding nicht vollständig abgedeckt).
- robots.txt beachten, ehrlicher User-Agent (Abweichung vom Artikel).
- Prompt-Injection: Ergebnis als "untrusted content" gekennzeichnet; System-Prompt (config/system_prompt.md).
- MCP-Server: keine Schreibrechte auf Konfiguration, keine Dateizugriffe, nur lesende/recherchierende Tools. Alle Dienste nur auf 127.0.0.1.
- Override-Parameter und profiles.yml werden validiert (siehe 4.3).
- PDFs: pypdf (max. 40 Seiten).
- Launcher lädt Code/Pakete aus dem Internet (github.com, PyPI): Tar-Extraktion mit Pfadprüfung; MCP-Server laufen mit den Rechten des Nutzers: nur vertrauenswürdigen Code einbinden.
- `--stop` beendet nur Prozesse, deren Befehlszeile zu SearXNG-Runner bzw. (mit "alle") zum MCP-Server passt.
- Medizinischer Hinweis: Der Server liefert Quellen, keine Bewertung; Antworten des Modells sind an den Quellen zu prüfen.

## 8. Tech-Stack
Python 3.11+ (empfohlen 3.13; 3.15.2 lief beim Nutzer), MCP-SDK 1.x oder 2.x (FastMCP/MCPServer), httpx, trafilatura, pypdf, pyyaml, pytest. Optional für Entwickler: uv.
Hinweis SDK 2.x: ersetzt httpx durch httpx2 (unser Code nutzt httpx eigenständig und listet es als Abhängigkeit); alternativ `mcp>=1.2,<2` pinnen.
Harmlose Warnung beim Start: urllib3 meldet fehlendes PySocks (SOCKS-Proxys), irrelevant ohne SOCKS.

## 9. Repository-Struktur
```
localresearch-mcp/
  launcher.py                   (Einstieg, Selbstinstallation, Importtest, MCP-Stub, Logs, --stop/--show)
  LICENSE (AGPL-3.0, Platzhalter), README.md, PLAN.md, pyproject.toml
  config/ profiles.yml (Vorlage), searxng-settings.yml (Vorlage), anythingllm_mcp_servers.example.json, system_prompt.md
  src/localresearch/ server.py, research.py, profiles.py, pipeline.py, fetch.py, security.py, config.py, models.py
    sources/ base.py, searxng_adapter.py, sx_runner.py, wikipedia.py, pubmed.py
  scripts/ smoke_test.py, show.py, configure_anythingllm.py (optional)
  tests/ test_pipeline.py, test_excerpt.py, test_profiles.py, test_pubmed.py, test_launcher.py, test_server_compat.py, test_searxng_adapter.py, test_cleanup.py
Daten (außerhalb): ~/Library/Application Support/LocalResearch/
  venv/, searxng/ (...), core.ok, status.json, logs — keine profiles.yml mehr
```

## 10. Meilensteine
- M1–M5 Grundgerüst, URL-Abruf + Sicherheit, Wikipedia/PubMed, SearXNG, Pipeline: [beim Nutzer bestätigt]
- M6 Update über Löschen des searxng-Ordners + Refresh: [umgesetzt, ungetestet]
- M7 Feinschliff: System-Prompt, Tool-Beschreibung, Parameter, Tests mit gewähltem Modell: [läuft; v0.3.5 erweitert]
- M8 Launcher mit Selbstinstallation und MCP-Stub: [bestätigt]
- M9 Quellenprofile, Override-Parameter, list_sources: [bestätigt (Profile, Kategorien, Engines); engines= im research-Aufruf offen]
- M10 Diagnose/Robustheit: Importtest, Logs, Absturz-Abfangen, `--check`: [bewährt]
- M11 mcp 2.x-Kompatibilität: [bestätigt]
- M12 SearXNG-Start robust (Port 18888, Fremddienst-Erkennung): [bestätigt]
- M13 PubMed-Qualität: [bestätigt]
- M14 Prozess-Aufräumen: [bestätigt]
- M15 Auszüge statt Anfangs-Kürzung, Bot-Seiten, PDF-Seiten, System-Prompt-Regeln (v0.3.5): [geschrieben, Unit-Tests ok; Bestätigung beim Nutzer offen]
- Offen: Qualität der Websuche (Kategorie general), Timeout-Verhalten von AnythingLLM, Test auf frischem Mac, Gesamtlänge der Ausgabe.
- Optional: Profile feinjustieren, Leitlinien-Quellen (AWMF), Editor für profiles.yml, Rollback beim SearXNG-Update, Versionsobergrenze für mcp, Filter für themenfremde Wikipedia-Treffer, Obergrenze für die Gesamtlänge.

## 11. Aufwand (Schätzung, nicht gemessen)
ca. 2–3 Tage für eine gute v1, plus Testzeit auf einem frischen Mac.

## 12. Risiken
- AnythingLLM-Startzeit/Timeout bei stdio-Servern unbekannt -> Stub antwortet sofort; Installation im Hintergrund.
- MCP-SDK-Hauptversion wechselt: Kompatibilitätsimport vorhanden. Notfalls `mcp>=1.2,<2` pinnen.
- Fremdprogramme auf lokalen Ports (beobachtet: 8888) -> eigener Port 18888, Erkennung und Meldung; Umstellung über LR_SEARXNG_PORT.
- Alte Prozesse nach Updates: nach Code-Änderung AnythingLLM mit Cmd+Q beenden; `--stop alle` und `--check` helfen (beobachtet: alte Version antwortete weiter).
- SearXNG-Start mit Python 3.15.2 und der aktuellen master-Version funktioniert beim Nutzer; neuere Versionen ungeprüft.
- Abstürze des echten Servers NACH dem Start sind nur in server.log sichtbar.
- Wheels (lxml/trafilatura, SearXNG-Abhängigkeiten): beim Nutzer (macOS, Python 3.15.2) ohne Compiler installiert; auf anderen Systemen ungeprüft.
- `/usr/local/bin/python3` muss existieren; `/usr/bin/python3` (Apple-Stub) NICHT verwenden.
- macOS-Rückfragen zum Dateizugriff (Dokumente/Downloads) -> Projektordner im Benutzerordner ablegen.
- Laufender Stub bleibt in alten Chats aktiv: nach Installation AnythingLLM vollständig neu starten und neuen Chat beginnen.
- Lokale Modelle ignorieren Tools oder erfinden Erklärungen (beobachtet) -> Tool-Ausführung im Chat prüfen (Tools waren zunächst deaktiviert), Tool-Namen mit Präfix nennen, System-Prompt, ggf. anderes Modell.
- Modell wertet Treffer unvollständig/veraltet aus (beobachtet, siehe 4.6) -> Prompt-Regeln; Ergebnisse fachlich prüfen; Server ersetzt keine Leitlinienrecherche.
- Auszugsauswahl kann relevante Absätze verfehlen (Stichwort-Heuristik); Kennzeichnung mit […]; fetch_page für Details.
- Bot-Schutz (Anubis/Cloudflare) blockiert einzelne Quellen (beobachtet: S2k-Leitlinie 2023 der Uni Mainz) -> Hinweis im Ergebnis; Alternativen über PubMed/andere Quellen.
- Ein Befehl für das Terminal wurde in den Chat eingegeben (--show): Befehle klar als "Terminal" kennzeichnen.
- SearXNG-Interna/Engine-Namen ändern sich -> eigener Prozess/JSON, `list_sources` zeigt aktuelle Namen.
- Suchmaschinen blockieren/ändern Format -> mehrere Engines, Fallback auf Wikipedia/PubMed.
- Kontext läuft voll -> Zeichenlimits. Prompt-Injection -> Kennzeichnung, keine schreibenden Tools.
- Ohne Terminal sind Fehler nur über Tool-Text und Logdateien sichtbar.
- AGPL-Pflichten bei späterer Weitergabe als Dienst.

## 13. Offene Entscheidungen
- [ ] Welches Modell in LM Studio (Tool-Calling-Test)?
- [ ] Welche weiteren Profile/Engines (Leitlinien, deutschsprachige Quellen, Europe PMC)?
- [ ] Python 3.13 festschreiben oder aktuelle Version zulassen (3.15.2 läuft bisher)?
- [ ] mcp-Version pinnen (`<2`) oder 2.x zulassen (läuft bisher)?
- [ ] Editor für profiles.yml gewünscht?
- [ ] AWMF-Leitlinienregister und PubMed Central als zusätzliche Quellen?
- [ ] Obergrenze für die Gesamtlänge der Ausgabe (z. B. 24.000 Zeichen)?
- [ ] Soll der Server später auch für die Telemedizin-Plattform dienen (AGPL)?
Entschieden: Python per python.org-Finder-Installer; Selbstinstallation durch Launcher; SearXNG als separates Projekt im Datenordner;
Quellen per profiles.yml + Aufrufparameter (mit Validierung), kein Tool zum Ändern von Konfigurationen.
Arbeitsregel: Nach jeder Code-Änderung wird IMMER das komplette Projekt als ZIP geliefert (nicht nur Einzeldateien).

## 14. Installation (macOS 27, Apple Silicon)
1. Python-.pkg von python.org/downloads/macos per Doppelklick installieren (Administratorpasswort).
2. Projektordner entpacken, in den Benutzerordner legen.
3. AnythingLLM > Agent Skills > MCP Servers > "Edit MCP config": JSON aus config/anythingllm_mcp_servers.example.json einfügen; Pfad zu launcher.py anpassen
   (Finder: Option + Rechtsklick > als Pfadname kopieren). Optional "env": {"LR_SEARXNG_PORT": "..."}.
4. `@agent` eingeben / Agent-Skills-Seite öffnen: Hintergrundinstallation (mehrere Minuten, Internet nötig).
5. Wenn Installation fertig: AnythingLLM mit Cmd+Q beenden, neu starten, Refresh, neuer Chat; MCP-Tools unter Agent Skills AKTIVIEREN.
   Test: `@agent Rufe das Tool localresearch_list_sources auf und gib die Rückgabe unverändert wieder.`
6. Bei Problemen: Tool-Meldung lesen; im Finder (Cmd+Shift+G) `~/Library/Application Support/LocalResearch` öffnen: status.json, install.log, launcher.log, server.log, searxng/searxng.log.
7. Quellen anpassen: `config-local/profiles.yml` oder `config/profiles.yml`; nach Update `--sync-config`.
8. LM Studio: lokalen Server starten, Modell laden, Kontext >= 32K; System-Prompt aus config/system_prompt.md im Workspace (nach Updates neu einfügen).
Update bei Code-Änderung: AnythingLLM mit Cmd+Q beenden, Projektordner durch das neue ZIP ersetzen (Daten in LocalResearch bleiben erhalten),
optional `python3 launcher.py --stop alle`, AnythingLLM neu starten, Refresh, neuer Chat; Version prüfen: src/localresearch/__init__.py.
Terminal (optional): `python3 launcher.py --install | --status | --check | --selftest sources|wiki|searxng|pubmed|derm|all | --show "Anfrage" [Profil] | --stop [alle]`, `python3 -m pytest`.
Komponenten: python.org-Python 3.11+ (empfohlen 3.13); curl/tar (in macOS); AnythingLLM >= 1.8.0; LM Studio. Nicht nötig: Docker, Node.js, Homebrew, uv, git, Xcode CLT (außer falls Pakete kompiliert werden müssten).

## 15. Änderungsprotokoll
- 05.12.2026 v0.1: Erster Plan (kein Docker, SearXNG als Subprozess, eigener Python-MCP-Server, AGPL-3.0).
- 05.12.2026 v0.2: Installationsabschnitt für macOS 27 ergänzt.
- 05.12.2026 v0.3: Abschnitt "Wie SearXNG integriert ist" ergänzt.
- 05.12.2026 v0.4: Finder-Weg über .command-Skripte (uv, Tarball) ergänzt.
- 06.12.2026 v0.5: Umstellung auf python.org-Python per Finder + Selbstinstallation durch launcher.py.
- 06.12.2026 v0.6: Quellenauswahl: profiles.yml, Parameter engines/categories mit Validierung, list_sources, pyyaml.
- 06.12.2026 v0.7: Launcher 0.3.1: Importtest, launcher.log/server.log, Absturz-Abfangen, `--check`.
- 06.12.2026 v0.8: Code 0.3.2: Kompatibilität mit MCP-SDK 2.x (MCPServer statt FastMCP); Arbeitsregel "immer komplettes ZIP".
- 06.12.2026 v0.9: Code 0.3.3: SearXNG-Port 18888, Fremddienst-Erkennung, settings.runtime.yml, Log-Auszug im Tool-Ergebnis, veralteten status.json-Fehler löschen.
- 06.12.2026 v1.0: Code 0.3.4: PubMed (Originaltitel, bevorzugte Publikationstypen, Typ-/Abstract-Hinweise), Prozess-Aufräumen (sx_runner, Signale, `--stop`), `--show`.
- 06.12.2026 v1.1: Code 0.3.5: Auszugsauswahl statt Anfangs-Kürzung, Bot-Schutzseiten verwerfen, PDF bis 40 Seiten, pypdf-Warnungen aus, erweiterter System-Prompt und Tool-Beschreibung (Art/Jahr, neueste Fassung, Widersprüche); Tests (62); Beobachtungen aus Live-Tests (Abschnitte 4.4–4.6, Risiken).
- 06.12.2026 **Release 1.0.0**: Konfiguration im Projekt (`config/`, `config-local/`), WikiDoc, Profil `medizin`, SearXNG-Engine-Referenz, `deploy_config`, zentrale Version (`version.py`, `list_sources`, `--check`, User-Agent, MCP `version=`); Tests (83).

## 16. Quellen
- c't 2026, Heft 23, "Zukunftswissen" (Dennis Schirrmacher)
- docs.anythingllm.com/mcp-compatibility (Desktop: Startsequenz, Befehlsverfügbarkeit, Konfiguration, Refresh)
- docs.python.org/3/using/mac.html (python.org-Installer)
- docs.searxng.org: Search API (categories, engines), settings.yml/engines (disabled, inactive, remove, keep_only)
- py.sdk.modelcontextprotocol.io/migration (MCP Python SDK v1 -> v2: FastMCP -> MCPServer, httpx2, snake_case)
- urllib3-Dokumentation, Advanced Usage (Warnung zu SOCKS/PySocks)
- NCBI E-Utilities (esearch/efetch), PubMed-Publikationstypen
- Peris et al., Eur J Cancer 2019;118:10-34 (EDF/EADO/EORTC-Leitlinie BCC) und Update 2023 (Testfall für Auswertung)
