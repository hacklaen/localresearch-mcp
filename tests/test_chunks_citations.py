from localresearch.chunks import search_chunks, split_into_chunks
from localresearch.citations import bibliography_block, verify_citations
from localresearch.models import Doc
from localresearch.sessions import Session, SourceRecord, register_doc


def test_bm25_search_prefers_relevant_chunk():
    text = "Einleitung allgemein.\n\nSolingen liegt in Nordrhein-Westfalen.\n\nFooter unrelated."
    chunks = split_into_chunks(text, size=80, overlap=10)
    hits = search_chunks(chunks, "Solingen NRW", top_k=1)
    assert hits and "Solingen" in hits[0].text


def test_bibliography_block_lists_urls():
    s = Session(session_id="t")
    s.sources[1] = SourceRecord(
        id=1,
        url="https://example.org/solingen",
        canonical_url="https://example.org/solingen",
        title="Solingen",
        domain="example.org",
        text="x",
    )
    block = bibliography_block(s)
    assert "## Quellenverzeichnis" in block
    assert "**[1]** Solingen" in block
    assert "https://example.org/solingen" in block
    assert "\n\n**[1]**" in block or block.count("\n") >= 4


def test_verify_unknown_citation_id():
    s = Session(session_id="t")
    s.sources[1] = SourceRecord(
        id=1, url="https://a.de", canonical_url="https://a.de", title="A", domain="a.de", text="Zahl 42"
    )
    r = verify_citations(s, "Die Stadt hat [9] Einwohner.")
    assert not r["ok"]
    assert any("9" in e for e in r["errors"])