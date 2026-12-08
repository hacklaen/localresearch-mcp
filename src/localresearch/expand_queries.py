"""Regelbasierte Query-Expansion (Synonyme/Glossar aus profiles.yml)."""
from __future__ import annotations

from . import config
from .profiles import load_profiles


def expand_queries(queries: list[str], profile: str) -> list[str]:
    if not queries:
        return []
    try:
        profiles = load_profiles()
        pdata = profiles.get(profile) or {}
    except Exception:
        pdata = {}
    glossary = pdata.get("glossary") or {}
    synonyms = pdata.get("synonyms") or {}
    out = list(queries)
    seen = {q.lower().strip() for q in queries}
    limit = config.MAX_EXPANDED_QUERIES
    for q in queries:
        low = q.lower()
        for key, val in glossary.items():
            if key.lower() in low and val and val.lower() not in seen:
                out.append(val)
                seen.add(val.lower())
        for key, alts in synonyms.items():
            if key.lower() in low:
                for alt in alts if isinstance(alts, list) else [alts]:
                    if alt and str(alt).lower() not in seen:
                        out.append(str(alt))
                        seen.add(str(alt).lower())
        if len(out) >= limit:
            break
    return out[:limit]