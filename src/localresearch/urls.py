"""URL-Normalisierung (von pipeline und sessions gemeinsam genutzt)."""
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

TRACKING = ("utm_", "fbclid", "gclid", "mc_", "ref_", "igshid")


def normalize_url(url: str) -> str:
    p = urlparse(url.strip())
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not k.lower().startswith(TRACKING)]
    path = p.path.rstrip("/") or "/"
    return urlunparse((p.scheme.lower(), p.netloc.lower(), path, "", urlencode(q), ""))