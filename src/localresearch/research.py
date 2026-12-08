"""Orchestrierung der deterministischen Recherche-Pipeline mit Session-Register."""
from __future__ import annotations

import asyncio
import re

import httpx

from . import config
from .chunks import search_chunks, split_into_chunks
from .expand_queries import expand_queries
from .fetch import fetch_text
from .gaps import detect_gaps
from .models import Doc
from .format_output import format_session_output, format_source_header, wrap_untrusted
from .pipeline import dedup, excerpt, keyword_filter, rank_docs, truncate, wants_recent
from .urls import normalize_url
from .profiles import ProfileError, build_sources, describe, load_profiles
from .security import reset_fetch_budgets
from .sessions import (
    get_source,
    register_doc,
    research_status_footer,
    resolve_session,
    save_session,
    session_footer,
    source_index_text,
)
from .sources import searxng_adapter
from .sources.searxng_adapter import fetch_available
from .version import __version__

URL_RE = re.compile(r"^https?://", re.I)


async def _fetch_one(client, sem, d: Doc):
    async with sem:
        try:
            d.text, d.url = await fetch_text(client, d.url)
            return d
        except Exception as e:
            d.meta["error"] = str(e)
            err = str(e).lower()
            if "timeout" in err:
                d.meta["fetch_error"] = "timeout"
            elif "bot" in err:
                d.meta["fetch_error"] = "blocked"
            elif "zu groß" in err or "too large" in err:
                d.meta["fetch_error"] = "size"
            else:
                d.meta["fetch_error"] = "fetch_error"
            return None


async def _search_one(client, sem, query: str, srcs, notes: list[str]) -> list[Doc]:
    recent = wants_recent(query)
    res = await asyncio.gather(
        *(s.search(client, query, recent=recent, warnings=notes) for s in srcs),
        return_exceptions=True,
    )
    direct, web = [], []
    for s, r in zip(srcs, res):
        if isinstance(r, Exception):
            msg = f"{s.name}: {r}"
            if msg not in notes:
                notes.append(msg)
            continue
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
    docs = dedup(direct + fetched)[: config.MAX_RESULTS_TARGET + len(direct)]
    for d in docs:
        if d.text and not d.meta.get("keep_full"):
            d.text = excerpt(d.text, query)
            d.meta["excerpted"] = True
    return rank_docs(docs)


async def _run_pipeline(
    queries: list[str],
    urls: list[str],
    profile: str,
    engines,
    categories,
    session,
    query_context: str,
) -> tuple[list[tuple[str, list[Doc]]], list[str], dict[str, int]]:
    notes: list[str] = []
    id_map: dict[str, int] = {}
    sem = asyncio.Semaphore(config.CONCURRENCY)
    headers = {"User-Agent": config.USER_AGENT, "Accept-Language": "de,en;q=0.8"}
    blocks: list[tuple[str, list[Doc]]] = []
    async with httpx.AsyncClient(headers=headers) as client:
        srcs = []
        if queries:
            profiles = load_profiles()
            available = await fetch_available(client) if (engines or categories) else None
            if (engines or categories) and available is None:
                notes.append(
                    "SearXNG-Engineliste nicht abrufbar; Namen nur formal geprüft. "
                    + searxng_adapter.LAST_ERROR["text"]
                )
            srcs = build_sources(profile, profiles, engines, categories, available)
        for q in queries:
            docs = await _search_one(client, sem, q, srcs, notes)
            blocks.append((f"Suche: {q} [{profile}]", docs))
            for d in docs:
                rec = register_doc(session, d, query_context=query_context or q)
                id_map[normalize_url(d.url)] = rec.id
                d.meta["source_id"] = rec.id
        if urls:
            got = await asyncio.gather(
                *(_fetch_one(client, sem, Doc(title=u, url=u, source="url")) for u in urls)
            )
            url_docs = [d for d in got if d]
            blocks.append(("Direkt angegebene URLs", url_docs))
            for u, d in zip(urls, got):
                if not d:
                    notes.append(f"URL nicht abrufbar: {u}")
                else:
                    rec = register_doc(session, d, query_context=query_context or u)
                    id_map[normalize_url(d.url)] = rec.id
                    d.meta["source_id"] = rec.id
    return blocks, notes, id_map


