"""Query the index from the terminal (Member 2) - good for demos and for capturing evidence.

    python -m scripts.search_cli "Why do I get a 401 error?"
    python -m scripts.search_cli                      # interactive mode, empty line or 'quit' to exit
    python -m scripts.search_cli "..." --log evidence/retrieval/search_log.txt
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime

from src.common import config
from src.retrieval.embedder import get_embedder
from src.retrieval.index import IndexMismatchError, IndexNotFoundError
from src.retrieval.retriever import InvalidQueryError, Retriever


def format_result(result) -> str:
    lines = [f"Query: {result.query}"]
    lines.append(
        f"Top score: {result.top_score:.3f} | threshold: {result.threshold:.2f} | "
        f"latency: {result.latency_ms:.1f} ms | confident: {result.confident} | reason: {result.reason}"
    )
    if result.unknown_terms:
        lines.append(f"Terms not found anywhere in the approved docs: {', '.join(result.unknown_terms)}")
    for h in result.hits:
        mark = "*" if h.score >= result.threshold and result.confident else " "
        lines.append(f" {mark} #{h.rank} score={h.score:.3f}  {h.chunk.chunk_id}  {h.chunk.citation()}")
        lines.append(f"      {h.chunk.text[:140]}{'...' if len(h.chunk.text) > 140 else ''}")
    if not result.confident:
        why = {"below_threshold": "all scores below threshold",
               "unsupported_identifier": "the question names a term the docs never mention",
               "mostly_unknown_terms": "most of the question's terms never appear in the docs"}.get(result.reason, result.reason)
        lines.append(f"  -> NOT FOUND in the approved documentation ({why})")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query", nargs="?", help="question to search for (omit for interactive mode)")
    p.add_argument("--index", default=str(config.INDEX_DIR))
    p.add_argument("--embedder", choices=["st", "hash"], default="st")
    p.add_argument("--model", default=config.EMBEDDING_MODEL)
    p.add_argument("-k", type=int, default=config.TOP_K)
    p.add_argument("--min-score", type=float, default=config.MIN_SCORE)
    p.add_argument("--log", help="append the output to this file (with timestamp) as evidence")
    args = p.parse_args(argv)

    try:
        retriever = Retriever.from_dir(args.index, get_embedder(args.embedder, args.model), min_score=args.min_score)
    except (IndexNotFoundError, IndexMismatchError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    def run(q: str) -> None:
        try:
            out = format_result(retriever.search(q, k=args.k))
        except InvalidQueryError as exc:
            out = f"Query: {q!r}\n  -> INVALID INPUT: {exc}"
        print(out + "\n")
        if args.log:
            with open(args.log, "a", encoding="utf-8") as fh:
                fh.write(f"=== {datetime.now().isoformat(timespec='seconds')} | model={retriever.index.embedder.name} ===\n{out}\n\n")

    if args.query is not None:
        run(args.query)
        return 0
    print("Interactive retrieval. Empty line or 'quit' to exit.")
    while True:
        try:
            q = input("query> ")
        except (EOFError, KeyboardInterrupt):
            break
        if q.strip().lower() in {"", "quit", "exit"}:
            break
        run(q)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
