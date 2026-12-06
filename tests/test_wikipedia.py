import asyncio
import httpx
import pytest
from localresearch.sources.wikipedia import Wikipedia

def test_english_query_filters_irrelevant_de_wiki(monkeypatch):
    data = {
        "query": {
            "pages": {
                "1": {"pageid": 1, "title": "Brachytherapie", "index": 0, "extract": "Strahlentherapie Form."},
                "2": {"pageid": 2, "title": "Basal cell carcinoma", "index": 1, "extract": "Basal cell carcinoma is a skin cancer."},
            }
        }
    }

    def handler(req):
        return httpx.Response(200, json=data)

    warnings = []

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await Wikipedia("de").search(client, "basal cell carcinoma treatment", warnings=warnings)

    docs = asyncio.run(go())
    assert len(docs) == 1
    assert docs[0].title == "Basal cell carcinoma"
    assert any("themenfremde" in w for w in warnings)