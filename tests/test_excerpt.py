import asyncio
import re
import httpx
import pytest
from localresearch import fetch
from localresearch.pipeline import excerpt, _chunks

FRONT = "\n".join(f"Prof. Dr. Name{i}, Klinik fuer Dermatologie, Universitaet Stadt{i}, Land" for i in range(120))
BODY = ("Abstract: Guideline for the treatment of basal cell carcinoma.\n"
        + FRONT + "\n"
        + "Recommendation 7: First-line treatment of basal cell carcinoma is complete surgery with histological control.\n"
        + "Unrelated paragraph about funding and conflicts of interest of the panel members.\n" * 30
        + "Immunotherapy with cemiplimab is a second-line treatment after hedgehog inhibitor failure.\n")

def test_short_text_is_returned_unchanged():
    assert excerpt("kurzer Text", "basal cell", 6000) == "kurzer Text"

def test_excerpt_finds_relevant_passages_beyond_the_front_matter():
    out = excerpt(BODY, "basal cell carcinoma treatment guideline", 3000)
    assert len(out) <= 3300
    assert "First-line treatment" in out
    assert out.startswith("Abstract: Guideline")
    assert "[…]" in out

def test_excerpt_keeps_original_order():
    out = excerpt(BODY, "basal cell carcinoma treatment cemiplimab", 3000)
    assert out.index("First-line") < out.index("cemiplimab")

def test_without_keywords_falls_back_to_head():
    out = excerpt("wort " * 3000, "ein am", 500)
    assert out.endswith("[…]") and len(out) <= 510

def test_chunks_respect_size():
    assert all(len(c) <= 700 for c in _chunks("x" * 5000 + "\n" + "y " * 900))

@pytest.mark.parametrize("text", [
    "Dein Browser wird geprüft! Dies ist eine Schutzmaßnahme gegen Bots ... Anubis benötigt moderne JavaScript-Funktionen",
    "Just a moment... Checking your browser before accessing the site.",
    "Please verify you are human by completing the captcha.",
])
def test_bot_pages_detected(text):
    assert fetch.looks_like_bot_page(text)

def test_long_real_article_is_not_flagged():
    assert not fetch.looks_like_bot_page("Captcha systems are discussed. " + "Inhalt " * 1000)

def test_fetch_rejects_bot_page(monkeypatch):
    async def ok(*a, **k): return True
    monkeypatch.setattr(fetch, "check_url", lambda u: u)
    monkeypatch.setattr(fetch, "_extract_html", lambda html, url: re.sub(r"<[^>]+>", "", html))
    monkeypatch.setattr(fetch, "robots_allowed", ok)
    body = "<html><body><p>Dein Browser wird geprüft! " + "Anubis Proof of Work. " * 20 + "</p></body></html>"
    def handler(req):
        return httpx.Response(200, headers={"content-type": "text/html"}, text=body)
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            return await fetch.fetch_text(c, "https://example.org/x")
    with pytest.raises(ValueError, match="Bot-Schutz"):
        asyncio.run(go())
