import pytest
from localresearch.models import Doc
from localresearch.pipeline import normalize_url, dedup, keyword_filter, wants_recent, truncate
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

@pytest.mark.parametrize("u", ["file:///etc/passwd", "ftp://x.de", "http://127.0.0.1:8080", "http://localhost/", "http://192.168.1.1/", "http://169.254.169.254/"])
def test_ssrf_blocked(u):
    with pytest.raises(BlockedURL):
        check_url(u)
