import asyncio
import httpx
from localresearch.sources import pubmed as pm

def art(pmid, title="T", vern=None, abstract="Abstract Text", ptypes=("Journal Article",), year="2023"):
    v = f"<VernacularTitle>{vern}</VernacularTitle>" if vern else ""
    a = f"<Abstract><AbstractText>{abstract}</AbstractText></Abstract>" if abstract else ""
    pts = "".join(f"<PublicationType>{t}</PublicationType>" for t in ptypes)
    return (f"<PubmedArticle><MedlineCitation><PMID>{pmid}</PMID><Article><Journal><Title>JDDG</Title>"
            f"<JournalIssue><PubDate><Year>{year}</Year></PubDate></JournalIssue></Journal>"
            f"<ArticleTitle>{title}</ArticleTitle>{v}{a}<PublicationTypeList>{pts}</PublicationTypeList>"
            f"</Article></MedlineCitation></PubmedArticle>")

def wrap(*arts):
    return "<PubmedArticleSet>" + "".join(arts) + "</PubmedArticleSet>"

def test_vernacular_title_replaces_not_available():
    d = pm.parse_articles(wrap(art("1", title="[Not Available].", vern="Vulvamalignome: eine Betrachtung")))
    assert d[0].title == "Vulvamalignome: eine Betrachtung"

def test_missing_abstract_is_marked_and_types_listed():
    d = pm.parse_articles(wrap(art("2", abstract="", ptypes=("Journal Article", "Practice Guideline"))))[0]
    assert "Kein Abstract" in d.text and "Typ: Practice Guideline" in d.text
    assert d.meta["has_abstract"] is False and "Journal Article" not in d.text

def test_preferred_term_quotes_types():
    t = pm.preferred_term("basal cell carcinoma", ["Practice Guideline", "Review"])
    assert t == '(basal cell carcinoma) AND ("Practice Guideline"[pt] OR "Review"[pt])'

def _client(calls):
    def handler(req):
        p = dict(req.url.params)
        if "esearch" in req.url.path:
            calls.append(p["term"])
            ids = ["2"] if "[pt]" in p["term"] else ["1", "2", "3"]
            return httpx.Response(200, json={"esearchresult": {"idlist": ids}})
        ids = p["id"].split(",")
        return httpx.Response(200, text=wrap(*[art(i, title=f"Titel {i}") for i in reversed(ids)]))
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))

def test_preferred_hits_come_first_and_are_deduplicated():
    calls = []
    async def go():
        async with _client(calls) as c:
            return await pm.PubMed().search(c, "bcc therapy", limit=5)
    docs = asyncio.run(go())
    assert [d.meta["pmid"] for d in docs] == ["2", "1", "3"]
    assert any("[pt]" in t for t in calls) and len(calls) == 2

def test_prefer_query_failure_adds_warning():
    calls = []

    def handler(req):
        p = dict(req.url.params)
        if "esearch" in req.url.path and "[pt]" in p["term"]:
            return httpx.Response(500, text="err")
        if "esearch" in req.url.path:
            return httpx.Response(200, json={"esearchresult": {"idlist": ["1"]}})
        return httpx.Response(200, text=wrap(art("1")))

    warnings = []

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            return await pm.PubMed().search(c, "bcc", warnings=warnings)

    docs = asyncio.run(go())
    assert docs and any("bevorzugte" in w for w in warnings)

def test_prefer_off_does_single_query():
    calls = []
    async def go():
        async with _client(calls) as c:
            return await pm.PubMed(prefer=[]).search(c, "bcc therapy", limit=5)
    docs = asyncio.run(go())
    assert [d.meta["pmid"] for d in docs] == ["1", "2", "3"] and len(calls) == 1
