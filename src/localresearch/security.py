"""SSRF-Schutz und robots.txt vor jedem externen Abruf.

``check_url``
-------------
Wird für **jede** URL und **jeden Redirect-Schritt** in ``fetch_text`` aufgerufen.
Nur ``http``/``https``; DNS-Auflösung muss auf **global routable** IPs zeigen (kein
127.0.0.1, RFC1918, Link-Local). DNS-Rebinding zwischen Schritten ist nicht vollständig
ausgeschlossen — bewusst dokumentierte Grenze.

``robots_allowed``
------------------
Pro Origin gecacht; fehlende robots.txt → Abruf erlaubt. Entspricht „ehrlichem“ Crawling
trotz MCP-Nutzung durch ein Einzelplatz-LLM.
"""
import ipaddress
import re
import socket
from collections import defaultdict
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser

import httpx

from . import config

class BlockedURL(Exception):
    """Nutzer-/Modell-sichtbar über fetch-Fehler in research.notes."""
    pass

_file_scheme = re.compile(r"^file:", re.I)
_domain_fetches: defaultdict[str, int] = defaultdict(int)
_session_fetches = 0


def reset_fetch_budgets() -> None:
    global _session_fetches
    _domain_fetches.clear()
    _session_fetches = 0


def note_fetch(url: str) -> None:
    global _session_fetches
    _session_fetches += 1
    if _session_fetches > config.MAX_FETCHES_PER_SESSION:
        raise BlockedURL("Maximale Abrufe pro Session erreicht")
    host = urlparse(url).hostname or ""
    _domain_fetches[host] += 1
    if _domain_fetches[host] > config.MAX_FETCHES_PER_DOMAIN:
        raise BlockedURL(f"Rate-Limit für Domain {host}")


def _is_searxng_host(host: str) -> bool:
    if not host:
        return False
    h = host.lower()
    if h in ("127.0.0.1", "localhost", "::1"):
        try:
            port = config.SEARXNG_PORT
            sx = urlparse(config.SEARXNG_URL)
            return sx.port in (port, None) or str(port) in config.SEARXNG_URL
        except Exception:
            return True
    return False


def check_url(url: str, *, allow_searxng: bool = False) -> str:
    """Erlaubt nur http(s) und nur öffentlich routbare Zieladressen (Ausnahme: lokales SearXNG)."""
    if _file_scheme.match(url.strip()):
        raise BlockedURL("file:// nicht erlaubt")
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise BlockedURL(f"Schema/Host nicht erlaubt: {url}")
    host = p.hostname
    if allow_searxng and _is_searxng_host(host):
        return url
    try:
        infos = socket.getaddrinfo(host, p.port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise BlockedURL(f"DNS-Fehler: {host}") from e
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise BlockedURL(f"Nicht-öffentliche Adresse blockiert: {host} -> {ip}")
    return url

_robots_cache: dict[str, RobotFileParser | None] = {}

async def robots_allowed(client: httpx.AsyncClient, url: str) -> bool:
    p = urlparse(url)
    origin = f"{p.scheme}://{p.netloc}"
    if origin not in _robots_cache:
        rp = RobotFileParser()
        try:
            check_url(origin)
            r = await client.get(urljoin(origin, "/robots.txt"), timeout=5)
            if r.status_code == 200:
                rp.parse(r.text.splitlines())
                _robots_cache[origin] = rp
            else:
                _robots_cache[origin] = None
        except Exception:
            _robots_cache[origin] = None
    rp = _robots_cache[origin]
    return True if rp is None else rp.can_fetch(config.USER_AGENT, url)