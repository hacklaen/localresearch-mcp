"""Fertige Nutzerantwort aus Session-Quellen (extractiv oder optional LLM)."""
from __future__ import annotations

import re
from pathlib import Path

import httpx

from . import config
from .chunks import TextChunk, rank_chunks, split_into_chunks
from .sessions import Session

_SENT = re.compile(r"(?<=[.!?])\s+")
_WIKI_FOOT = re.compile(r"\[\d+\]")
_WIKI_EDIT = re.compile(r"\[Bearbeiten[^\]]*\]")


def _parse_topics(question: str) -> list[str]:
    q = question.strip()
    tail = q.split(":", 1)[-1] if ":" in q else q
    parts = re.split(r"[,;]", tail)
    return [p.strip() for p in parts if len(p.strip()) > 3][:8]


def _match_topic(text: str, topics: list[str]) -> str | None:
    tl = text.lower()
    for t in topics:
        for w in re.findall(r"\w+", t):
            if len(w) >= 5 and w.lower() in tl:
                return t
        if len(t) >= 4 and t.lower()[:6] in tl:
            return t
    return None


def normalize_answer_markdown(answer: str, question: str = "") -> str:
    """AnythingLLM/Chat: H1 vor dem ersten ###, Leerzeile nach jeder ###-Zeile (Markdown-Parser)."""
    body = answer.strip()
    if not body:
        return body
    if not re.match(r"^#\s", body):
        title = (question.strip().splitlines()[0] if question.strip() else "Recherche")[:120]
        body = f"# {title}\n\n{body}"
    fixed: list[str] = []
    for line in body.splitlines():
        fixed.append(line)
        if re.match(r"^###\s+\S", line):
            fixed.append("")
    result = "\n".join(fixed)
    while "\n\n\n" in result:
        result = result.replace("\n\n\n", "\n\n")
    return result.strip()


def _clean_excerpt_source(text: str) -> str:
    """Wikipedia-Fußnoten [37] etc. entfernen — Zitate kommen nur als [n] vom Server."""
    text = _WIKI_EDIT.sub("", text)
    text = _WIKI_FOOT.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def _is_boilerplate_sentence(sent: str) -> bool:
    s = sent.strip()
    if len(s) < 12:
        return False
    low = s.lower()
    if low.startswith("willkommen") and (
        "artikel" in low or "beitrag" in low or "website" in low or "blog" in low
    ):
        return True
    prefixes = (
        "herzlich willkommen",
        "in diesem artikel",
        "in unserem artikel",
        "in diesem beitrag",
        "welcome to our",
        "welcome to the",
    )
    return any(low.startswith(p) for p in prefixes)


def _excerpt(text: str, max_sents: int = 3) -> str:
    text = re.sub(r"\s+", " ", text.strip())
    sents = [s.strip() for s in _SENT.split(text) if s.strip() and not _is_boilerplate_sentence(s)]
    if not sents:
        sents = [s.strip() for s in _SENT.split(text) if s.strip()]
    out = " ".join(sents[:max_sents]).strip()
    return out if out else text[:500]


