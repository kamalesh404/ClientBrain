"""Naive but honest retrieval: keyword overlap scoring with citations.
Phase 2 swaps this for vector search — API stays identical.
"""
import math
import re

_WORD = re.compile(r"[a-z0-9]+")


def _tokens(s: str) -> set[str]:
    return set(_WORD.findall(s.lower()))


def chunk_text(text: str, source: str, size: int = 800, overlap: int = 100) -> list[dict]:
    chunks = []
    i = 0
    while i < len(text):
        piece = text[i : i + size]
        if piece.strip():
            chunks.append({"text": piece.strip(), "source": source})
        i += size - overlap
    return chunks


def retrieve_with_scores(query: str, docs: list[dict], top_k: int = 4) -> list[tuple[float, dict]]:
    """Score and rank candidate chunks using length-normalized keyword overlap."""
    q = _tokens(query)
    if not q or not docs:
        return []
    scored = []
    for d in docs:
        doc_tokens = _tokens(d.get("text", ""))
        overlap = len(q & doc_tokens)
        if overlap:
            norm_score = overlap / math.sqrt(max(1, len(doc_tokens)))
            scored.append((round(norm_score, 4), d))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_k]


def retrieve(query: str, docs: list[dict], top_k: int = 4) -> list[dict]:
    return [d for _, d in retrieve_with_scores(query, docs, top_k=top_k)]


def chunk_by_sentences(text: str, source: str, max_chars: int = 800) -> list[dict]:
    """Split text on sentence boundaries without exceeding max_chars per chunk."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    if not sentences:
        return []
    chunks: list[dict] = []
    current = ""
    for sent in sentences:
        if len(sent) > max_chars:
            if current:
                chunks.append({"text": current, "source": source})
                current = ""
            chunks.extend(chunk_text(sent, source=source, size=max_chars, overlap=0))
            continue
        candidate = f"{current} {sent}".strip() if current else sent
        if len(candidate) <= max_chars:
            current = candidate
        else:
            chunks.append({"text": current, "source": source})
            current = sent
    if current:
        chunks.append({"text": current, "source": source})
    return chunks
