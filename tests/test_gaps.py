from localresearch.gaps import detect_gaps
from localresearch.models import Doc
from localresearch.sessions import Session, SourceRecord


def test_detect_gaps_notes_missing_terms_and_failed():
    s = Session(session_id="t")
    s.sources[1] = SourceRecord(
        id=1, url="https://a.de", canonical_url="https://a.de", title="A", domain="a.de",
        fetched="failed", text="",
    )
    blocks = [("web", [Doc(title="Other", url="https://b.de", text="unrelated", source="web")])]
    gaps = detect_gaps(s, ["Solingen Einwohnerzahl"], blocks, ["Seite nicht lesbar"])
    assert any("Begriff" in g or "nicht abrufbar" in g for g in gaps)