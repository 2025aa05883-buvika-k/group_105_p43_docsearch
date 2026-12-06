"""Offline check of the lexical grounding guard (Member 2). No embedding model needed.

Reports, for every question in the evaluation set, whether the guard lets it through, and the two
numbers that matter: in-scope questions wrongly blocked (false rejects) and out-of-scope questions caught.

    python -m scripts.eval_grounding
    python -m scripts.eval_grounding --max-unknown-ratio 0.4
The report is saved to evidence/retrieval/grounding_<timestamp>.md
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from src.common import config
from src.common.schema import load_chunks
from src.retrieval.grounding import build_vocabulary, check_query
from scripts.eval_retrieval import load_queries


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--chunks", default=str(config.CHUNKS_PATH))
    p.add_argument("--queries", default=str(config.PROJECT_ROOT / "eval" / "retrieval_queries.json"))
    p.add_argument("--max-unknown-ratio", type=float, default=config.MAX_UNKNOWN_RATIO)
    p.add_argument("--out-dir", default=str(config.PROJECT_ROOT / "evidence" / "retrieval"))
    args = p.parse_args(argv)

    vocab = build_vocabulary(load_chunks(args.chunks))
    queries = load_queries(Path(args.queries))
    rows = [(q, check_query(q["query"], vocab, args.max_unknown_ratio)) for q in queries]
    ins = [(q, r) for q, r in rows if q["in_scope"]]
    oos = [(q, r) for q, r in rows if not q["in_scope"]]
    false_rejects = [(q, r) for q, r in ins if not r.ok]
    caught = [(q, r) for q, r in oos if not r.ok]

    out = ["# Grounding guard evaluation", "",
           f"- Run at: {datetime.now().isoformat(timespec='seconds')}",
           f"- Vocabulary: {len(vocab)} stemmed terms from the corpus; max_unknown_ratio={args.max_unknown_ratio}", "",
           f"- In-scope questions wrongly blocked (false rejects): **{len(false_rejects)} / {len(ins)}**",
           f"- Out-of-scope questions caught by the guard alone: **{len(caught)} / {len(oos)}**",
           "  (the rest must be caught by the score threshold)", "",
           "| id | in scope | guard verdict | reason | terms not in docs | query |", "|---|---|---|---|---|---|"]
    for q, r in rows:
        out.append(f"| {q['id']} | {q['in_scope']} | {'pass' if r.ok else 'BLOCK'} | {r.reason} | "
                   f"{', '.join(r.unknown_terms) or '-'} | {q['query']} |")
    text = "\n".join(out) + "\n"
    print(text)
    d = Path(args.out_dir)
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"grounding_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    f.write_text(text, encoding="utf-8")
    print(f"Saved {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
