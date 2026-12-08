"""Zitatprüfung und Berichtsabschluss."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from .sessions import Session, SourceRecord

_CITE = re.compile(r"\[(\d+)\]")
_NUM = re.compile(r"\b\d{1,3}(?:[.,]\d{3})*(?:\s*%|\s*(?:mg|ml|km|mio))?")
_NAME = re.compile(r"\b[A-ZÄÖÜ][a-zäöüß]{2,}(?:\s+[A-ZÄÖÜ][a-zäöüß]{2,})?\b")


def _fuzzy_in(hay: str, needle: str) -> bool:
    needle = needle.strip()
    if not needle or len(needle) < 2:
        return True
    if needle.lower() in hay.lower():
        return True
    if len(needle) > 6:
        for part in re.split(r"\s+", needle):
            if len(part) > 3 and part.lower() in hay.lower():
                return True
    return SequenceMatcher(None, needle.lower(), hay.lower()[: max(len(needle) * 3, 200)]).ratio() > 0.85


def verify_citations(session: Session, report_text: str) -> dict:
    if not session.sources:
        return {
            "ok": False,
            "errors": ["Keine Quellen in der Session — zuerst prepare_report oder deep_research aufrufen."],
            "hints": [],
            "text": "ok: false\nFehler:\n  - Keine Quellen in der Session — zuerst prepare_report oder deep_research aufrufen.",
        }
    cited = [int(x) for x in _CITE.findall(report_text)]
    cited_set = set(cited)
    known = set(session.sources)
    errors: list[str] = []
    hints: list[str] = []
    for cid in cited_set:
        if cid not in known:
            errors.append(f"Unbekannte Quellen-ID [{cid}] im Bericht.")
    unused = [i for i in known if i not in cited_set]
    if unused:
        hints.append(f"Nicht zitierte Quellen im Register: {', '.join(f'[{i}]' for i in sorted(unused)[:15])}")
    sentences = re.split(r"(?<=[.!?])\s+", report_text)
    for sent in sentences:
        nums = _NUM.findall(sent)
        cites_in = _CITE.findall(sent)
        if nums and not cites_in and len(sent) > 30:
            errors.append(f"Satz mit Zahl/Datum ohne Referenz: {sent[:100]}…")
        if not cites_in:
            continue
        for cid_s in cites_in:
            cid = int(cid_s)
            if cid not in session.sources:
                continue
            rec = session.sources[cid]
            blob = rec.full_text or rec.text
            if not blob:
                hints.append(f"[{cid}] hat keinen Text zum Abgleich.")
                continue
            for num in nums[:3]:
                if not _fuzzy_in(blob, num):
                    errors.append(f"Zahl {num} in Satz möglicherweise nicht in Quelle [{cid}]: {sent[:80]}…")
            names = _NAME.findall(sent)
            for name in names[:2]:
                if len(name) > 4 and not _fuzzy_in(blob, name):
                    hints.append(f"Eigennamen-Verdacht: „{name}“ vs. [{cid}]")
    ok = len(errors) == 0
    lines = [f"ok: {ok}"]
    if errors:
        lines.append("Fehler:")
        lines.extend(f"  - {e}" for e in errors)
    if hints:
        lines.append("Hinweise:")
        lines.extend(f"  - {h}" for h in hints[:20])
    if not ok:
        lines.append("Korrigiere den Bericht (IDs/Zahlen) und rufe verify_citations erneut auf.")
    return {"ok": ok, "errors": errors, "hints": hints, "text": "\n".join(lines)}


def bibliography_block(session: Session, *, prune: bool = False, cited: set[int] | None = None) -> str:
    """Markdown-Quellenverzeichnis: je Quelle mehrere Zeilen, Leerzeile dazwischen."""
    entries: list[str] = []
    for sid in sorted(session.sources):
        r = session.sources[sid]
        if prune and cited and sid not in cited:
            continue
        meta = f"{r.domain} · {r.source_type} · {r.quality} · {r.fetched}"
        if r.published:
            meta += f" · {r.published}"
        entries.append(
            f"**[{sid}]** {r.title}  \n"
            f"{r.url}  \n"
            f"_{meta}_"
        )
    body = "\n\n".join(entries)
    return "---\n\n## Quellenverzeichnis\n\n" + (body + "\n" if body else "")


def finalize_report(session: Session, report_text: str, prune: bool = False) -> str:
    cited = {int(x) for x in _CITE.findall(report_text)}
    return report_text.rstrip() + "\n\n" + bibliography_block(session, prune=prune, cited=cited)