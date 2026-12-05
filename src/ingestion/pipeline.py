"""End-to-end ingestion pipeline: reads data/raw/, chunks docs, writes data/processed/chunks.jsonl."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.ingestion.chunker import Chunk, build_chunks

try:
    from src.common.config import CHUNKS_PATH, PROJECT_ROOT
    from src.common.schema import load_chunks, save_chunks
except ImportError:  # Standalone fallback when src/common/ is absent
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    CHUNKS_PATH = PROJECT_ROOT / "data" / "processed" / "chunks.jsonl"

    def save_chunks(chunks: list[Chunk], path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8", newline="\n") as fh:
            for c in chunks:
                fh.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")

    def load_chunks(path: str | Path) -> list[Chunk]:
        p = Path(path)
        return [
            Chunk(**json.loads(line))
            for line in p.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]


DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_OUTPUT_PATH = Path(CHUNKS_PATH)


def run_pipeline(
    raw_dir: Path = DEFAULT_RAW_DIR,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    max_chars: int = 1400,
    overlap_chars: int = 180,
    min_chars: int = 150,
) -> list[Chunk]:
    """Build chunks from ``raw_dir``, save to ``output_path``, and validate via ``load_chunks``."""
    chunks = build_chunks(
        raw_dir=raw_dir,
        max_chars=max_chars,
        overlap_chars=overlap_chars,
        min_chars=min_chars,
    )
    save_chunks(chunks, output_path)
    validated = load_chunks(output_path)

    sources_count = len({c.source for c in validated})
    print(f"Wrote and validated {len(validated)} chunks across {sources_count} documents -> {output_path}")
    return validated


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Chunk approved raw documentation into data/processed/chunks.jsonl."
    )
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--max-chars", type=int, default=1400)
    parser.add_argument("--overlap-chars", type=int, default=180)
    parser.add_argument("--min-chars", type=int, default=150)
    args = parser.parse_args()

    run_pipeline(
        raw_dir=args.raw_dir,
        output_path=args.output,
        max_chars=args.max_chars,
        overlap_chars=args.overlap_chars,
        min_chars=args.min_chars,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
