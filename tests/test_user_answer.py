import asyncio

from localresearch.research import run_get_research_answer
from localresearch.sessions import Session, SourceRecord, save_session
from localresearch.user_answer import (
    _clean_excerpt_source,
    build_extractive_answer,
    normalize_answer_markdown,
    package_user_reply,
    persist_user_answer,
)


def test_excerpt_drops_willkommen_artikel():
    from localresearch.user_answer import _excerpt

    raw = (
        'Willkommen zu unserem Artikel „Solingen im Portrait". '
        "Die Stadt Solingen liegt in Nordrhein-Westfalen. "
        "Die Fläche beträgt 89,54 km²."
    )
    out = _excerpt(raw, max_sents=3)
    assert "Willkommen" not in out
    assert "Nordrhein-Westfalen" in out


def test_normalize_answer_markdown_adds_h1_and_blank_after_h3():
    raw = "### Geografie\nText hier. [1]"
    out = normalize_answer_markdown(raw, "Stadt Solingen")
    assert out.startswith("# Stadt Solingen\n\n### Geografie\n\nText")
    assert "### Geografie\n\nText" in out


def test_clean_excerpt_strips_wiki_footnotes():
    raw = "Text mit Fußnote[37] und [Bearbeiten | Quelltext bearbeiten] Ende."
    assert "[37]" not in _clean_excerpt_source(raw)
    assert "Bearbeiten" not in _clean_excerpt_source(raw)


def test_extractive_answer_uses_citations():
    s = Session(session_id="t", question="Solingen: Geografie, Einwohnerzahl")
    text = (
        "Solingen liegt im Bergischen Land in Nordrhein-Westfalen.\n\n"
        "Zum 31. Dezember 2025 hatte Solingen 164.621 Einwohner."
    )
    s.sources[1] = SourceRecord(
        id=1,
        url="https://example.org",
        canonical_url="https://example.org",
        title="Solingen",
        domain="example.org",
        text=text,
        full_text=text,
    )
    out = build_extractive_answer(s, s.question)
    assert "[1]" in out
    assert "164" in out or "Bergisch" in out


def test_persist_user_answer(tmp_path, monkeypatch):
    monkeypatch.setenv("LR_HOME", str(tmp_path))
    from localresearch import config

    monkeypatch.setattr(config, "HOME", tmp_path)
    s = Session(session_id="s1", question="Q")
    p = persist_user_answer(s, "## Antwort\n\nText.")
    assert p == tmp_path / "last_answer.md"
    assert p.read_text(encoding="utf-8").startswith("## Antwort")
    assert (tmp_path / "answers" / "s1.md").exists()


def test_package_and_get_research_answer(tmp_path, monkeypatch):
    monkeypatch.setenv("LR_HOME", str(tmp_path))
    from localresearch import config

    monkeypatch.setattr(config, "HOME", tmp_path)
    s = Session(session_id="abc-123", question="Q")
    s.user_answer_text = package_user_reply(s, "### T\nFakt. [1]", "---\nQuellenverzeichnis\n\n[1] T | u")
    save_session(s)
    text = asyncio.run(run_get_research_answer("abc-123"))
    assert "Fakt. [1]" in text
    assert "Quellenverzeichnis" in text