"""Aufruf (Terminal): python3 launcher.py --selftest [searxng|wiki|pubmed|url|derm|sources|all]"""
import asyncio, sys
from localresearch.research import run_research, list_sources_text

CASES = {
    "searxng": (["Hautkrebs Früherkennung Leitlinie"], [], "general"),
    "wiki": (["Basalzellkarzinom"], [], "wiki"),
    "pubmed": (["basal cell carcinoma treatment guideline"], [], "science"),
    "url": ([], ["https://de.wikipedia.org/wiki/Melanom"], "general"),
    "med": (["basal cell carcinoma treatment"], [], "medizin"),
}

async def main(which):
    bad = 0
    if which in ("sources", "all"):
        t = await list_sources_text()
        print("sources: OK" if "Profile" in t else "sources: FEHLER"); print(t[:800])
    names = [n for n in CASES if which in ("all", n)]
    for n in names:
        q, u, p = CASES[n]
        out = await run_research(q, u, p)
        ok = "[1]" in out and "SESSION:" in out
        print(f"{n}: {'OK' if ok else 'FEHLER'} ({len(out)} Zeichen)")
        if not ok:
            print(out[-600:]); bad += 1
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "all"))
