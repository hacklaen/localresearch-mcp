"""Quellenregister pro Recherche-Session (Speicher + JSON unter LR_HOME/sessions/)."""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config
from .chunks import TextChunk, select_chunks_for_budget, split_into_chunks
from .models import Doc
from .urls import normalize_url
from .quality import classify_source_type, domain_of, quality_for_domain, score_doc

_active_session_id: str | None = None


@dataclass
class SourceRecord:
    id: int
    url: str
    canonical_url: str
    title: str
    domain: str
    published: str = ""
    source_type: str = "web"
    quality: str = "medium"
    quality_score: float = 0.0
    fetched: str = "snippet"  # full|partial|snippet|failed
    text: str = ""
    full_text: str = ""
    chunks: list[dict] = field(default_factory=list)
    truncated: bool = False
    engine_hits: int = 1
    source: str = ""
    error: str = ""
    cited_chunks: set[int] = field(default_factory=set, repr=False)

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("cited_chunks", None)
        return d

    @classmethod
    def from_dict(cls, data: dict) -> SourceRecord:
        rec = cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__ and k != "cited_chunks"})
        return rec


@dataclass
class Session:
    session_id: str
    question: str = ""
    created: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    sources: dict[int, SourceRecord] = field(default_factory=dict)
    gaps: list[str] = field(default_factory=list)
    user_answer_text: str = ""
    _next_id: int = 1

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "question": self.question,
            "created": self.created,
            "sources": {str(k): v.to_dict() for k, v in self.sources.items()},
            "gaps": self.gaps,
            "user_answer_text": self.user_answer_text,
            "_next_id": self._next_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Session:
        s = cls(
            session_id=data["session_id"],
            question=data.get("question", ""),
            created=data.get("created", ""),
            gaps=list(data.get("gaps") or []),
            user_answer_text=data.get("user_answer_text", "") or "",
            _next_id=int(data.get("_next_id", 1)),
        )
        for k, v in (data.get("sources") or {}).items():
            s.sources[int(k)] = SourceRecord.from_dict(v)
        return s


def _sessions_dir() -> Path:
    d = config.HOME / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _session_path(session_id: str) -> Path:
    safe = re.sub(r"[^\w\-]", "", session_id)
    return _sessions_dir() / f"{safe}.json"


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()[:16]


def resolve_session(session_id: str | None = None, new_session: bool = False, question: str = "") -> Session:
    global _active_session_id
    if new_session:
        s = Session(session_id=str(uuid.uuid4()))
        if question:
            s.question = question
        save_session(s)
        _active_session_id = s.session_id
        return s
    if session_id:
        s = load_session(session_id)
        if s:
            if question and not s.question:
                s.question = question
            _active_session_id = s.session_id
            return s
        raise ValueError(f"Unbekannte session_id: {session_id}")
    if _active_session_id:
        s = load_session(_active_session_id)
        if s:
            if question:
                s.question = s.question or question
            return s
    s = Session(session_id=str(uuid.uuid4()))
    if question:
        s.question = question
    save_session(s)
    _active_session_id = s.session_id
    return s


def load_session(session_id: str) -> Session | None:
    path = _session_path(session_id)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        created = datetime.fromisoformat(data.get("created", "").replace("Z", "+00:00"))
        ttl_h = config.SESSION_TTL_HOURS
        age = (datetime.now(timezone.utc) - created.astimezone(timezone.utc)).total_seconds()
        if age > ttl_h * 3600:
            path.unlink(missing_ok=True)
            return None
        return Session.from_dict(data)
    except (json.JSONDecodeError, KeyError, ValueError):
        return None


