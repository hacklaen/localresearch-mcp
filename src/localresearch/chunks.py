"""Abschnitts-Chunking und BM25-Ranking (stdlib, keine Extra-Abhängigkeit)."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from . import config

_WORD = re.compile(r"\w+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return [w.lower() for w in _WORD.findall(text) if len(w) >= 2]


@dataclass
class TextChunk:
    n: int
    text: str
    relevance: float = 0.0


def split_into_chunks(text: str, size: int | None = None, overlap: int | None = None) -> list[TextChunk]:
    size = size or config.CHUNK_CHARS
    overlap = overlap or config.CHUNK_OVERLAP
    if not text.strip():
        return []
    paragraphs = [p.strip() for p in re.split(r"\n+", text) if p.strip()]
    raw: list[str] = []
    for para in paragraphs:
        if len(para) <= size:
            raw.append(para)
            continue
        start = 0
        while start < len(para):
            end = min(start + size, len(para))
            if end < len(para):
                cut = para.rfind(" ", start, end)
                if cut > start + size // 2:
                    end = cut
            raw.append(para[start:end].strip())
            if end >= len(para):
                break
            start = max(end - overlap, start + 1)
    merged: list[str] = []
    buf = ""
    for part in raw:
        if buf and len(buf) + 2 + len(part) <= size:
            buf = buf + "\n\n" + part
        else:
            if buf:
                merged.append(buf)
            buf = part
    if buf:
        merged.append(buf)
    return [TextChunk(n=i + 1, text=t) for i, t in enumerate(merged)]


class _BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.docs = docs
        self.n = len(docs)
        self.avgdl = sum(len(d) for d in docs) / self.n if self.n else 0.0
        self.df: dict[str, int] = {}
        for doc in docs:
            for term in set(doc):
                self.df[term] = self.df.get(term, 0) + 1

    def score(self, doc_idx: int, query_terms: list[str]) -> float:
        doc = self.docs[doc_idx]
        dl = len(doc)
        if not query_terms or not doc:
            return 0.0
        tf: dict[str, int] = {}
        for t in doc:
            tf[t] = tf.get(t, 0) + 1
        s = 0.0
        for term in query_terms:
            if term not in self.df:
                continue
            idf = math.log(1 + (self.n - self.df[term] + 0.5) / (self.df[term] + 0.5))
            freq = tf.get(term, 0)
            denom = freq + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1))
            s += idf * freq * (self.k1 + 1) / (denom or 1)
        return s


def rank_chunks(chunks: list[TextChunk], *query_strings: str) -> list[TextChunk]:
    if not chunks:
        return []
    terms: list[str] = []
    for q in query_strings:
        terms.extend(tokenize(q))
    if not terms:
        for c in chunks:
            c.relevance = 0.0
        return chunks
    tokenized = [tokenize(c.text) for c in chunks]
    bm25 = _BM25(tokenized)
    for i, c in enumerate(chunks):
        c.relevance = round(bm25.score(i, terms), 4)
    return sorted(chunks, key=lambda c: (-c.relevance, c.n))


def select_chunks_for_budget(
    chunks: list[TextChunk], *query_strings: str, budget: int | None = None, always_first: bool = True
) -> tuple[list[TextChunk], bool]:
    """Liefert die relevantesten Chunks bis budget Zeichen; truncated=True wenn mehr existieren."""
    budget = budget or config.MAX_CHARS_PER_PAGE
    ranked = rank_chunks(list(chunks), *query_strings)
    if not ranked:
        return [], False
    chosen: list[TextChunk] = []
    used = 0
    if always_first and ranked:
        first = min(ranked, key=lambda c: c.n)
        chosen.append(first)
        used = len(first.text)
    for c in ranked:
        if c in chosen:
            continue
        if c.relevance <= 0 and len(chosen) >= 1:
            continue
        add = len(c.text) + (8 if chosen else 0)
        if used + add > budget:
            continue
        chosen.append(c)
        used += add
    chosen.sort(key=lambda c: c.n)
    truncated = len(chosen) < len(chunks)
    return chosen, truncated


def search_chunks(chunks: list[TextChunk], query: str, top_k: int = 3) -> list[TextChunk]:
    ranked = rank_chunks(list(chunks), query)
    return [c for c in ranked if c.relevance > 0][:top_k] or ranked[:top_k]