# config-local — Overrides neben `config/`

| Datei | Im Repo? | Wirkung |
|-------|----------|---------|
| **`searxng-settings.yml`** | ja (empfohlener `keep_only`-Satz) | Ersetzt `config/searxng-settings.yml` für den SearXNG-Deploy; dürfen Sie anpassen (eigene Kopie/Änderungen vor `git pull` sichern) |
| `profiles.yml` | nein (gitignored) | Eigene Quellenprofile — volle Datei, ersetzt `config/profiles.yml` |
| `searxng-secret.txt` | nein | Eine Zeile `secret_key` für SearXNG (nicht committen) |

Engine-Namen: [`docs/searxng-engines-reference.md`](../docs/searxng-engines-reference.md).

Nach Änderungen an `searxng-settings.yml`: `python3 launcher.py --sync-config` (deployt nach LR_HOME, SearXNG neu starten).

`profiles.yml` hier anlegen, wenn Sie die mitgelieferten Profile dauerhaft ändern wollen, ohne `config/` zu überschreiben.

Alte `~/Library/Application Support/LocalResearch/profiles.yml`: Inhalt nach `config-local/profiles.yml` kopieren (optional).