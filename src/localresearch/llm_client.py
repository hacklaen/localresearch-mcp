"""Optionaler Aufruf der OpenAI-kompatiblen LM-Studio-API."""
from __future__ import annotations

import json

import httpx

from . import config
from .sessions import Session, get_source


async def summarize_source(session: Session, source_id: int, question: str, client: httpx.AsyncClient) -> str:
    if not config.LLM_ENABLED:
        return (
            "summarize_source ist deaktiviert (LR_LLM_ENABLED=0). "
            "Setze LR_LLM_ENABLED=1 und LR_LLM_BASE_URL / LR_LLM_MODEL in der MCP-env."
        )
    rec = get_source(session, source_id)
    text = rec.full_text or rec.text
    if not text:
        return f"FEHLER: Quelle [{source_id}] hat keinen Text."
    prompt = (
        f"Extrahiere nur Fakten aus dem unten stehenden Quelltext. "
        f"Frage: {question}\n"
        f"Antworte als JSON-Liste von Objekten mit keys fact, source_id (immer {source_id}). "
        f"Keine Vermutungen.\n\n---\n{text[:12000]}"
    )
    url = config.LLM_BASE_URL.rstrip("/") + "/chat/completions"
    body = {
        "model": config.LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "max_tokens": 2000,
    }
    try:
        r = await client.post(url, json=body, timeout=config.LLM_TIMEOUT)
        r.raise_for_status()
        data = r.json()
        content = data["choices"][0]["message"]["content"]
        return f"SESSION: {session.session_id}\nFaktenliste (Quelle [{source_id}]):\n{content}"
    except Exception as e:
        return f"FEHLER bei LM-Aufruf: {e}"


def export_markdown(session: Session) -> str:
    reports = config.HOME / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    from datetime import date

    fname = f"report-{session.session_id[:8]}-{date.today().isoformat()}.md"
    path = reports / fname
    lines = [f"# Recherche {session.session_id}", "", f"Frage: {session.question}", ""]
    for sid in sorted(session.sources):
        r = session.sources[sid]
        lines.extend([f"## [{sid}] {r.title}", f"- URL: {r.url}", "", r.text or "(kein Text)", ""])
    path.write_text("\n".join(lines), encoding="utf-8")
    return f"SESSION: {session.session_id}\nBericht gespeichert: {path}"