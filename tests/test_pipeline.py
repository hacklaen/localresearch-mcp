import pytest
from localresearch import config
from localresearch.models import Doc
from localresearch.pipeline import (
    normalize_url, dedup, keyword_filter, wants_recent, truncate,
    query_looks_english, doc_body, format_results,
)
from localresearch.security import check_url, BlockedURL

def test_normalize_strips_tracking():
    assert normalize_url("https://A.com/x/?utm_source=n&id=1#f") == "https://a.com/x?id=1"

def test_dedup_keeps_first_and_distinct_paths():
    d = [Doc("a", "https://a.com/x?utm_x=1"), Doc("b", "https://a.com/x"), Doc("c", "https://a.com/y")]
    assert [x.title for x in dedup(d)] == ["a", "c"]

def test_keyword_filter_title_double_and_drop():
    docs = [Doc("irrelevant", "https://1", snippet="nichts"),
            Doc("Melanom Therapie", "https://2", snippet="x"),
            Doc("x", "https://3", snippet="Melanom")]
    out = keyword_filter(docs, "Melanom Therapie")
    assert [d.url for d in out] == ["https://2", "https://3"]

def test_short_words_ignored():
    assert keyword_filter([Doc("a", "https://1")], "ein am") == [Doc("a", "https://1")]

def test_recent():
    assert wants_recent("FPGA News") and not wants_recent("Melanom Therapie")

def test_truncate():
    assert len(truncate("wort " * 100, 50)) <= 55

@pytest.mark.parametrize("q,en", [
    ("basal cell carcinoma guideline", True),
    ("Melanom Therapie Leitlinie", False),
    ("am", False),
])
def test_query_looks_english(q, en):
    assert query_looks_english(q) is en

def test_doc_body_skips_second_truncate_when_excerpted():
    d = Doc("t", "https://x", text="x" * 8000, meta={"excerpted": True})
    assert len(doc_body(d)) == 8000

def test_doc_body_truncates_unexcerpted_text(monkeypatch):
    monkeypatch.setattr(config, "MAX_CHARS_PER_PAGE", 80)
    d = Doc("t", "https://x", text="wort " * 100)
    assert len(doc_body(d)) <= 85

def test_format_results_total_char_cap(monkeypatch):
    monkeypatch.setattr(config, "MAX_TOTAL_CHARS", 800)
    monkeypatch.setattr(config, "MAX_CHARS_PER_PAGE", 200)
    blocks = [("Suche", [Doc(f"T{i}", f"https://{i}.example", text="inhalt " * 40) for i in range(8)])]
    out = format_results(blocks, [])
    assert len(out) <= 900
    assert "LR_MAX_TOTAL_CHARS" in out

@pytest.mark.parametrize("u", ["file:///etc/passwd", "ftp://x.de", "http://127.0.0.1:8080", "http://localhost/", "http://192.168.1.1/", "http://169.254.169.254/"])
def test_ssrf_blocked(u):
    with pytest.raises(BlockedURL):
        check_url(u)
