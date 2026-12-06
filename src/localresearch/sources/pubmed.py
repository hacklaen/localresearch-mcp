"""PubMed über NCBI E-Utilities (esearch + efetch XML).

Qualitätsstrategie
------------------
Zuerst Suche mit ``prefer``-Publikationstypen (Leitlinie, Review, …), dann Auffüllen
mit normalen Treffern. ``[Not Available]``-Titel werden durch ``VernacularTitle`` ersetzt.

Treffer landen als **direct** Docs mit vollem Abstract-Text — kein ``fetch_text`` nötig.
``warnings`` meldet API-Probleme bei der Prefer-Suche, ohne die Hauptsuche abzubrechen.
"""
import xml.etree.ElementTree as ET

import httpx

from .. import config
from ..models import Doc

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
DEFAULT_PREFER = ["Practice Guideline", "Guideline", "Systematic Review", "Meta-Analysis", "Review"]
NO_ABSTRACT = "(Kein Abstract in PubMed hinterlegt; Inhalt nur über die Quell-URL abrufbar.)"
SKIP_TYPES = {"Journal Article", "English Abstract"}


def preferred_term(query: str, prefer: list[str]) -> str:
    types = " OR ".join(f'"{t}"[pt]' for t in prefer)
    return f"({query}) AND ({types})"


def _title(art) -> str:
    t = art.find(".//ArticleTitle")
    title = "".join(t.itertext()).strip() if t is not None else ""
    if not title or title.strip("[]. ").lower() == "not available":
        v = art.find(".//VernacularTitle")
        title = "".join(v.itertext()).strip() if v is not None else ""
    return title


def parse_articles(xml_text: str) -> list[Doc]:
    docs = []
    for art in ET.fromstring(xml_text).findall(".//PubmedArticle"):
        pmid = art.findtext(".//MedlineCitation/PMID") or art.findtext(".//PMID") or ""
        title = _title(art)
        abstract = " ".join("".join(a.itertext()).strip() for a in art.findall(".//Abstract/AbstractText")).strip()
        journal = art.findtext(".//Journal/Title") or ""
        year = art.findtext(".//JournalIssue/PubDate/Year") or (art.findtext(".//JournalIssue/PubDate/MedlineDate") or "")[:4]
        types = [(p.text or "").strip() for p in art.findall(".//PublicationTypeList/PublicationType")]
        types = [t for t in types if t and t not in SKIP_TYPES]
        head = f"{journal} {year}.".strip()
        if types:
            head += f" Typ: {', '.join(types)}."
        if title:
            docs.append(Doc(title=title, url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                            text=f"{head} {abstract or NO_ABSTRACT}", source="pubmed",
                            meta={"pmid": pmid, "has_abstract": bool(abstract), "types": types}))
    return docs


class PubMed:
    name = "pubmed"

    def __init__(self, prefer: list[str] | None = None):
        self.prefer = DEFAULT_PREFER if prefer is None else prefer

    async def _esearch(self, client, term, retmax, recent, common) -> list[str]:
        s = await client.get(f"{BASE}/esearch.fcgi", params={**common, "db": "pubmed", "term": term,
                             "retmode": "json", "retmax": retmax, "sort": "date" if recent else "relevance"}, timeout=15)
        s.raise_for_status()
        return s.json()["esearchresult"].get("idlist", [])

    async def search(self, client: httpx.AsyncClient, query: str, *, recent: bool = False, limit: int = 5,
                     warnings: list[str] | None = None) -> list[Doc]:
        common = {"tool": "localresearch-mcp"}
        if config.NCBI_EMAIL:
            common["email"] = config.NCBI_EMAIL
        ids: list[str] = []
        if self.prefer:
            try:
                ids = await self._esearch(client, preferred_term(query, self.prefer), max(2, limit // 2 + 1), recent, common)
            except Exception as e:
                if warnings is not None:
                    msg = f"PubMed (bevorzugte Publikationstypen): {e}"
                    if msg not in warnings:
                        warnings.append(msg)
                ids = []
        for i in await self._esearch(client, query, limit, recent, common):
            if i not in ids:
                ids.append(i)
        ids = ids[:limit]
        if not ids:
            return []
        f = await client.get(f"{BASE}/efetch.fcgi", params={**common, "db": "pubmed", "id": ",".join(ids),
                             "retmode": "xml"}, timeout=20)
        f.raise_for_status()
        docs = parse_articles(f.text)
        order = {pid: n for n, pid in enumerate(ids)}
        docs.sort(key=lambda d: order.get(d.meta.get("pmid", ""), 99))
        return docs
