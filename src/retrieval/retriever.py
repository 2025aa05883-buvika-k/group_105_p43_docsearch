"""Retriever: the single entry point other members call (Member 2).

    retriever = Retriever.from_dir(INDEX_DIR, embedder)
    result = retriever.search("Why do I get a 401 error?")
    if not result.confident:
        ...  # Member 3: answer "not found in the approved documentation"
    else:
        ...  # Member 3: build the prompt from result.relevant_hits and cite each chunk

IMPORTANT for Member 4 (chat loop): `search()` expects a STANDALONE question. For a follow-up such as
"and on Windows?" the chat layer must rewrite it using conversation history *before* calling search().
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from src.common import config
from src.common.schema import Chunk
from src.retrieval.embedder import Embedder
from src.retrieval.index import VectorIndex

MAX_QUERY_CHARS = 1000
MAX_K = 20


class InvalidQueryError(ValueError):
    """Raised for empty, non-text or oversized queries / bad parameters."""


@dataclass(frozen=True)
class RetrievedChunk:
    rank: int            # 1 = best
    score: float         # cosine similarity
    chunk: Chunk


@dataclass(frozen=True)
class RetrievalResult:
    query: str
    hits: list[RetrievedChunk]       # top-k, raw (useful for debugging / evaluation)
    threshold: float
    latency_ms: float

    @property
    def top_score(self) -> float:
        return self.hits[0].score if self.hits else 0.0

    @property
    def relevant_hits(self) -> list[RetrievedChunk]:
        """Hits at or above the threshold. Empty list => the docs do not cover this question."""
        return [h for h in self.hits if h.score >= self.threshold]

    @property
    def confident(self) -> bool:
        return bool(self.relevant_hits)


class Retriever:
    def __init__(self, index: VectorIndex, min_score: float = config.MIN_SCORE, default_k: int = config.TOP_K):
        self.index = index
        self.min_score = min_score
        self.default_k = default_k

    @classmethod
    def from_dir(cls, index_dir: str | Path, embedder: Embedder, **kwargs) -> "Retriever":
        return cls(VectorIndex.load(index_dir, embedder), **kwargs)

    @staticmethod
    def validate_query(query: object) -> str:
        if not isinstance(query, str):
            raise InvalidQueryError("Query must be text.")
        query = " ".join(query.split())  # collapse whitespace / newlines
        if not query:
            raise InvalidQueryError("Query is empty. Please type a question.")
        if len(query) > MAX_QUERY_CHARS:
            raise InvalidQueryError(f"Query is too long ({len(query)} chars; max {MAX_QUERY_CHARS}).")
        return query

    def search(self, query: str, k: int | None = None, min_score: float | None = None) -> RetrievalResult:
        query = self.validate_query(query)
        k = self.default_k if k is None else k
        if not isinstance(k, int) or isinstance(k, bool) or not 1 <= k <= MAX_K:
            raise InvalidQueryError(f"k must be an integer between 1 and {MAX_K}.")
        threshold = self.min_score if min_score is None else min_score

        start = time.perf_counter()
        pairs = self.index.search(query, k)
        latency_ms = (time.perf_counter() - start) * 1000
        hits = [RetrievedChunk(rank=i, score=s, chunk=c) for i, (c, s) in enumerate(pairs, start=1)]
        return RetrievalResult(query=query, hits=hits, threshold=threshold, latency_ms=latency_ms)
