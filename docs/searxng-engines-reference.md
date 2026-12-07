# SearXNG-Engines — Referenz für localresearch-mcp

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

Quelle: `LR_HOME/searxng/src/searx/settings.yml` (Tarball-Pin `LR_SEARXNG_TARBALL`, Commit `41017942909e…`).

```bash
python3 scripts/regenerate_searxng_engine_catalog.py
```

Optional: `LR_SEARX_SETTINGS=/pfad/zu/settings.yml python3 scripts/regenerate_searxng_engine_catalog.py`

---


| name | Kategorien | Standard aktiv | Kurz |
|------|------------|----------------|------|
| 360search | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| 360search videos | general | nein | Videosuche. |
| 500px | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| 9gag | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| abcnyheter | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| acfun | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| astrophysics data system | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| alpine linux packages | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| annas archive | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ansa | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| apk mirror | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| apple app store | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ahmia | onions | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| anaconda | it | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| arch linux wiki | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| nixos wiki | it, software wikis | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| artic | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| artstation | images | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| arxiv | general | ja | Preprints (u. a. q-bio). |
| authentic | general, blogs | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| avalw | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ayo | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| azure | it, cloud | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| bandcamp | music | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| baidu | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| baidu images | images | nein | Bildersuche. |
| baidu kaifa | it | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikipedia | general | ja | Wikipedia (MCP hat zusätzlich eigene Wikipedia-Quelle). |
| bilibili | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| bing | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| bing images | general | ja | Bildersuche. |
| bing news | general | ja | Nachrichten (Bing). |
| bing videos | general | ja | Videosuche. |
| bitchute | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| bitbucket | it, repos | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| boardreader | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| bpb | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| btdigg | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| openverse | images | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| media.ccc.de | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| cachy os packages | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| chefkoch | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| chinaso news | news | nein | Nachrichtenquelle. |
| cl0q | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| cloudflareai | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| core.ac.uk | general | ja | Open-Access-Aggregator UK. |
| crossref | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| crowdview | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| yep | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| currency | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| deezer | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| destatis | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| deviantart | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| devicons | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ddg definitions | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| docker hub | it, packages | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| encyclosearch | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| europepmc | general | ja | Europe PMC – biomedicinische Volltexte/Preprints. |
| erowid | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| elasticsearch | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikidata | general | ja | Strukturierte Daten (Wikidata). |
| dogpile | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| dogpile images | images | ja | Bildersuche. |
| dogpile videos | videos | ja | Videosuche. |
| dogpile news | news | ja | Nachrichtenquelle. |
| duckduckgo | general | ja | Allgemeine Websuche. |
| duckduckgo web | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| duckduckgo images | images | ja | Bildersuche. |
| duckduckgo videos | videos | ja | Videosuche. |
| duckduckgo news | news | ja | Nachrichten (DuckDuckGo). |
| duckduckgo weather | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| apple maps | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| emojipedia | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tineye | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| etymonline | dictionaries | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ebay | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ecosystems | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| 1x | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| fastbot | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| fdroid | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| findborg | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| findborg images | images | ja | Bildersuche. |
| findborg videos | videos | ja | Videosuche. |
| findborg news | news | ja | Nachrichtenquelle. |
| findfiles | files | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| findfiles images | images | nein | Bildersuche. |
| findfiles videos | videos | nein | Videosuche. |
| findfiles music | music | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| findthatmeme | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| fireball | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| fireball news | news | nein | Nachrichtenquelle. |
| fireball videos | videos | nein | Videosuche. |
| flaticon | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| flickr | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| flickr_api | images | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| free software directory | it, software wikis | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| freesound | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| frinkiac | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| fynd | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| fyyd | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| gabanza | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| geizhals | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| genius | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| gentoo | it, software wikis | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| giphy | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| gitlab | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| github | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| github code | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| codeberg | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| gitea.com | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| gmx | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| goodreads | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| google | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| google images | general | nein | Bildersuche. |
| google news | general | ja | Nachrichten (Google). |
| google videos | general | ja | Videosuche. |
| google cse | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| google cse images | images, web | ja | Bildersuche. |
| google scholar | general | ja | Wissenschaftliche Publikationen (Google). |
| google play apps | it, apps | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| google play movies | videos | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| grokipedia | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| material icons | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| habrahabr | it | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| hackernews | general | nein | Nachrichtenquelle. |
| hex | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| crates.io | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| hoogle | it, packages | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| iconify | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| iseek | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| il post | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| huggingface | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| huggingface datasets | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| huggingface spaces | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| imdb | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| imgur | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ina | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ipernity | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| iqiyi | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| jina | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| kavunka demo | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| keenable | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| kozmonavt | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| jisho | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| kickass | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| kukei | general, blogs | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| lemmy communities | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| lemmy users | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| lemmy posts | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| lemmy comments | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| library genesis | files | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| z-library | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| libretranslate | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| littlelayer | general, blogs | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| lingva | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| lobste.rs | it | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| lucide | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| luxxle | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| luxxle images | images | nein | Bildersuche. |
| luxxle videos | videos | nein | Videosuche. |
| luxxle news | news | nein | Nachrichtenquelle. |
| magnific | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| marginalia | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mastodon users | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mastodon hashtags | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mdn | it | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| metacpan | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| microsoft learn | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mixcloud | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mozhi | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mwmbl | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| neocities | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| niconico | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| npm | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| nuget | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| nyaa | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mankier | it | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| odysee | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| ollama | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| openairedatasets | science | ja | EU OpenAIRE Datensätze. |
| openairepublications | science | ja | EU OpenAIRE Publikationen. |
| openalex | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| openclipart | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| openlibrary | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| openmeteo | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| openstreetmap | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| openrepos | files | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| packagist | it, packages | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| pdbe | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| pexels | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| photon | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| picjumbo | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| pinterest | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| piped | videos | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| piped.music | music | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| piratebay | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| pixabay images | stock images | nein | Bildersuche. |
| pixabay videos | videos | nein | Videosuche. |
| pixiv | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| podchaser | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| pub.dev | packages, it | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| public domain image archive | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| pubmed | general | ja | Literatur & Abstracts (NCBI); englische Suchbegriffe. |
| purili | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| purili images | images | nein | Bildersuche. |
| purili news | news | nein | Nachrichtenquelle. |
| pypi | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| quark | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| quark images | images | nein | Bildersuche. |
| qwant | general, web | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| qwant news | news | nein | Nachrichtenquelle. |
| qwant images | images, web | nein | Bildersuche. |
| qwant videos | videos, web | nein | Videosuche. |
| radio browser | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| rawweb | general, blogs | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| readerfunded | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| reuters | general | ja | Nachrichtenagentur. |
| rottentomatoes | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| searchmysite | general, blogs | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| searchrockit | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| searchrockit images | images | nein | Bildersuche. |
| searchrockit news | news | nein | Nachrichtenquelle. |
| selfhst icons | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| sepiasearch | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| shopify stock | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| sogou | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| sogou images | general | nein | Bildersuche. |
| sogou videos | general | nein | Videosuche. |
| sogou wechat | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| soundcloud | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| stackoverflow | it, q&a | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| stocksnap | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| askubuntu | it, q&a | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| superuser | it, q&a | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| discuss.python | it, q&a | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| caddy.community | it, q&a | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| pi-hole.community | it, q&a | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| privacywall | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| privacywall images | images | nein | Bildersuche. |
| privacywall videos | videos | nein | Videosuche. |
| seekninja | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| semantic scholar | general | ja | Literatur mit Zitationskontext. |
| springer nature | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| startpage | general, web | ja | Websuche (Google-Ergebnisse, Proxy). |
| startpage news | news, web | ja | Nachrichtenquelle. |
| startpage images | images, web | ja | Bildersuche. |
| steam | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tokyotoshokan | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| solidtorrents | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tagesschau | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tiger | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tiger news | news | nein | Nachrichtenquelle. |
| tmdb | movies | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tonline | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tonline images | images | nein | Bildersuche. |
| tonline videos | videos | nein | Videosuche. |
| tonline news | news | nein | Nachrichtenquelle. |
| torch | onions | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| Torznab EZTV | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tusksearch | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tusksearch images | images | nein | Bildersuche. |
| tusksearch videos | videos | nein | Videosuche. |
| tusksearch news | news | nein | Nachrichtenquelle. |
| unsplash | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| unobtanium | general, blogs | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| yandex | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| yandex images | images | nein | Bildersuche. |
| yandex api | general, web | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| yandex music | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| yahoo | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| yahoo news | general | ja | Nachrichtenquelle. |
| youtube | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| youtube_api | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| dailymotion | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| vimeo | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wiby | general, blogs | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikibooks | general, wikimedia | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikinews | news, wikimedia | ja | Nachrichtenquelle. |
| wikiquote | general, wikimedia | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikisource | general, wikimedia | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikispecies | general, science, wikimedia | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wiktionary | dictionaries, wikimedia | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikiversity | general, wikimedia | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikivoyage | general, wikimedia | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikicommons.images | images | ja | Bildersuche. |
| wikicommons.videos | videos | ja | Videosuche. |
| wikicommons.audio | music | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikicommons.files | files | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wolframalpha | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wolframalpha_api | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| dictzone | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mymemory translated | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| 1337x | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| duden | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| seznam | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| deepl | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mojeek | general, web | ja | Unabhängiger Web-Index. |
| mojeek images | images, web | ja | Bildersuche. |
| mojeek news | news, web | ja | Nachrichtenquelle. |
| moviepilot | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| national vulnerability database | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| naver | general, web | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| naver images | images | nein | Bildersuche. |
| naver news | news | nein | Nachrichtenquelle. |
| naver videos | videos | nein | Videosuche. |
| neosearch | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| rubygems | it, packages | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| peertube | videos | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| mediathekviewweb | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| yacy | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| yacy images | images | nein | Bildersuche. |
| rumble | videos | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| reloado | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| repology | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| resulthunter | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| resulthunter images | images | nein | Bildersuche. |
| searchch | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| searchzee | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| searchzee news | news | nein | Nachrichtenquelle. |
| startpagina | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| startpagina images | images | nein | Bildersuche. |
| startpagina videos | videos | nein | Videosuche. |
| startpagina news | news | nein | Nachrichtenquelle. |
| swisscows | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| swisscows images | images | nein | Bildersuche. |
| swisscows videos | videos | nein | Videosuche. |
| swisscows news | general | nein | Nachrichtenquelle. |
| wordnik | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| woxikon.de synonyme | dictionaries | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| tootfinder | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| uxwing | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| voidlinux | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| vuhuv | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| vuhuv images | images | nein | Bildersuche. |
| vuhuv videos | videos | nein | Videosuche. |
| wallhaven | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wikimini | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| wttr.in | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| xonaly | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| xprivo | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| xprivo news | news | nein | Nachrichtenquelle. |
| xprivo videos | videos | nein | Videosuche. |
| zapmeta | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| braveapi | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| brave | general, web | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| brave.images | images, web | ja | Bildersuche. |
| brave.videos | videos, web | ja | Videosuche. |
| brave.news | news | ja | Nachrichtenquelle. |
| exaapi | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| lib.rs | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| sourcehut | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| bt4g | general | ja | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| pkg.go.dev | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| senscritique | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| minecraft wiki | software wikis | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| sina | news | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| metacrawler | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| zoo search | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |
| s1search | general | nein | SearXNG-Standardengine; siehe searx/engines/ im SearXNG-Quelltext. |

**Gesamt:** 359 Engines.