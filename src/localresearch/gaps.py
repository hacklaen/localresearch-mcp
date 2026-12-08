"""Heuristische Lückenerkennung nach einer Recherche."""
from __future__ import annotations

import re
from collections import Counter

from .models import Doc
from .sessions import Session, SourceRecord


def detect_gaps(
    session: Session,
    queries: list[str],
    blocks: list[tuple[str, list[Doc]]],
    notes: list[str],
) -> list[str]:
    gaps: list[str] = []
    query_terms = []
    for q in queries:
        query_terms.extend(re.findall(r"\w{4,}", q.lower()))
    term_hits: Counter[str] = Counter()
    for _, docs in blocks:
        for d in docs:
            blob = (d.title + " " + (d.text or d.snippet)).lower()
            for t in set(query_terms):
                if t in blob:
                    term_hits[t] += 1
    missing_terms = [t for t in set(query_terms) if term_hits[t] == 0]
    if missing_terms and queries:
        gaps.append(f"Keine Treffer zu Begriffen: {', '.join(missing_terms[:8])}")
    snippet_only = [r for r in session.sources.values() if r.fetched == "snippet"]
    if len(snippet_only) >= 2:
        gaps.append(f"{len(snippet_only)} Quellen nur als Snippet (kein Volltext)")
    failed = [r for r in session.sources.values() if r.fetched == "failed"]
    if failed:
        gaps.append(f"{len(failed)} Quellen nicht abrufbar")
    nums: dict[str, set[str]] = {}
    for r in session.sources.values():
        if not r.text:
            continue
        for m in re.finditer(r"\b(\d{1,3}(?:[.,]\d{3})*)\b", r.text):
            key = m.group(1).replace(".", "").replace(",", "")
            nums.setdefault(key, set()).add(r.title[:40])
    for val, titles in nums.items():
        if len(titles) > 1 and len(val) >= 4:
            gaps.append(f"Möglicher Widerspruch bei Zahl {val} zwischen: {', '.join(list(titles)[:3])}")
    for n in notes:
        if "keine verwertbaren" in n.lower() or "nicht lesbar" in n.lower():
            if n not in gaps:
                gaps.append(n[:120])
    return gaps[:12]