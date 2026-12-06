# localresearch-mcp (v0.3.6)

Lokaler MCP-Server (Python) für AnythingLLM + LM Studio: deterministische Recherche über
SearXNG (eigener Prozess, ohne Docker), Wikipedia, PubMed und direkten URL-Abruf. Lizenz: AGPL-3.0.
**Dokumentation:** [docs/KONZEPT.md](docs/KONZEPT.md) (Architektur), [docs/GUIDE.md](docs/GUIDE.md) (Installation & Bedienung), interner Plan: [PLAN.md](PLAN.md).

## Installation ohne Terminal (macOS)
1. Python per Finder installieren: `.pkg` von python.org/downloads/macos laden, doppelklicken
   (empfohlen: Python 3.13; Python 3.15.2 lief beim Nutzer, die Pakete kamen ohne Compiler).
2. Diesen Ordner `localresearch-mcp` entpacken und in Ihren Benutzerordner legen.
3. In AnythingLLM: Agent Skills > MCP Servers > "Edit MCP config", Inhalt von
   `config/anythingllm_mcp_servers.example.json` einfügen und den Pfad zu `launcher.py` anpassen
   (Finder: Datei mit gedrückter Option-Taste Rechtsklick > "launcher.py" als Pfadname kopieren).
   Der Python-Pfad `/usr/local/bin/python3` muss existieren (python.org-Installer legt ihn an).
4. `@agent` im Chat eingeben oder die Agent-Skills-Seite öffnen: Der Server startet und richtet sich im Hintergrund selbst ein
   (mehrere Minuten, Internet nötig). Währenddessen meldet das Tool "Einrichtung läuft".
5. AnythingLLM mit Cmd+Q beenden, neu starten, Agent Skills > Refresh, neuen Chat beginnen. Die MCP-Tools müssen aktiviert sein.
6. Test: `@agent Rufe das Tool localresearch_list_sources auf und gib die Rückgabe unverändert wieder.`

Daten: `~/Library/Application Support/LocalResearch/` (Finder: Cmd+Shift+G)
- `status.json` (installing / ready / failed), `install.log` (Installation), `launcher.log` (Start/Abstürze), `server.log` (Fehler des Servers)
- `venv/` (Server-Umgebung), `searxng/` (SearXNG-Projekt, `searxng.log`), `profiles.yml` (Quellenprofile)
SearXNG aktualisieren: Ordner `searxng` löschen + Refresh (Installation lädt einen gepinnten Stand von GitHub; anderes Archiv: `LR_SEARXNG_TARBALL`). Server-Umgebung neu aufbauen: Ordner `venv` und Datei `core.ok` löschen + AnythingLLM neu starten.
Alles entfernen: Ordner `LocalResearch` löschen.

## Was das Modell zu sehen bekommt (Kürzung, neu in 0.3.5)
Rohausgabe ansehen: `python3 launcher.py --show "basal cell carcinoma treatment guideline" dermatologie` (Terminal, nicht im Chat).
- Lange Dokumente (Leitlinien als PDF/HTML) werden NICHT mehr nur am Anfang abgeschnitten: Der Server wählt die Absätze, die zu den Suchbegriffen passen
  (bis `LR_MAX_CHARS_PER_PAGE`, Standard 6000 Zeichen), und markiert Auslassungen mit […]. Der erste Absatz bleibt als Kontext erhalten.
  Wer mehr will: `LR_MAX_CHARS_PER_PAGE=12000` (MCP-Konfiguration, "env"); größere Texte belasten den Kontext des Modells.
- PDFs werden bis `LR_MAX_PDF_PAGES` (Standard 40) gelesen (vorher 15 Seiten).
- Bot-Schutzseiten ("Dein Browser wird geprüft", "Just a moment", Captcha) werden erkannt, verworfen und im Hinweis genannt.
- Für vollständigen Text einer Seite: Tool `fetch_page` (ein Dokument, gekürzt auf `LR_MAX_CHARS_PER_PAGE` vom Anfang; ohne Stichwort-Auszug, weil keine Suchanfrage mitgegeben wird), oder die URL im Browser öffnen.
- Gesamtausgabe aller Treffer ist auf `LR_MAX_TOTAL_CHARS` begrenzt (Standard 24.000 Zeichen); weitere Treffer werden im Hinweis genannt.
- Bei englischer Suchanfrage filtert die deutsche Wikipedia themenfremde Treffer (Stichwort-Treffer in Titel/Text).
- Hinweise des Modells beachten: Das Modell kann Treffer ignorieren oder falsch gewichten; prüfen Sie wichtige Aussagen in den Quellen.

