import asyncio

import httpx

from localresearch.sources.wikidoc import WikiDoc, pick_titles, page_text, PATIENT_SUFFIX


def test_pick_titles_both():
    titles = [
        "Melanoma",
        f"Melanoma{PATIENT_SUFFIX}",
        "Psoriasis",
        f"Psoriasis{PATIENT_SUFFIX}",
    ]
    chosen = pick_titles(titles, "both", limit=4)
    assert chosen == [
        "Melanoma",
        f"Melanoma{PATIENT_SUFFIX}",
        "Psoriasis",
        f"Psoriasis{PATIENT_SUFFIX}",
    ]


def test_pick_titles_physician_only():
    titles = ["Melanoma", f"Melanoma{PATIENT_SUFFIX}"]
    assert pick_titles(titles, "physician", limit=2) == ["Melanoma"]


def test_pick_titles_patient_only():
    titles = ["Melanoma", f"Melanoma{PATIENT_SUFFIX}"]
    assert pick_titles(titles, "patient", limit=2) == [f"Melanoma{PATIENT_SUFFIX}"]


def test_wikidoc_search_mock():
    html = "<html><body><p>Basal cell carcinoma overview for clinicians.</p></body></html>"
    parse_json = {"parse": {"text": {"*": html}}}
    opensearch = ["query", ["Basal cell carcinoma"], ["Basal cell carcinoma desc"], ["https://x/bcc"]]

    def handler(req):
        params = dict(req.url.params)
        if params.get("action") == "opensearch":
            return httpx.Response(200, json=opensearch)
        if params.get("action") == "parse":
            return httpx.Response(200, json=parse_json)
        return httpx.Response(404)

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await WikiDoc("physician").search(
                client, "basal cell carcinoma", limit=1
            )

    docs = asyncio.run(go())
    assert len(docs) == 1
    assert "Basal cell carcinoma" in docs[0].title
    assert docs[0].meta.get("wikidoc_audience") == "physician"
    assert "clinicians" in docs[0].text.lower()


def test_page_text_api_error():
    def handler(_req):
        return httpx.Response(200, json={"error": {"code": "missingtitle"}})

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await page_text(client, "NoSuchPage")

    assert asyncio.run(go()) == ""