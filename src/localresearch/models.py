"""Gemeinsames Datenmodell für alle Quellen.

Ein ``Doc`` durchläuft die Pipeline: Suche → optional Fetch → excerpt → format_results.
``meta`` trägt Fehler vom Fetch, PMID, oder Flags wie ``excerpted`` ohne das Schema
für jede Quelle zu verändern.
"""
from dataclasses import dataclass, field

@dataclass
class Doc:
    title: str
    url: str
    text: str = ""
    snippet: str = ""
    source: str = ""
    score: float = 0.0
    meta: dict = field(default_factory=dict)