def save_session(session: Session) -> None:
    _session_path(session.session_id).write_text(
        json.dumps(session.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def list_sessions() -> list[dict[str, Any]]:
    out = []
    for path in _sessions_dir().glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            out.append({
                "session_id": data.get("session_id"),
                "question": (data.get("question") or "")[:80],
                "created": data.get("created"),
                "sources": len(data.get("sources") or {}),
            })
        except json.JSONDecodeError:
            continue
    return sorted(out, key=lambda x: x.get("created") or "", reverse=True)


def cleanup_sessions() -> int:
    n = 0
    for path in _sessions_dir().glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            created = datetime.fromisoformat(data.get("created", "").replace("Z", "+00:00"))
            if (datetime.now(timezone.utc) - created.astimezone(timezone.utc)).total_seconds() > config.SESSION_TTL_HOURS * 3600:
                path.unlink()
                n += 1
        except (json.JSONDecodeError, ValueError):
            path.unlink(missing_ok=True)
            n += 1
    return n


def _find_by_url(session: Session, url: str) -> SourceRecord | None:
    canon = normalize_url(url)
    for rec in session.sources.values():
        if rec.canonical_url == canon:
            return rec
    return None


def register_doc(
    session: Session,
    doc: Doc,
    *,
    query_context: str = "",
    display_text: str | None = None,
    fetched_status: str | None = None,
) -> SourceRecord:
    """Dokument ins Register; gleiche URL behält dieselbe ID."""
    existing = _find_by_url(session, doc.url)
    full = doc.text or doc.snippet or ""
    if existing:
        rec = existing
        rec.engine_hits += 1
        if doc.title and len(doc.title) > len(rec.title):
            rec.title = doc.title
    else:
        rec = SourceRecord(
            id=session._next_id,
            url=doc.url,
            canonical_url=normalize_url(doc.url),
            title=doc.title or doc.url,
            domain=domain_of(doc.url),
            source=doc.source,
        )
        session.sources[rec.id] = rec
        session._next_id += 1
    rec.published = str(doc.meta.get("year") or doc.meta.get("published") or rec.published)
    rec.source_type = classify_source_type(rec.title, rec.url, rec.source)
    q, sc = score_doc(rec.title, rec.url, rec.source, rec.engine_hits, rec.published)
    rec.quality, rec.quality_score = q, sc
    if doc.meta.get("error"):
        rec.fetched = "failed"
        rec.error = str(doc.meta["error"])
        save_session(session)
        return rec
    if full:
        if not rec.full_text or len(full) >= len(rec.full_text):
            rec.full_text = full
        chunks = split_into_chunks(rec.full_text)
        ranked, truncated = select_chunks_for_budget(
            chunks, query_context, session.question, budget=config.MAX_CHARS_PER_PAGE
        )
        rec.chunks = [{"n": c.n, "text": c.text, "relevance": c.relevance} for c in ranked]
        rec.truncated = truncated or len(chunks) > len(ranked)
        body = display_text if display_text is not None else "\n\n".join(c["text"] for c in rec.chunks)
        rec.text = body
        if fetched_status:
            rec.fetched = fetched_status
        elif rec.truncated:
            rec.fetched = "partial"
        elif doc.text:
            rec.fetched = "full"
        else:
            rec.fetched = "snippet"
    save_session(session)
    return rec


def get_source(session: Session, source_id: int) -> SourceRecord:
    rec = session.sources.get(source_id)
    if not rec:
        raise ValueError(f"Unbekannte source_id [{source_id}] in Session {session.session_id}")
    return rec


def source_index_text(session: Session) -> str:
    lines = [f"SESSION: {session.session_id}", "Quellenindex (ohne Volltext):"]
    for sid in sorted(session.sources):
        r = session.sources[sid]
        nchunks = len(split_into_chunks(r.full_text)) if r.full_text else len(r.chunks)
        lines.append(
            f"  [{sid}] {r.title[:60]} | {r.domain} | {r.source_type} | {r.quality} | "
            f"{r.fetched} | chunks:{nchunks} | truncated:{r.truncated}"
        )
    if session.gaps:
        lines.append("Lücken: " + "; ".join(session.gaps))
    return "\n".join(lines)


def session_footer(session: Session, next_step: str) -> str:
    return f"SESSION: {session.session_id}\nNächster Schritt: {next_step}"


def research_status_footer(
    session: Session, *, report_mode: bool = False, user_answer_mode: bool = False
) -> str:
    """Klarer STATUS für das Modell (verhindert Antworten ohne echte Tool-Recherche)."""
    n = len(session.sources)
    sid = session.session_id
    if n == 0:
        return (
            f"SESSION: {sid}\n"
            "STATUS: KEINE_VERWERTBAREN_QUELLEN\n"
            "Nächster Schritt: Erneut research/prepare_report mit anderen Suchbegriffen oder list_sources; "
            "SearXNG-Einrichtung prüfen. Dem Nutzer NICHT schreiben „keine belastbare Information in den Quellen“, "
            "wenn Sie dieses STATUS noch nicht von einem Recherche-Tool erhalten haben."
        )
    ids = ", ".join(f"[{i}]" for i in sorted(session.sources))
    if user_answer_mode:
        return (
            f"SESSION: {sid}\n"
            f"STATUS: QUELLEN_GELADEN ({n}: {ids})\n"
            "Nächster Schritt: Sende ausschließlich den Abschnitt zwischen\n"
            "  === NUTZER_ANTWORT === und === ENDE NUTZER_ANTWORT ===\n"
            "wörtlich als Chat-Antwort. Kein weiteres Tool, keine Tool-Syntax, nichts zusammenfassen."
        )
    if report_mode:
        return (
            f"SESSION: {sid}\n"
            f"STATUS: QUELLEN_GELADEN ({n}: {ids})\n"
            "Nächster Schritt (Pflichtfolge):\n"
            f"  2) Bericht NUR aus dem unten stehenden Tool-Text schreiben, jede Tatsache mit [n].\n"
            f"  3) verify_citations(session_id=\"{sid}\", report_text=<Ihr Bericht>).\n"
            f"  4) finalize_report(session_id=\"{sid}\", report_text=<gleicher Bericht>) — "
            "NUR diesen finalize_report-Text unverändert an den Nutzer senden.\n"
            "VERBOTEN: verify_citations/finalize_report vor Schritt 1 (prepare_report/deep_research) oder ohne [n] im Tool-Text."
        )
    return (
        f"SESSION: {sid}\n"
        f"STATUS: QUELLEN_GELADEN ({n}: {ids})\n"
        "Nächster Schritt: Nur noch Fließtext an den Nutzer (kein weiteres Tool, kein Tool-Call im Text).\n"
        "  1) Zusammenfassung mit [n] aus dem untenstehenden Text.\n"
        "  2) Den Block „Quellenverzeichnis“ am Ende der Tool-Antwort unverändert anfügen.\n"
        "Bei truncated: search_in_source/get_chunk. Optional: finalize_report für geprüften Bericht."
    )