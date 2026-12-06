import httpx
from ..models import Doc

class Wikipedia:
    def __init__(self, lang: str):
        self.lang = lang
        self.name = f"wikipedia-{lang}"

    async def search(self, client: httpx.AsyncClient, query: str, *, recent: bool = False, limit: int = 3) -> list[Doc]:
        r = await client.get(
            f"https://{self.lang}.wikipedia.org/w/api.php",
            params={"action": "query", "format": "json", "generator": "search", "gsrsearch": query,
                    "gsrlimit": limit, "prop": "extracts", "exintro": 1, "explaintext": 1, "exlimit": "max",
                    "redirects": 1},
            timeout=10,
        )
        r.raise_for_status()
        pages = (r.json().get("query") or {}).get("pages") or {}
        docs = []
        for p in sorted(pages.values(), key=lambda x: x.get("index", 99)):
            text = (p.get("extract") or "").strip()
            if text:
                docs.append(Doc(title=p["title"], url=f"https://{self.lang}.wikipedia.org/?curid={p['pageid']}",
                                text=text, source=self.name))
        return docs