def build_extractive_answer(session: Session, question: str) -> str:
    topics = _parse_topics(question)
    items: list[tuple[int, TextChunk]] = []
    for sid in sorted(session.sources):
        rec = session.sources[sid]
        text = rec.full_text or rec.text or ""
        for c in split_into_chunks(text):
            items.append((sid, c))
    if not items:
        return "Es konnten keine auswertbaren Quellentexte geladen werden."

    chunks_only = [c for _, c in items]
    rank_chunks(chunks_only, question, *topics)
    scored = sorted(
        ((items[i][0], chunks_only[i]) for i in range(len(items))),
        key=lambda x: (-x[1].relevance, x[0], x[1].n),
    )
    seen: set[str] = set()
    picked: list[tuple[str | None, int, str]] = []
    for sid, ch in scored:
        if ch.relevance <= 0 and picked:
            continue
        key = ch.text[:100]
        if key in seen:
            continue
        seen.add(key)
        topic = _match_topic(ch.text, topics) if topics else None
        picked.append((topic, sid, _excerpt(_clean_excerpt_source(ch.text))))
        if len(picked) >= 12:
            break

    if not picked:
        sid, ch = scored[0]
        picked = [(None, sid, _excerpt(_clean_excerpt_source(ch.text)))]

    by_topic: dict[str | None, list[tuple[int, str]]] = {}
    for topic, sid, excerpt in picked:
        by_topic.setdefault(topic, []).append((sid, excerpt))

    lines: list[str] = []
    order = topics + [None] if topics else [None]
    used: set[str | None] = set()
    for topic in order:
        if topic in used or topic not in by_topic:
            continue
        used.add(topic)
        if topic:
            lines.append(f"### {topic}")
            lines.append("")
        else:
            if topics:
                lines.append("### Weitere Informationen")
                lines.append("")
        for sid, excerpt in by_topic[topic]:
            if not excerpt.endswith((".", "!", "?")):
                excerpt = excerpt.rstrip(",;") + "."
            lines.append(f"{excerpt} [{sid}]")
        lines.append("")

    for topic, entries in by_topic.items():
        if topic in used:
            continue
        title = topic or "Überblick"
        lines.append(f"### {title}")
        lines.append("")
        for sid, excerpt in entries:
            lines.append(f"{excerpt} [{sid}]")
        lines.append("")

    return "\n".join(lines).strip()


async def _llm_answer(session: Session, question: str, client: httpx.AsyncClient) -> str:
    if not config.LLM_ENABLED:
        return ""
    parts: list[str] = []
    for sid in sorted(session.sources):
        r = session.sources[sid]
        blob = (r.text or "")[:4500]
        parts.append(f"[{sid}] {r.title}\n{blob}")
    material = "\n\n".join(parts)[:30000]
    prompt = (
        "Schreibe eine sachliche Antwort auf Deutsch in Markdown. Nur Fakten aus den Quellen unten.\n"
        "Jede Tatsache mit Quellen-ID [n] am Satzende (nur IDs aus den Quellenköpfen).\n"
        "Abschnitte mit ### Überschrift (eigene Zeile, Leerzeile danach). Kein Quellenverzeichnis (Server).\n"
        "Keine Tool-Aufrufe, kein JSON, keine Meta-Erklärungen.\n\n"
        f"Frage: {question.strip()}\n\nQuellen:\n{material}"
    )
    url = config.LLM_BASE_URL.rstrip("/") + "/chat/completions"
    body = {
        "model": config.LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.15,
        "max_tokens": 2500,
    }
    r = await client.post(url, json=body, timeout=config.LLM_TIMEOUT)
    r.raise_for_status()
    content = r.json()["choices"][0]["message"]["content"]
    return content.strip()


def package_user_reply(session: Session, answer: str, bibliography: str, *, answer_path: Path | None = None) -> str:
    """Markdown für Chat/Datei: Antwort + Quellenverzeichnis + kurze Fußnote."""
    lines = [answer.rstrip(), "", bibliography.rstrip()]
    if answer_path:
        lines.append("")
        lines.append(f"_Backup: `{answer_path}` · Session `{session.session_id}`_")
    else:
        lines.append("")
        lines.append(f"_Recherche-Session: `{session.session_id}`_")
    return "\n".join(lines)


def persist_user_answer(session: Session, text: str) -> Path:
    """Schreibt die fertige Antwort nach LR_HOME (AnythingLLM zeigt oft keinen Tool-Text)."""
    config.HOME.mkdir(parents=True, exist_ok=True)
    answers = config.HOME / "answers"
    answers.mkdir(exist_ok=True)
    last = config.HOME / "last_answer.md"
    last.write_text(text, encoding="utf-8")
    (answers / f"{session.session_id}.md").write_text(text, encoding="utf-8")
    return last


def answer_delivery_prefix(path: Path) -> str:
    return f"<!-- localresearch: Volltext auch in `{path}` -->\n\n"


async def build_user_answer(session: Session, question: str) -> str:
    q = question.strip() or (session.question or "").strip() or "Recherche"
    if config.LLM_ENABLED:
        try:
            async with httpx.AsyncClient() as client:
                llm = await _llm_answer(session, q, client)
            if llm:
                return normalize_answer_markdown(llm, q)
        except Exception:
            pass
    return normalize_answer_markdown(build_extractive_answer(session, q), q)