async def run_research(
    queries,
    urls,
    profile: str = "general",
    engines=None,
    categories=None,
    *,
    session_id: str | None = None,
    new_session: bool = False,
    question: str = "",
    output: str = "text",
    expand: bool = False,
    report_mode: bool = False,
    user_answer: bool = False,
    compact_answer: bool = False,
) -> str:
    try:
        session = resolve_session(session_id, new_session=new_session, question=question)
    except ValueError as e:
        return f"FEHLER: {e}"
    reset_fetch_budgets()
    notes: list[str] = []
    qlist = [q.strip() for q in (queries or []) if q.strip()]
    urls = [u.strip() for u in (urls or []) if URL_RE.match(u.strip())]
    if expand and qlist:
        expanded = expand_queries(qlist, profile)
        if len(expanded) > len(qlist):
            notes.append(f"Query-Expansion: {len(expanded) - len(qlist)} zusätzliche Varianten.")
        qlist = expanded
    if len(qlist) > config.MAX_SEARCHES:
        notes.append(f"Nur die ersten {config.MAX_SEARCHES} Suchanfragen ausgeführt.")
        qlist = qlist[: config.MAX_SEARCHES]
    if len(urls) > config.MAX_URL_TRIGGERS:
        notes.append(f"Nur die ersten {config.MAX_URL_TRIGGERS} URLs abgerufen.")
        urls = urls[: config.MAX_URL_TRIGGERS]
    ctx = question or (qlist[0] if qlist else "")
    try:
        blocks, pipe_notes, id_map = await _run_pipeline(qlist, urls, profile, engines, categories, session, ctx)
    except ProfileError as e:
        return f"FEHLER: {e}"
    notes.extend(pipe_notes)
    session.gaps = detect_gaps(session, qlist, blocks, notes)
    save_session(session)
    body = format_session_output(session, blocks, notes, output=output, source_id_map=id_map)
    if output == "json":
        return body
    footer = research_status_footer(
        session, report_mode=report_mode, user_answer_mode=user_answer and bool(session.sources)
    )
    prefix = "=== BERICHT SCHRITT 1/4: RECHERCHE ===\n\n" if report_mode else ""
    result = prefix + footer + "\n\n"
    if output != "json" and user_answer and not report_mode and session.sources:
        from .citations import bibliography_block
        from .user_answer import (
            answer_delivery_prefix,
            build_user_answer,
            package_user_reply,
            persist_user_answer,
        )

        answer = await build_user_answer(session, question or ctx)
        bib = bibliography_block(session)
        answer_path = config.HOME / "last_answer.md"
        session.user_answer_text = package_user_reply(session, answer, bib, answer_path=answer_path)
        persist_user_answer(session, session.user_answer_text)
        save_session(session)
        if compact_answer:
            from . import config as _cfg

            out = session.user_answer_text
            if _cfg.ANSWER_FILE_HINT:
                out = answer_delivery_prefix(answer_path) + out
            return out
        result += (
            "=== NUTZER_ANTWORT ===\n\n"
            f"{answer}\n\n{bib}\n\n"
            "=== ENDE NUTZER_ANTWORT ===\n\n"
            "=== QUELLEN_AUSZÜGE (nur bei Nachfragen) ===\n\n"
        )
    elif output != "json" and not report_mode and session.sources:
        from .citations import bibliography_block

        result += body + "\n\n" + bibliography_block(session)
        return result
    result += body
    return result


async def run_fetch_page(
    url: str,
    *,
    session_id: str | None = None,
    new_session: bool = False,
    offset: int = 0,
    max_chars: int | None = None,
) -> str:
    if not URL_RE.match(url.strip()):
        return "FEHLER: nur http/https-URLs erlaubt."
    try:
        session = resolve_session(session_id, new_session=new_session)
    except ValueError as e:
        return f"FEHLER: {e}"
    reset_fetch_budgets()
    max_chars = max_chars or config.MAX_CHARS_PER_PAGE
    headers = {"User-Agent": config.USER_AGENT}
    async with httpx.AsyncClient(headers=headers) as client:
        doc = Doc(title=url, url=url.strip(), source="url")
        sem = asyncio.Semaphore(1)
        fetched = await _fetch_one(client, sem, doc)
        if not fetched:
            rec = register_doc(session, doc, query_context="", fetched_status="failed")
            return session_footer(session, "fetch fehlgeschlagen") + f"\n\nFEHLER: {doc.meta.get('error')}"
        rec = register_doc(session, fetched, query_context="")
    full = rec.full_text or ""
    page = full[offset : offset + max_chars]
    truncated = offset + max_chars < len(full)
    next_off = offset + len(page) if truncated else None
    lines = [
        session_footer(session, "Weiterlesen mit fetch_page(offset=…) oder get_chunk."),
        "",
        format_source_header(rec),
        page,
        f"\nnext_offset: {next_off}" if next_off is not None else "next_offset: null",
        f"truncated: {str(truncated).lower()}",
        f"ZITIER-ID: [{rec.id}]",
    ]
    return "\n".join(lines)


