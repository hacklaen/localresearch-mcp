"""Zeigt eine Recherche im Terminal. Aufruf: launcher.py --show "Anfrage" [profil]
Tipp: Ausgabe in eine Datei umleiten:  launcher.py --show "Anfrage" dermatologie > ~/Desktop/ergebnis.txt"""
import asyncio, sys
from localresearch.research import run_research

q = sys.argv[1] if len(sys.argv) > 1 else "basal cell carcinoma treatment guideline"
profile = sys.argv[2] if len(sys.argv) > 2 else "dermatologie"
print(asyncio.run(run_research([q], [], profile)))