## Keine Zombie-Prozesse
Beim Beenden von AnythingLLM endet der MCP-Server (Ende der Eingabe) und mit ihm SearXNG. Dafür sorgen drei Schichten:
1. Der Server beendet SearXNG bei normalem Ende, bei SIGTERM/SIGHUP und wenn der Elternprozess (AnythingLLM) verschwindet.
2. SearXNG startet über `sources/sx_runner.py`: Dieser Wrapper beendet sich selbst innerhalb von 2 s, sobald der MCP-Server nicht mehr lebt.
3. Aufräumen von Hand (Terminal): `python3 launcher.py --stop` beendet übrig gebliebene SearXNG-Prozesse;
   `python3 launcher.py --stop alle` beendet zusätzlich laufende MCP-Server (nur NACH dem Beenden von AnythingLLM nutzen).
   `python3 launcher.py --check` listet laufende Prozesse auf.
Beim Nutzer bestätigt: Nach Cmd+Q waren Server und SearXNG innerhalb von 5 s beendet. Die Hintergrundinstallation läuft absichtlich weiter.

## SearXNG-Port
SearXNG lauscht lokal auf Port **18888** (`LR_SEARXNG_PORT` ändert ihn). Bis v0.3.2 war es 8888; dieser Port war bei einem Nutzer von einem anderen Programm belegt.
Nur eine Antwort mit gültigem JSON und "results" gilt als SearXNG; fremde Dienste am Port werden im Tool-Ergebnis gemeldet.
Die erzeugte `searxng/settings.yml` bleibt unverändert; der Server schreibt beim Start `settings.runtime.yml` mit dem gewählten Port.

## PubMed
- Pro Anfrage werden zuerst Leitlinien, systematische Übersichten, Metaanalysen und Reviews gesucht (Publikationstypen), danach mit normalen Treffern aufgefüllt.
  Anpassbar in `profiles.yml` über `prefer: [...]`; `prefer: []` schaltet es ab. Gilt auch für eine bereits vorhandene `profiles.yml`.
- Fehlt der Titel ("[Not Available]"), wird der Originaltitel verwendet. Der Publikationstyp steht im Ergebnis ("Typ: Practice Guideline").
- Treffer ohne Abstract tragen den Hinweis "Kein Abstract in PubMed hinterlegt".
- PubMed ist englisch indexiert: Für medizinische Profile englische Suchbegriffe verwenden. Tool-Beschreibung und System-Prompt weisen das Modell darauf hin.

## System-Prompt und Tool-Beschreibung (neu in 0.3.5)
`config/system_prompt.md` im Workspace von AnythingLLM als System-Prompt einfügen (neu: Regeln zur Auswertung). Die Tool-Beschreibung enthält die wichtigsten Regeln ebenfalls:
Art und Jahr jeder Quelle nennen, bei mehreren Fassungen einer Leitlinie die neueste nutzen, Widersprüche (z. B. Zulassungen) mit Behörde benennen,
Leitlinienaussagen von Patientenseiten trennen. Bekannte Schwäche lokaler Modelle: Sie halten sich nicht immer daran.

## Fehlersuche
- "Connection closed": Launcher/Server abgestürzt -> `launcher.log` und `server.log` lesen.
- `No module named 'mcp.server.fastmcp'`: MCP-SDK 2.x; ab v0.3.2 unterstützt der Server SDK 1.x und 2.x.
- `list_sources` zeigt "SearXNG ist nicht verfügbar. Grund: ...": Der Grund steht im Text.
- Alte Version läuft noch: AnythingLLM mit Cmd+Q beenden, `launcher.py --stop alle`, neu starten (mit `--check` Prozesse prüfen); Version in `src/localresearch/__init__.py`.
- Tool meldet "Einrichtung läuft/abgeschlossen/fehlgeschlagen": `status.json` und `install.log` lesen, danach Neustart + Refresh.
- Befehle wie `--show` gehören ins Terminal, nicht in den Chat; im Terminal gerade Anführungszeichen " verwenden (keine typografischen).
- Warnungen im Terminal zu PySocks/SOCKS sind harmlos.

