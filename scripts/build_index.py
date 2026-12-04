"""Build the FAISS index from a chunks.jsonl file (Member 2).

Examples (run from the repository root):
    python -m scripts.build_index                              # real corpus, real model
    python -m scripts.build_index --sample                     # synthetic dev corpus
    python -m scripts.build_index --embedder hash --sample     # offline smoke test (NOT semantic)
"""
from __future__ import annotations

import argparse
import sys
import time

from src.common import config
from src.common.schema import load_chunks
from src.retrieval.embedder import get_embedder
from src.retrieval.index import VectorIndex


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--chunks", default=str(config.CHUNKS_PATH), help="path to chunks.jsonl")
    p.add_argument("--sample", action="store_true", help="use data/processed/sample_chunks.jsonl")
    p.add_argument("--out", default=str(config.INDEX_DIR), help="directory to write the index to")
    p.add_argument("--embedder", choices=["st", "hash"], default="st")
    p.add_argument("--model", default=config.EMBEDDING_MODEL, help="sentence-transformers model name")
    p.add_argument("--no-section", action="store_true", help="embed chunk text only (no heading prefix)")
    args = p.parse_args(argv)

    chunks_path = config.PROJECT_ROOT / "data" / "processed" / "sample_chunks.jsonl" if args.sample else args.chunks
    try:
        chunks = load_chunks(chunks_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR loading chunks: {exc}", file=sys.stderr)
        print("Hint: Member 1 produces data/processed/chunks.jsonl. Until then use --sample.", file=sys.stderr)
        return 1

    print(f"Loaded {len(chunks)} chunks from {chunks_path}")
    embedder = get_embedder(args.embedder, args.model)
    print(f"Embedding with: {embedder.name} (dim={embedder.dim})")

    t0 = time.perf_counter()
    index = VectorIndex.build(chunks, embedder, include_section=not args.no_section)
    build_s = time.perf_counter() - t0
    out = index.save(args.out)
    print(f"Built index in {build_s:.2f}s -> saved to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
