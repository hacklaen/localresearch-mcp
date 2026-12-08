"""HTTP-Abruf und Extraktion (HTML via trafilatura, PDF via pypdf).

Redirects werden **manuell** gefolgt (``follow_redirects=False``), damit jede Ziel-URL
erneut ``check_url`` durchläuft.

Bot-Schutz
----------
Viele Leitlinien-Server liefern kurze HTML-Seiten (Anubis, Cloudflare). ``looks_like_bot_page``
verwirft sie früh, damit sie nicht als „Treffer mit Text“ ins Modell gelangen.

Größenlimits
------------
``MAX_BYTES`` beim Streamen; ``MAX_PDF_PAGES`` begrenzt PDFs (Leitlinien können lang sein).
"""
import io
import logging
import re
from urllib.parse import urljoin

import httpx

from . import config
from .security import check_url, robots_allowed, BlockedURL, note_fetch

logging.getLogger("pypdf").setLevel(logging.ERROR)

BOT_MARKERS = (
    "proof of work", "anubis", "checking your browser", "just a moment", "verify you are human",
    "enable javascript and cookies", "attention required", "dein browser wird geprüft", "ihr browser wird überprüft",
    "access denied", "are you a robot", "captcha",
)

def looks_like_bot_page(text: str) -> bool:
    """Kurze Texte, die eine Bot-Schutz-/Sperrseite statt Inhalt sind."""
    if len(text) > 4000:
        return False
    low = text[:2000].lower()
    return any(m in low for m in BOT_MARKERS)

def _extract_html(html: str, url: str) -> str:
    import trafilatura
    return trafilatura.extract(html, url=url, include_comments=False, include_tables=True) or ""

def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages[: config.MAX_PDF_PAGES])

async def fetch_text(client: httpx.AsyncClient, url: str) -> tuple[str, str]:
    """Gibt (bereinigter Text, finale URL nach Redirects) zurück."""
    cur = url
    for _ in range(config.MAX_REDIRECTS + 1):
        check_url(cur)
        note_fetch(cur)
        if not await robots_allowed(client, cur):
            raise BlockedURL(f"robots.txt verbietet: {cur}")
        async with client.stream("GET", cur, timeout=config.FETCH_TIMEOUT, follow_redirects=False) as r:
            if r.status_code in (301, 302, 303, 307, 308):
                loc = r.headers.get("location")
                if not loc:
                    raise ValueError("Redirect ohne Ziel")
                cur = urljoin(cur, loc)
                continue
            if r.status_code != 200:
                raise ValueError(f"HTTP {r.status_code}")
            ctype = r.headers.get("content-type", "").lower()
            buf = bytearray()
            async for chunk in r.aiter_bytes():
                buf.extend(chunk)
                if len(buf) > config.MAX_BYTES:
                    raise ValueError("Antwort zu groß")
            if "pdf" in ctype or cur.lower().endswith(".pdf"):
                text = _extract_pdf(bytes(buf))
            elif "html" in ctype or "text" in ctype or not ctype:
                html = bytes(buf).decode(r.encoding or "utf-8", errors="replace")
                html = re.sub(r"<!--.*?-->", " ", html, flags=re.DOTALL)
                text = _extract_html(html, cur) if "html" in ctype or "<html" in html[:500].lower() else html
            else:
                raise ValueError(f"Inhaltstyp nicht unterstützt: {ctype}")
            text = re.sub(r"[ \t]+", " ", text).strip()
            if looks_like_bot_page(text):
                raise ValueError("Bot-Schutzseite statt Inhalt")
            if len(text) < config.MIN_TEXT_CHARS:
                raise ValueError("zu wenig Text")
            return text, cur
    raise ValueError("zu viele Weiterleitungen")