## Quellen festlegen
- **Profile:** `~/Library/Application Support/LocalResearch/profiles.yml` mit einem Texteditor bearbeiten
  (wird beim ersten Start aus `config/profiles.yml` kopiert, bleibt bei Updates erhalten; Änderungen gelten beim nächsten Aufruf).
  Mitgeliefert: general, wiki, medical, science, dermatologie, news, deutsch.
- **Pro Aufruf:** `research(..., profile="dermatologie")`; optional `engines=[...]` / `categories=[...]` ersetzen die SearXNG-Quellen des Profils.
  Beim Nutzer gelistet u. a.: Engines pubmed, europepmc, semantic scholar, arxiv, google scholar; Kategorien u. a. general, science, scientific publications, news.
- **Übersicht:** Tool `list_sources` (nur lesend).
- Welche Engines SearXNG lädt, steuert `searxng/settings.yml` (Vorlage: `config/searxng-settings.yml`).

## Für Terminal-Nutzer
```bash
python3 launcher.py --install          # Einrichtung im Vordergrund (Log: install.log)
python3 launcher.py --status
python3 launcher.py --check            # Python, Zustand, Import-Test, laufende Prozesse
python3 launcher.py --selftest sources # danach: wiki, searxng, pubmed, derm, all
python3 launcher.py --show "basal cell carcinoma treatment guideline" dermatologie > ~/Desktop/ergebnis.txt   # komplette Rohausgabe
python3 launcher.py --stop             # übrig gebliebenes SearXNG beenden (--stop alle: auch MCP-Server)
python3 -m pip install pytest httpx pyyaml && python3 -m pytest
python3 scripts/configure_anythingllm.py                  # optional: JSON-Eintrag setzen
```

## Konfiguration
Umgebungsvariablen `LR_*` (siehe `src/localresearch/config.py`), z. B. `LR_MAX_CHARS_PER_PAGE=8000`, `LR_MAX_TOTAL_CHARS=24000`, `LR_MAX_PDF_PAGES=60`,
`LR_HOME`, `LR_SEARXNG_PORT`, `LR_SEARXNG_TARBALL`, `LR_SEARXNG_AUTOSTART=0`, `LR_NCBI_EMAIL=<ihre Adresse>` (wird auch in `list_sources` gemeldet).
Umgebungsvariablen gehören in den Eintrag der MCP-Konfiguration unter "env" (`"env": {"LR_MAX_CHARS_PER_PAGE": "8000"}`).

## Status
v0.3.6 – u. a. Gesamtlängen-Limit (`LR_MAX_TOTAL_CHARS`), SearXNG-Tarball-Pin, `mcp>=1.2,<3`, Wikipedia-Filter bei englischen Anfragen,
PubMed-Warnungen bei API-Fehlern, GitHub Actions (`pytest` auf Python 3.11/3.13). Abhängigkeit `mcp` 1.x und 2.x.
Beim Nutzer bestätigt (v0.3.3/0.3.4): Installation (Python 3.15.2), mcp 2.x, SearXNG auf 18888, `list_sources` und `research` in AnythingLLM,
Aufräumen beim Beenden von AnythingLLM, PubMed-Treffer mit bevorzugten Typen (Leitlinie Update 2023 an erster Stelle).
NICHT getestet: Auszugsauswahl an echten Leitlinien-PDFs, Wirkung des neuen System-Prompts auf das Modell, `engines=`-Verhalten.
Bekannt: Wikipedia liefert bei englischen Anfragen auf der deutschen Wikipedia teils themenfremde Treffer (z. B. Brachytherapie, Nierenzellkarzinom).

## Lizenz
Copyright (C) 2026 hacklaen.

Dieses Programm ist freie Software: Sie können es unter den Bedingungen der GNU Affero General Public License, Version 3 oder (nach Ihrer Wahl) jeder späteren Version, weitergeben und/oder verändern. Der vollständige Lizenztext steht in `LICENSE`.