async def run_get_chunk(session_id: str, source_id: int, chunk: int) -> str:
    try:
        session = resolve_session(session_id)
    except ValueError as e:
        return f"FEHLER: {e}"
    rec = get_source(session, source_id)
    chunks = rec.chunks or [{"n": c.n, "text": c.text} for c in split_into_chunks(rec.full_text or rec.text)]
    match = next((c for c in chunks if int(c.get("n", 0)) == chunk), None)
    if not match:
        return session_footer(session, f"Chunk 1–{len(chunks)} verfügbar.") + f"\n\nFEHLER: Chunk {chunk} nicht gefunden."
    body = wrap_untrusted(rec.id, match["text"])
    return (
        session_footer(session, "Weitere Chunks: get_chunk oder search_in_source.")
        + f"\n\n[{source_id}] chunk {chunk}/{len(chunks)}\n{body}\nZITIER-ID: [{source_id}]"
    )


async def run_search_in_source(session_id: str, source_id: int, query: str, top_k: int = 3) -> str:
    try:
        session = resolve_session(session_id)
    except ValueError as e:
        return f"FEHLER: {e}"
    rec = get_source(session, source_id)
    chunks = split_into_chunks(rec.full_text or rec.text)
    if not chunks:
        return session_footer(session, "") + f"\n\nFEHLER: Quelle [{source_id}] ohne Text."
    hits = search_chunks(chunks, query, top_k=top_k)
    parts = [session_footer(session, "Antwort mit ZITIER-ID schreiben."), ""]
    for c in hits:
        parts.append(f"--- Chunk {c.n} (relevance {c.relevance}) ---\n{wrap_untrusted(c.text, source_id)}")
    parts.append(f"ZITIER-ID: [{source_id}]")
    return "\n".join(parts)


async def run_source_index(session_id: str | None = None) -> str:
    try:
        session = resolve_session(session_id)
    except ValueError as e:
        return f"FEHLER: {e}"
    return source_index_text(session)


async def run_deep_research(
    question: str,
    profile: str = "general",
    max_sources: int = 8,
    *,
    session_id: str | None = None,
    new_session: bool = False,
    detail: bool = False,
) -> str:
    """Ein Aufruf: Frage → Suchqueries ableiten → research-Pipeline."""
    q = question.strip()
    if not q:
        return "FEHLER: question fehlt."
    words = re.findall(r"\w+", q)
    queries = [q]
    if len(words) > 6:
        queries.append(" ".join(words[:8]))
    try:
        session = resolve_session(session_id, new_session=new_session or not session_id, question=q)
    except ValueError as e:
        return f"FEHLER: {e}"
    old_target = config.MAX_RESULTS_TARGET
    try:
        config.MAX_RESULTS_TARGET = min(max(max_sources, 1), 12)
        return await run_research(
            queries[: config.MAX_SEARCHES],
            [],
            profile,
            session_id=session.session_id,
            question=q,
            expand=True,
            user_answer=True,
            compact_answer=not detail,
        )
    finally:
        config.MAX_RESULTS_TARGET = old_target


async def run_get_research_answer(session_id: str | None = None) -> str:
    try:
        session = resolve_session(session_id)
    except ValueError as e:
        return f"FEHLER: {e}"
    if session.user_answer_text.strip():
        return session.user_answer_text
    if not session.sources:
        return (
            f"FEHLER: Keine gespeicherte Antwort in Session {session.session_id}. "
            "Zuerst deep_research aufrufen."
        )
    return (
        f"FEHLER: Session {session.session_id} hat Quellen, aber keine fertige Antwort "
        "(ältere Version?). Erneut deep_research mit derselben Frage."
    )


async def run_prepare_report(
    question: str,
    profile: str = "general",
    max_sources: int = 8,
) -> str:
    """Bericht-Weg Schritt 1: immer neue Session, report_mode-Fußzeile mit Pflichtfolge."""
    q = question.strip()
    if not q:
        return "FEHLER: question fehlt."
    words = re.findall(r"\w+", q)
    queries = [q]
    if len(words) > 6:
        queries.append(" ".join(words[:8]))
    queries = queries[: config.MAX_SEARCHES]
    old_target = config.MAX_RESULTS_TARGET
    try:
        config.MAX_RESULTS_TARGET = min(max(max_sources, 1), 12)
        return await run_research(
            queries,
            [],
            profile,
            new_session=True,
            question=q,
            expand=True,
            report_mode=True,
        )
    finally:
        config.MAX_RESULTS_TARGET = old_target


async def list_sources_text() -> str:
    from .server_info import format_tool_catalog

    try:
        profiles = load_profiles()
    except ProfileError as e:
        return f"FEHLER: {e}"
    out = [
        format_tool_catalog(),
        "",
        "---",
        "",
        "Profile (Parameter 'profile'):",
        describe(profiles),
    ]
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
        out.append(
            "\nSearXNG ist (noch) nicht verfügbar; Engine-Liste nicht abrufbar. Grund: "
            + (searxng_adapter.LAST_ERROR["text"] or "unbekannt")
        )
    return "\n".join(out)