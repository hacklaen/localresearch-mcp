"""Terminal-Ausgabe einer Recherche. launcher.py --show "Anfrage" [profil] [--json] [--session ID] [--new]"""
import argparse
import asyncio
import sys

from localresearch.research import run_deep_research, run_research


def main():
    p = argparse.ArgumentParser()
    p.add_argument("query", nargs="?", default="basal cell carcinoma treatment guideline")
    p.add_argument("profile", nargs="?", default="medizin")
    p.add_argument("--json", action="store_true", help="JSON-Ausgabe (output=json)")
    p.add_argument("--session", dest="session_id", default=None)
    p.add_argument("--new", action="store_true", dest="new_session")
    p.add_argument("--deep", action="store_true", help="deep_research statt research")
    args = p.parse_args(sys.argv[1:])
    out = "json" if args.json else "text"
    if args.deep:
        text = asyncio.run(
            run_deep_research(
                args.query,
                args.profile,
                session_id=args.session_id,
                new_session=args.new_session,
            )
        )
    else:
        text = asyncio.run(
            run_research(
                [args.query],
                [],
                args.profile,
                session_id=args.session_id,
                new_session=args.new_session,
                question=args.query,
                output=out,
            )
        )
    print(text)


if __name__ == "__main__":
    main()