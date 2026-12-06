"""WikiDoc (www.wikidoc.org) — medizinisches Wiki mit Arzt- und Patientenartikeln.

Technik
-------
* Volltext-Suche über ``action=opensearch`` (die ``generator=search``-API ist auf WikiDoc
  derzeit fehleranfällig).
* Inhalt über ``action=parse`` (HTML) + trafilatura — ``extracts`` ist auf der Instanz nicht aktiv.
* Patientenseiten heißen typisch ``<Thema> (patient information)``; die Arztseite trägt den
  Basis-Titel (z. B. ``Melanoma``).

YAML::

    type: wikidoc
    audience: physician | patient | both   # Standard: both
"""
import httpx

from ..models import Doc

API = "https://www.wikidoc.org/api.php"
PATIENT_SUFFIX = " (patient information)"
AUDIENCES = frozenset({"physician", "patient", "both"})


def _base_title(title: str) -> tuple[str, str]:
    """Gibt (basis, 'physician'|'patient') zurück."""
    if title.endswith(PATIENT_SUFFIX):
        return title[: -len(PATIENT_SUFFIX)], "patient"
    return title, "physician"


def pick_titles(titles: list[str], audience: str, limit: int) -> list[str]:
    """Wählt Titel aus OpenSearch-Ergebnissen; bei ``both`` jeweils Arzt- und Patientenfassung."""
    if audience not in AUDIENCES:
        audience = "both"
    by_base: dict[str, dict[str, str]] = {}
    order: list[str] = []
    for t in titles:
        base, kind = _base_title(t)
        if base not in by_base:
            order.append(base)
            by_base[base] = {}
        by_base[base][kind] = t
    out: list[str] = []
    for base in order:
        pair = by_base[base]
        if audience in ("physician", "both") and "physician" in pair:
            out.append(pair["physician"])
        if audience in ("patient", "both") and "patient" in pair:
            out.append(pair["patient"])
        if len(out) >= limit:
            break
    return out[:limit]


async def page_text(client: httpx.AsyncClient, title: str) -> str:
    r = await client.get(
        API,
        params={"action": "parse", "page": title, "prop": "text", "format": "json"},
        timeout=20,
    )
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        return ""
    html = data.get("parse", {}).get("text", {}).get("*", "")
    if not html:
        return ""
    import trafilatura
    return trafilatura.extract(html, include_comments=False, include_tables=True) or ""


class WikiDoc:
    def __init__(self, audience: str = "both"):
        self.audience = audience if audience in AUDIENCES else "both"
        self.name = f"wikidoc[{self.audience}]"

    async def search(self, client: httpx.AsyncClient, query: str, *, recent: bool = False, limit: int = 4,
                     warnings: list[str] | None = None) -> list[Doc]:
        del recent  # WikiDoc hat kein Zeitfilter
        try:
            r = await client.get(
                API,
                params={"action": "opensearch", "search": query, "limit": max(8, limit * 3), "format": "json"},
                timeout=15,
            )
            r.raise_for_status()
            payload = r.json()
        except Exception as e:
            if warnings is not None:
                warnings.append(f"wikidoc: Suche fehlgeschlagen ({e})")
            return []
        if not isinstance(payload, list) or len(payload) < 4:
            return []
        titles, urls = payload[1], payload[3]
        url_by_title = dict(zip(titles, urls))
        chosen = pick_titles(titles, self.audience, limit)
        docs: list[Doc] = []
        for title in chosen:
            text = await page_text(client, title)
            if not text.strip():
                continue
            _, kind = _base_title(title)
            label = "Patienteninformation" if kind == "patient" else "WikiDoc (Arzt)"
            docs.append(
                Doc(
                    title=f"{title} [{label}]",
                    url=url_by_title.get(title, f"https://www.wikidoc.org/index.php/{title.replace(' ', '_')}"),
                    text=text,
                    source=self.name,
                    meta={"wikidoc_audience": kind},
                )
            )
        if not docs and warnings is not None:
            warnings.append("wikidoc: keine lesbaren Treffer (OpenSearch ok, Parse leer)")
        return docs