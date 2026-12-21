"""Hybrid retrieval: BM25 keyword scoring, cosine vector similarity, RRF, and relevance gate."""

import math
from collections import Counter

from app.domain import Chunk, Hit
from app.embeddings import cosine
from app.text import tokens

K1, B = (1.5, 0.75)
RRF_K = 60


def bm25_scores(query: list[str], documents: list[list[str]]) -> list[float]:
    """Score each tokenized document against query terms using Okapi BM25."""
    if not documents:
        return []
    if not query:
        return [0.0] * len(documents)
    total_len = sum(len(doc) for doc in documents)
    if total_len == 0:
        return [0.0] * len(documents)
    n_docs = len(documents)
    avgdl = total_len / n_docs
    term_counts = [Counter(doc) for doc in documents]
    df = Counter(term for counts in term_counts for term in counts)

    scores: list[float] = []
    for doc, counts in zip(documents, term_counts, strict=True):
        dl = len(doc)
        norm = 1.0 - B + B * (dl / avgdl)
        score = 0.0
        for term in query:
            tf = counts.get(term, 0)
            if tf == 0:
                continue
            idf = math.log((n_docs - df[term] + 0.5) / (df[term] + 0.5) + 1.0)
            score += idf * (tf * (K1 + 1.0)) / (tf + K1 * norm)
        scores.append(score)
    return scores


def reciprocal_rank_fusion(rankings: list[list[int]], k: int = RRF_K) -> dict[int, float]:
    """Join ranked lists using positions only, so score scales do not matter."""
    fused: dict[int, float] = {}
    for ranking in rankings:
        for position, item in enumerate(ranking, start=1):
            fused[item] = fused.get(item, 0.0) + 1 / (k + position)
    return fused


def search(
    question: str,
    query_vector: list[float],
    chunks: list[Chunk],
    min_similarity: float,
    limit: int = 3,
) -> list[Hit]:
    """Return the best relevant chunks, or an empty list ('we do not know')."""
    query = tokens(question)
    if not query or not chunks:
        return []
    documents = [tokens(f"{c.doc_title} {c.section} {c.text}") for c in chunks]
    keyword = bm25_scores(query, documents)
    similar = [cosine(query_vector, c.embedding) for c in chunks]
    order = range(len(chunks))
    fused = reciprocal_rank_fusion(
        [
            sorted((i for i in order if keyword[i] > 0), key=lambda i: -keyword[i]),
            sorted(order, key=lambda i: -similar[i])[:20],
        ]
    )
    # Relevance gate: require at least 2 distinct query words (or 1 for 1-word queries)
    # OR strong semantic similarity so unrelated questions return [] instead of guessing.
    needed = min(2, len(set(query)))
    hits: list[Hit] = []
    for index in sorted(fused, key=lambda i: (-fused[i], i)):
        overlap = len(set(query) & set(documents[index]))
        if overlap >= needed or similar[index] >= min_similarity:
            hits.append(Hit(chunks[index], fused[index], overlap, similar[index]))
            if len(hits) == limit:
                break
    return hits
