"""Embedding back-ends for the retrieval layer (Member 2).

Every embedder returns float32 vectors that are L2-normalised, so that the inner product
used by FAISS (IndexFlatIP) is exactly cosine similarity, in the range [-1, 1].

Two implementations:
  * SentenceTransformerEmbedder - the REAL semantic embedder (L6). Use this for all evidence.
  * HashingEmbedder            - a deterministic bag-of-words stand-in. It is lexical, NOT
                                 semantic. It exists only so unit tests and CI can run with no
                                 model download. Never use its numbers in the report.
"""
from __future__ import annotations

import re
import zlib
from typing import Protocol, Sequence

import numpy as np


class Embedder(Protocol):
    name: str
    dim: int

    def encode_documents(self, texts: Sequence[str]) -> np.ndarray: ...
    def encode_queries(self, texts: Sequence[str]) -> np.ndarray: ...


def _l2_normalise(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0  # avoid divide-by-zero for empty / all-unknown texts
    return (mat / norms).astype("float32")


class SentenceTransformerEmbedder:
    """Wraps a sentence-transformers model. The model is downloaded on first use (needs internet once)."""

    # Some retrieval models (e.g. BAAI/bge-*) expect an instruction prefix on QUERIES only.
    _QUERY_PREFIXES = {
        "BAAI/bge-small-en-v1.5": "Represent this sentence for searching relevant passages: ",
        "BAAI/bge-base-en-v1.5": "Represent this sentence for searching relevant passages: ",
    }

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", batch_size: int = 32):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover
            raise ImportError("Install sentence-transformers: pip install -r requirements.txt") from exc
        self.name = model_name
        self.batch_size = batch_size
        self._model = SentenceTransformer(model_name)
        # Newer sentence-transformers renamed this method; support both old and new versions.
        get_dim = getattr(self._model, "get_embedding_dimension", None) or self._model.get_sentence_embedding_dimension
        self.dim = int(get_dim())
        self._query_prefix = self._QUERY_PREFIXES.get(model_name, "")

    def _encode(self, texts: Sequence[str]) -> np.ndarray:
        vecs = self._model.encode(
            list(texts),
            batch_size=self.batch_size,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return _l2_normalise(np.asarray(vecs, dtype="float32"))

    def encode_documents(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts)

    def encode_queries(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode([self._query_prefix + t for t in texts])


class HashingEmbedder:
    """Deterministic hashed bag-of-words embedder (TESTING ONLY - not semantic)."""

    _TOKEN = re.compile(r"[a-z0-9_]+")

    def __init__(self, dim: int = 512):
        self.name = f"hashing-bow-{dim}"
        self.dim = dim

    def _encode(self, texts: Sequence[str]) -> np.ndarray:
        mat = np.zeros((len(texts), self.dim), dtype="float32")
        for i, text in enumerate(texts):
            for tok in self._TOKEN.findall(text.lower()):
                if len(tok) < 3:  # crude stop-word removal ("a", "to", "is" ...)
                    continue
                # crc32 is stable across runs; Python's built-in hash() is salted per process.
                mat[i, zlib.crc32(tok.encode()) % self.dim] += 1.0
        return _l2_normalise(np.log1p(mat))

    def encode_documents(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts)

    def encode_queries(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts)


def get_embedder(kind: str = "st", model_name: str | None = None) -> Embedder:
    """Factory used by scripts: kind='st' (real) or 'hash' (tests only)."""
    if kind == "hash":
        return HashingEmbedder()
    if kind == "st":
        return SentenceTransformerEmbedder(model_name or "sentence-transformers/all-MiniLM-L6-v2")
    raise ValueError(f"Unknown embedder kind '{kind}' (use 'st' or 'hash')")
