# config-local — deine Overrides (optional)

Dateien in diesem Ordner **ersetzen** die gleichnamigen Defaults unter `config/`, sobald sie existieren. Der Ordner ist in `.gitignore` (diese README ausgenommen), damit `git pull` deine Anpassungen nicht überschreibt.

| Datei | Wirkung |
|-------|---------|
| `profiles.yml` | Quellenprofile (vollständige Datei, nicht nur Diff) |
| `searxng-settings.yml` | SearXNG-Engines/Kategorien für den Deploy nach LR_HOME (Namen: `config/searxng-engines-catalog.md`) |
| `searxng-secret.txt` | Eine Zeile: `secret_key` für SearXNG (nicht ins Repo committen) |

Nach einem Server-Update im Projekt: `python3 launcher.py --sync-config` (deployt SearXNG, validiert Profile).

Alte Installation mit `~/Library/Application Support/LocalResearch/profiles.yml`: Inhalt hierher kopieren, dann die Application-Support-Datei ignorieren.