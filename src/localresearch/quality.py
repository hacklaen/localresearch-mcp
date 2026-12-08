"""Quellen-Heuristik: Domain-Klassen, Listicle/SEO-Signale, kombinierter Score."""
from __future__ import annotations

import re
from urllib.parse import urlparse

import yaml

from . import config

_LISTICLE = re.compile(
    r"\b(\d+\s+(things|ways|reasons|facts)|top\s+\d+|best\s+\d+|you\s+need\s+to\s+know)\b",
    re.I,
)

_CACHE: dict | None = None


def _load_rules() -> dict:
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    paths = [config.CONFIG_LOCAL_DIR / "source_quality.yml", config.CONFIG_DIR / "source_quality.yml"]
    data: dict = {"domains": {}, "weights": {"high": 3, "medium": 1, "low": -2}}
    for path in paths:
        if path.is_file():
            with open(path, encoding="utf-8") as f:
                part = yaml.safe_load(f) or {}
            if isinstance(part, dict):
                data["domains"].update(part.get("domains") or {})
                if "weights" in part:
                    data["weights"].update(part["weights"])
                if "listicle_penalty" in part:
                    data["listicle_penalty"] = part["listicle_penalty"]
    _CACHE = data
    return data


def domain_of(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().removeprefix("www.")
    except Exception:
        return ""


def classify_source_type(title: str, url: str, source: str) -> str:
    low = (title + " " + url).lower()
    if source == "pubmed" or "pubmed" in url:
        if "guideline" in low or "leitlinie" in low or "practice guideline" in low:
            return "guideline"
        return "paper"
    if source in ("wikipedia", "wikidoc") or "wikipedia.org" in url:
        return "wiki"
    if any(w in low for w in ("news", "nachricht", "reuters", "tagesschau")):
        return "news"
    return "web"


def quality_for_domain(url: str) -> str:
    rules = _load_rules()
    dom = domain_of(url)
    if not dom:
        return "medium"
    domains = rules.get("domains") or {}
    if dom in domains:
        return str(domains[dom])
    for pattern, q in domains.items():
        if pattern.startswith("*."):
            suffix = pattern[1:]
            if dom.endswith(suffix) or ("." + dom).endswith(suffix):
                return str(q)
    return "medium"


def score_doc(title: str, url: str, source: str, engine_hits: int = 1, published: str = "") -> tuple[str, float]:
    rules = _load_rules()
    weights = rules.get("weights") or {}
    q = quality_for_domain(url)
    base = float(weights.get(q, weights.get("medium", 1)))
    if classify_source_type(title, url, source) == "guideline":
        base += 2.0
    if engine_hits > 1:
        base += min(engine_hits - 1, 2) * 0.5
    if _LISTICLE.search(title):
        base += float(rules.get("listicle_penalty", -1.5))
    if published and len(published) >= 4:
        try:
            year = int(published[:4])
            from datetime import date

            age = date.today().year - year
            if age <= 3:
                base += 0.5
            elif age >= 12:
                base -= 0.3
        except ValueError:
            pass
    stype = classify_source_type(title, url, source)
    if stype == "web" and "seo" in title.lower():
        base -= 0.5
    return q, round(base, 3)