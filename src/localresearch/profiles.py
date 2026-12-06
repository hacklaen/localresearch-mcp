"""Quellenprofile: YAML → konkrete Source-Objekte.

Warum keine MCP-Tools zum Schreiben von Config?
-----------------------------------------------
Schreib-Tools wären Prompt-Injection- und Fehlkonfigurationsrisiko. Nutzer editieren
``LR_HOME/profiles.yml`` lokal; ``load_profiles`` validiert beim **Lesen**.

``engines`` / ``categories`` in ``research()`` ersetzen nur die SearXNG-Einträge des
Profils; PubMed/Wikipedia bleiben unverändert (siehe ``build_sources``).
"""
import re
from pathlib import Path

import yaml

from . import config
from .sources.pubmed import PubMed
from .sources.searxng_adapter import SearXNG
from .sources.wikipedia import Wikipedia
from .sources.wikidoc import WikiDoc, AUDIENCES as WIKIDOC_AUDIENCES

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._+-]{0,59}$")
SOURCE_TYPES = {"searxng", "wikipedia", "pubmed", "wikidoc"}

class ProfileError(ValueError):
    pass

def profiles_path() -> Path:
    return config.PROFILES_USER if config.PROFILES_USER.exists() else config.PROFILES_DEFAULT

def load_profiles(path: Path | None = None) -> dict:
    p = path or profiles_path()
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ProfileError(f"profiles.yml ist kein gültiges YAML: {e}") from e
    profs = data.get("profiles")
    if not isinstance(profs, dict) or not profs:
        raise ProfileError("profiles.yml enthält keinen Abschnitt 'profiles'")
    for name, prof in profs.items():
        srcs = (prof or {}).get("sources")
        if not isinstance(srcs, list) or not srcs:
            raise ProfileError(f"Profil '{name}' hat keine 'sources'")
        for s in srcs:
            if not isinstance(s, dict) or s.get("type") not in SOURCE_TYPES:
                raise ProfileError(f"Profil '{name}': unbekannter Quellentyp in {s!r} (erlaubt: {sorted(SOURCE_TYPES)})")
            for key in ("engines", "categories"):
                if key in s:
                    check_names(s[key], key)
            if s.get("type") == "pubmed" and s.get("prefer"):
                check_names(s["prefer"], "prefer")
            if s.get("type") == "wikidoc" and s.get("audience") not in (None, *WIKIDOC_AUDIENCES):
                raise ProfileError(f"Profil '{name}': wikidoc audience muss einer von {sorted(WIKIDOC_AUDIENCES)} sein")
    return profs

def check_names(names, what: str) -> list[str]:
    if isinstance(names, str):
        names = [n for n in (x.strip() for x in names.split(",")) if n]
    if not isinstance(names, list) or not names or len(names) > config.MAX_OVERRIDE_NAMES:
        raise ProfileError(f"{what}: Liste mit 1–{config.MAX_OVERRIDE_NAMES} Namen erwartet")
    for n in names:
        if not isinstance(n, str) or not NAME_RE.match(n):
            raise ProfileError(f"{what}: ungültiger Name {n!r}")
    return names

def validate_against(names: list[str], known: set[str], what: str) -> None:
    unknown = [n for n in names if n not in known]
    if unknown:
        raise ProfileError(f"{what}: unbekannt oder nicht geladen: {unknown}. Verfügbare Namen mit list_sources abfragen.")

def _make(spec: dict):
    t = spec["type"]
    if t == "wikipedia":
        return Wikipedia(spec.get("lang", "de"))
    if t == "wikidoc":
        return WikiDoc(audience=spec.get("audience", "both"))
    if t == "pubmed":
        # prefer fehlt -> Standard (Leitlinien/Übersichten bevorzugt); prefer: [] schaltet es ab
        return PubMed(prefer=check_names(spec["prefer"], "prefer") if spec.get("prefer") else ([] if "prefer" in spec else None))
    return SearXNG(categories=spec.get("categories"), engines=spec.get("engines"), lang=spec.get("lang", "all"))

def build_sources(profile: str, profiles: dict, engines=None, categories=None, available: dict | None = None):
    """Baut die Quellenliste. engines/categories ersetzen alle SearXNG-Einträge des Profils."""
    if profile not in profiles:
        raise ProfileError(f"Unbekanntes Profil '{profile}'. Verfügbar: {sorted(profiles)}")
    specs = list(profiles[profile]["sources"])
    if engines or categories:
        eng = check_names(engines, "engines") if engines else []
        cat = check_names(categories, "categories") if categories else []
        if available:
            if eng:
                validate_against(eng, set(available["engines"]), "engines")
            if cat:
                validate_against(cat, set(available["categories"]), "categories")
        specs = [s for s in specs if s["type"] != "searxng"] + [
            {"type": "searxng", "engines": eng or None, "categories": cat or None}]
    return [_make(s) for s in specs]

def describe(profiles: dict) -> str:
    lines = []
    for name, prof in profiles.items():
        parts = []
        for s in prof["sources"]:
            if s["type"] == "searxng":
                what = ",".join(s.get("engines") or []) or ",".join(s.get("categories") or ["general"])
                parts.append(f"searxng[{what}]")
            elif s["type"] == "wikipedia":
                parts.append(f"wikipedia-{s.get('lang', 'de')}")
            elif s["type"] == "wikidoc":
                parts.append(f"wikidoc({s.get('audience', 'both')})")
            else:
                parts.append(s["type"])
        lines.append(f"- {name}: {prof.get('description', '')} (Quellen: {', '.join(parts)})")
    return "\n".join(lines)
