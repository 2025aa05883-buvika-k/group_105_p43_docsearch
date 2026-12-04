"""FAISS vector index over documentation chunks (Member 2).

Design choices (justify these in the report, D2):
  * IndexFlatIP on L2-normalised vectors  ->  exact cosine-similarity search.
    A documentation set of a few hundred to a few thousand chunks is tiny, so exact search
    takes milliseconds; approximate indexes (IVF / HNSW) would add tuning and recall loss for no gain.
  * The chunk metadata is saved NEXT TO the FAISS file, so an index directory is self-contained
    and row i of the FAISS index always maps to chunks[i].
  * A fingerprint of the chunk texts + the embedding model name is stored, so a stale index
    (docs changed, or a different model) is detected at load time instead of silently giving wrong answers.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import faiss
import numpy as np

from src.common.schema import Chunk, chunk_from_dict
from src.retrieval.embedder import Embedder

INDEX_FILE = "index.faiss"
META_FILE = "meta.json"
CHUNKS_FILE = "chunks.jsonl"


class IndexNotFoundError(FileNotFoundError):
    """Raised when the index directory has not been built yet."""


class IndexMismatchError(RuntimeError):
    """Raised when a saved index was built with a different model / settings than the one supplied."""


def embedding_text(chunk: Chunk, include_section: bool = True) -> str:
    """Text that gets embedded. Prefixing the heading path gives the model useful topical context."""
    if include_section and chunk.section:
        return f"{chunk.section}\n{chunk.text}"
    return chunk.text


def fingerprint(chunks: list[Chunk]) -> str:
    h = hashlib.sha256()
    for c in chunks:
        h.update(c.chunk_id.encode())
        h.update(b"\x00")
        h.update(c.text.encode())
        h.update(b"\x01")
    return h.hexdigest()[:16]


@dataclass
class VectorIndex:
    embedder: Embedder
    chunks: list[Chunk]
    faiss_index: faiss.Index
    include_section: bool = True

    # ---------- build ----------
    @classmethod
    def build(cls, chunks: list[Chunk], embedder: Embedder, include_section: bool = True) -> "VectorIndex":
        if not chunks:
            raise ValueError("Cannot build an index from zero chunks")
        vecs = embedder.encode_documents([embedding_text(c, include_section) for c in chunks])
        if vecs.shape != (len(chunks), embedder.dim):
            raise RuntimeError(f"Unexpected embedding shape {vecs.shape}, expected {(len(chunks), embedder.dim)}")
        index = faiss.IndexFlatIP(embedder.dim)
        index.add(vecs)
        return cls(embedder=embedder, chunks=list(chunks), faiss_index=index, include_section=include_section)

    # ---------- query ----------
    def search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        """Return up to k (chunk, cosine_score) pairs, best first."""
        k = min(k, len(self.chunks))
        qvec = self.embedder.encode_queries([query])
        scores, rows = self.faiss_index.search(qvec, k)
        # FAISS pads with -1 when fewer than k results exist.
        return [(self.chunks[r], float(s)) for s, r in zip(scores[0], rows[0]) if r != -1]

    # ---------- persistence ----------
    def save(self, directory: str | Path) -> Path:
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.faiss_index, str(d / INDEX_FILE))
        with (d / CHUNKS_FILE).open("w", encoding="utf-8") as fh:
            for c in self.chunks:
                fh.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
        meta = {
            "embedding_model": self.embedder.name,
            "dim": self.embedder.dim,
            "num_chunks": len(self.chunks),
            "include_section": self.include_section,
            "fingerprint": fingerprint(self.chunks),
            "metric": "cosine (inner product on L2-normalised vectors)",
        }
        (d / META_FILE).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return d

    @classmethod
    def load(cls, directory: str | Path, embedder: Embedder) -> "VectorIndex":
        d = Path(directory)
        if not (d / INDEX_FILE).exists() or not (d / META_FILE).exists():
            raise IndexNotFoundError(
                f"No index found in '{d}'. Build it first:  python -m scripts.build_index"
            )
        meta = json.loads((d / META_FILE).read_text(encoding="utf-8"))
        if meta["embedding_model"] != embedder.name or meta["dim"] != embedder.dim:
            raise IndexMismatchError(
                f"Index was built with '{meta['embedding_model']}' (dim {meta['dim']}) but the current "
                f"embedder is '{embedder.name}' (dim {embedder.dim}). Rebuild the index."
            )
        chunks = []
        with (d / CHUNKS_FILE).open(encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, start=1):
                if line.strip():
                    chunks.append(chunk_from_dict(json.loads(line), line_no))
        if len(chunks) != meta["num_chunks"] or fingerprint(chunks) != meta["fingerprint"]:
            raise IndexMismatchError("Index metadata is corrupted or out of sync. Rebuild the index.")
        faiss_index = faiss.read_index(str(d / INDEX_FILE))
        if faiss_index.ntotal != len(chunks):
            raise IndexMismatchError("FAISS vector count does not match chunk count. Rebuild the index.")
        return cls(embedder, chunks, faiss_index, include_section=meta.get("include_section", True))
