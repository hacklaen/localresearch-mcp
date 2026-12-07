"""Orchestrierung der deterministischen Recherche-Pipeline.

Ablauf pro Suchanfrage (``_search_one``)
----------------------------------------
1. Parallel alle Quellen des Profils befragen (Wikipedia, PubMed, SearXNG, …).
2. Treffer mit **vollem Text** (PubMed/Wikipedia) → ``direct`` — kein zweiter Seitenabruf.
3. SearXNG-Snippets ohne Text → ``web`` → ``fetch_text`` mit Semaphore (``CONCURRENCY``).
4. ``keyword_filter`` + ``dedup`` auf Web-Treffern; Fehler in ``notes`` (max. 5 sichtbar).
5. ``excerpt`` für lange Texte; ``meta['excerpted']`` verhindert doppeltes Kürzen in ``format_results``.

``run_research`` baut einen oder mehrere Blöcke (pro Query + optional URL-Block) und
übergibt alles an ``pipeline.format_results`` (inkl. ``LR_MAX_TOTAL_CHARS``).

``warnings`` an ``search()``: Quellen können Hinweise anfügen (PubMed-API, Wikipedia-Filter).
"""
import asyncio
import re
import httpx

from . import config
from .fetch import fetch_text
from .models import Doc
from .pipeline import dedup, keyword_filter, wants_recent, format_results, excerpt
from .profiles import ProfileError, load_profiles, build_sources, describe
from .sources import searxng_adapter
from .sources.searxng_adapter import fetch_available
from .version import __version__

URL_RE = re.compile(r"^https?://", re.I)

async def _fetch_one(client, sem, d: Doc):
    """Einzelne URL laden; bei Fehler ``d.meta['error']`` setzen und None zurückgeben."""
    async with sem:
        try:
            d.text, d.url = await fetch_text(client, d.url)
            return d
        except Exception as e:
            d.meta["error"] = str(e)
            return None

async def _search_one(client, sem, query: str, srcs, notes: list[str]) -> list[Doc]:
    recent = wants_recent(query)
    res = await asyncio.gather(*(s.search(client, query, recent=recent, warnings=notes) for s in srcs), return_exceptions=True)
    direct, web = [], []
    for s, r in zip(srcs, res):
        if isinstance(r, Exception):
            msg = f"{s.name}: {r}"
            if msg not in notes:
                notes.append(msg)
            continue
        # Wikipedia/PubMed liefern Text → direct; reine Such-Snippets → später fetch
        (direct if any(d.text for d in r) else web).extend(r)
    web = keyword_filter(dedup(web), query)[: config.MAX_URLS_TO_TRY]
    fetched = [d for d in await asyncio.gather(*(_fetch_one(client, sem, d) for d in web)) if d]
    skipped = [d for d in web if d.meta.get("error") and d not in fetched]
    for d in skipped[:5]:
        err = d.meta["error"]
        if "Bot-Schutz" in err:
            notes.append(f"Seite nicht lesbar (Bot-Schutz): {d.url}")
        else:
            notes.append(f"Seite nicht lesbar: {d.url} ({err})")
    if len(skipped) > 5:
        notes.append(f"{len(skipped) - 5} weitere Seiten nicht lesbar.")
    # Direkttreffer nicht aus der Trefferzahl streichen (Leitlinien aus PubMed bleiben erhalten)
    docs = dedup(direct + fetched)[: config.MAX_RESULTS_TARGET + len(direct)]
    for d in docs:
        if d.text:
            d.text = excerpt(d.text, query)
            d.meta["excerpted"] = True
    return docs

async def run_research(queries, urls, profile: str = "general", engines=None, categories=None) -> str:
    notes: list[str] = []
    queries = [q.strip() for q in (queries or []) if q.strip()]
    urls = [u.strip() for u in (urls or []) if URL_RE.match(u.strip())]
    if len(queries) > config.MAX_SEARCHES:
        notes.append(f"Nur die ersten {config.MAX_SEARCHES} Suchanfragen ausgeführt.")
        queries = queries[: config.MAX_SEARCHES]
    if len(urls) > config.MAX_URL_TRIGGERS:
        notes.append(f"Nur die ersten {config.MAX_URL_TRIGGERS} URLs abgerufen.")
        urls = urls[: config.MAX_URL_TRIGGERS]
    sem = asyncio.Semaphore(config.CONCURRENCY)
    headers = {"User-Agent": config.USER_AGENT, "Accept-Language": "de,en;q=0.8"}
    blocks = []
    async with httpx.AsyncClient(headers=headers) as client:
        srcs = []
        if queries:
            try:
                profiles = load_profiles()
                # Engineliste nur holen, wenn Override-Parameter gesetzt (Validierung)
                available = await fetch_available(client) if (engines or categories) else None
                if (engines or categories) and available is None:
                    notes.append("SearXNG-Engineliste nicht abrufbar; Namen nur formal geprüft. " + searxng_adapter.LAST_ERROR["text"])
                srcs = build_sources(profile, profiles, engines, categories, available)
            except ProfileError as e:
                return f"FEHLER: {e}"
        for q in queries:
            blocks.append((f"Suche: {q} [{profile}]", await _search_one(client, sem, q, srcs, notes)))
        if urls:
            got = await asyncio.gather(*(_fetch_one(client, sem, Doc(title=u, url=u, source="url")) for u in urls))
            blocks.append(("Direkt angegebene URLs", [d for d in got if d]))
            for u, d in zip(urls, got):
                if not d:
                    notes.append(f"URL nicht abrufbar: {u}")
    return format_results(blocks, notes)

async def list_sources_text() -> str:
    try:
        profiles = load_profiles()
    except ProfileError as e:
        return f"FEHLER: {e}"
    out = [f"localresearch-mcp {__version__}", "", "Profile (Parameter 'profile'):", describe(profiles)]
    if config.NCBI_EMAIL:
        out.append(f"PubMed: NCBI-Kontakt (LR_NCBI_EMAIL): {config.NCBI_EMAIL}")
    else:
        out.append("PubMed: LR_NCBI_EMAIL ist nicht gesetzt (NCBI empfiehlt eine Kontakt-Adresse für E-Utilities).")
    async with httpx.AsyncClient(headers={"User-Agent": config.USER_AGENT}) as client:
        av = await fetch_available(client)
    if av:
        enabled = sorted(n for n, e in av["engines"].items() if e.get("enabled", True))
        out.append("\nSearXNG-Kategorien (Parameter 'categories'): " + ", ".join(sorted(av["categories"])))
        out.append("Aktive SearXNG-Engines (Parameter 'engines'): " + ", ".join(enabled[:120]))
    else:
        out.append("\nSearXNG ist (noch) nicht verfügbar; Engine-Liste nicht abrufbar. Grund: "
                   + (searxng_adapter.LAST_ERROR["text"] or "unbekannt"))
    return "\n".join(out)