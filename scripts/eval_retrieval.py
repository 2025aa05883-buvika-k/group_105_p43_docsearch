"""Evaluate retrieval quality and calibrate the "not found" threshold (Member 2).

This produces the experimental artifact required for each member in the assignment:
  1. Retrieval quality  - hit@1 / hit@3 / hit@k and MRR on in-scope questions.
  2. Model / setting comparison - e.g. MiniLM vs bge-small, with/without the heading prefix.
  3. Threshold calibration - how well a score cut-off separates answerable from out-of-scope questions.

Examples (repository root):
    python -m scripts.eval_retrieval --sample --embedder hash                 # offline smoke test only
    python -m scripts.eval_retrieval --queries eval/retrieval_queries.json \\
        --models sentence-transformers/all-MiniLM-L6-v2 BAAI/bge-small-en-v1.5 --compare-section

The report is written to evidence/retrieval/ . Commit it - it is real execution evidence.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from src.common import config
from src.common.schema import load_chunks
from src.retrieval.embedder import get_embedder
from src.retrieval.index import VectorIndex

EVAL_DEPTH = 10  # retrieve this many hits per query for MRR / hit@k


def load_queries(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    queries = data["queries"] if isinstance(data, dict) else data
    ids = set()
    for q in queries:
        for field in ("id", "query", "in_scope"):
            if field not in q:
                raise ValueError(f"Query entry missing '{field}': {q}")
        if q["id"] in ids:
            raise ValueError(f"Duplicate query id {q['id']}")
        ids.add(q["id"])
        if q["in_scope"] and not q.get("relevant_chunk_ids"):
            raise ValueError(f"In-scope query {q['id']} needs relevant_chunk_ids")
    return queries


def evaluate(index: VectorIndex, queries: list[dict], k: int) -> dict:
    rows = []
    for q in queries:
        pairs = index.search(q["query"], EVAL_DEPTH)
        ranked_ids = [c.chunk_id for c, _ in pairs]
        gold = set(q.get("relevant_chunk_ids", []))
        first_rank = next((i for i, cid in enumerate(ranked_ids, 1) if cid in gold), None)
        rows.append(
            {
                "id": q["id"],
                "query": q["query"],
                "in_scope": q["in_scope"],
                "gold": sorted(gold),
                "first_gold_rank": first_rank,
                "top_chunk": ranked_ids[0] if ranked_ids else None,
                "top_score": pairs[0][1] if pairs else 0.0,
            }
        )
    ins = [r for r in rows if r["in_scope"]]
    oos = [r for r in rows if not r["in_scope"]]

    def hit_at(n: int) -> float:
        return sum(1 for r in ins if r["first_gold_rank"] and r["first_gold_rank"] <= n) / len(ins) if ins else float("nan")

    mrr = sum(1 / r["first_gold_rank"] for r in ins if r["first_gold_rank"]) / len(ins) if ins else float("nan")

    sweep = []
    for step in range(0, 91, 2):
        t = step / 100
        answered = sum(1 for r in ins if r["top_score"] >= t)
        rejected = sum(1 for r in oos if r["top_score"] < t)
        in_rate = answered / len(ins) if ins else float("nan")
        oos_rate = rejected / len(oos) if oos else float("nan")
        sweep.append({"threshold": t, "in_scope_answered": in_rate, "out_of_scope_rejected": oos_rate,
                      "balanced_acc": (in_rate + oos_rate) / 2 if ins and oos else float("nan")})
    best = max((s for s in sweep if s["balanced_acc"] == s["balanced_acc"]), key=lambda s: s["balanced_acc"], default=None)

    return {
        "n_in_scope": len(ins), "n_out_of_scope": len(oos),
        "hit@1": hit_at(1), "hit@3": hit_at(3), f"hit@{k}": hit_at(k), "mrr": mrr,
        "in_scope_score_min": min((r["top_score"] for r in ins), default=None),
        "out_of_scope_score_max": max((r["top_score"] for r in oos), default=None),
        "sweep": sweep, "best_threshold": best, "rows": rows,
    }


def render_markdown(results: dict[str, dict], k: int, meta: dict) -> str:
    out = [f"# Retrieval evaluation", "",
           f"- Run at: {meta['when']}", f"- Chunks: {meta['n_chunks']} ({meta['chunks_path']})",
           f"- Queries: {meta['queries_path']}", ""]
    out += ["## Summary", "", f"| Variant | hit@1 | hit@3 | hit@{k} | MRR | best threshold | balanced acc |", "|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        b = r["best_threshold"]
        out.append(f"| {name} | {r['hit@1']:.2f} | {r['hit@3']:.2f} | {r[f'hit@{k}']:.2f} | {r['mrr']:.2f} | "
                   f"{b['threshold']:.2f} | {b['balanced_acc']:.2f} |" if b else f"| {name} | n/a |")
    for name, r in results.items():
        out += ["", f"## {name}", "",
                f"In-scope: {r['n_in_scope']} queries, lowest top score {r['in_scope_score_min']}; "
                f"out-of-scope: {r['n_out_of_scope']} queries, highest top score {r['out_of_scope_score_max']}.", "",
                "| id | in scope | first gold rank | top chunk | top score | query |", "|---|---|---|---|---|---|"]
        for row in r["rows"]:
            out.append(f"| {row['id']} | {row['in_scope']} | {row['first_gold_rank'] or 'MISS'} | {row['top_chunk']} | "
                       f"{row['top_score']:.3f} | {row['query']} |")
        out += ["", "Threshold sweep (every 0.04):", "", "| threshold | in-scope answered | out-of-scope rejected | balanced acc |", "|---|---|---|---|"]
        for s in r["sweep"][::2]:
            out.append(f"| {s['threshold']:.2f} | {s['in_scope_answered']:.2f} | {s['out_of_scope_rejected']:.2f} | {s['balanced_acc']:.2f} |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--chunks", default=str(config.CHUNKS_PATH))
    p.add_argument("--sample", action="store_true", help="use the synthetic sample corpus + sample queries")
    p.add_argument("--queries", default=str(config.PROJECT_ROOT / "eval" / "retrieval_queries.json"))
    p.add_argument("--embedder", choices=["st", "hash"], default="st")
    p.add_argument("--models", nargs="+", default=[config.EMBEDDING_MODEL], help="one or more sentence-transformers models")
    p.add_argument("--compare-section", action="store_true", help="also evaluate WITHOUT the heading prefix")
    p.add_argument("-k", type=int, default=config.TOP_K, help="the k used for hit@k (default: TOP_K)")
    p.add_argument("--out-dir", default=str(config.PROJECT_ROOT / "evidence" / "retrieval"))
    args = p.parse_args(argv)

    chunks_path = config.PROJECT_ROOT / "data" / "processed" / "sample_chunks.jsonl" if args.sample else Path(args.chunks)
    queries_path = config.PROJECT_ROOT / "eval" / "retrieval_queries.sample.json" if args.sample else Path(args.queries)
    try:
        chunks = load_chunks(chunks_path)
        queries = load_queries(queries_path)
    except (FileNotFoundError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    known = {c.chunk_id for c in chunks}
    bad = [(q["id"], cid) for q in queries for cid in q.get("relevant_chunk_ids", []) if cid not in known]
    if bad:
        print(f"ERROR: gold chunk ids not present in the corpus: {bad}", file=sys.stderr)
        return 1

    models = ["hash"] if args.embedder == "hash" else args.models
    results: dict[str, dict] = {}
    for model in models:
        embedder = get_embedder(args.embedder, None if args.embedder == "hash" else model)
        for include_section in ([True, False] if args.compare_section else [True]):
            label = f"{embedder.name} (heading-prefix={'on' if include_section else 'off'})"
            print(f"Evaluating {label} ...")
            index = VectorIndex.build(chunks, embedder, include_section=include_section)
            results[label] = evaluate(index, queries, args.k)

    meta = {"when": datetime.now().isoformat(timespec="seconds"), "n_chunks": len(chunks),
            "chunks_path": str(chunks_path), "queries_path": str(queries_path)}
    md = render_markdown(results, args.k, meta)
    print("\n" + md)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    (out_dir / f"eval_{stamp}.md").write_text(md, encoding="utf-8")
    (out_dir / f"eval_{stamp}.json").write_text(json.dumps({"meta": meta, "results": results}, indent=2), encoding="utf-8")
    print(f"Saved report to {out_dir}/eval_{stamp}.md (+ .json)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
