import pytest

from localresearch.models import Doc
from localresearch.urls import normalize_url
from localresearch.sessions import Session, register_doc, resolve_session, save_session, load_session


@pytest.fixture
def tmp_home(tmp_path, monkeypatch):
    monkeypatch.setattr("localresearch.config.HOME", tmp_path)
    monkeypatch.setattr("localresearch.sessions._active_session_id", None)


def test_stable_source_id_same_url(tmp_home):
    s = resolve_session(new_session=True)
    d1 = Doc(title="A", url="https://Example.com/page?utm_source=x", text="a" * 300, source="web")
    r1 = register_doc(s, d1, query_context="test")
    d2 = Doc(title="A2", url="https://example.com/page", text="b" * 300, source="web")
    r2 = register_doc(s, d2, query_context="test")
    assert r1.id == r2.id
    assert normalize_url(r1.canonical_url) == normalize_url(r2.canonical_url)


def test_session_persist_roundtrip(tmp_home):
    s = resolve_session(new_session=True, question="Solingen?")
    register_doc(s, Doc(title="T", url="https://wikipedia.org/wiki/S", text="x" * 250, source="wiki"))
    save_session(s)
    loaded = load_session(s.session_id)
    assert loaded and loaded.question == "Solingen?"
    assert len(loaded.sources) == 1