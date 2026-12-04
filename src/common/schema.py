"""Shared data contract for the P43 Technical Documentation Search Assistant.

Member 1 (ingestion) WRITES chunks in this format -> data/processed/chunks.jsonl
Member 2 (retrieval) READS them, embeds them, and indexes them.
Member 3 (RAG) receives them back as retrieval hits and cites them.

One JSON object per line (JSONL). Required fields: chunk_id, text, source.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

REQUIRED_FIELDS = ("chunk_id", "text", "source")


@dataclass(frozen=True)
class Chunk:
    chunk_id: str        # unique and stable, e.g. "auth.md#003"
    text: str            # cleaned passage text (what the LLM will read)
    source: str          # document name used in citations, e.g. "authentication.md"
    section: str = ""    # heading path, e.g. "Authentication > API keys"
    url: str = ""        # link or file path to the original page (for citations)

    def citation(self) -> str:
        """Short human-readable citation string used in answers."""
        return f"[{self.source} — {self.section}]" if self.section else f"[{self.source}]"

    def to_dict(self) -> dict:
        return asdict(self)


def chunk_from_dict(d: dict, line_no: int | None = None) -> Chunk:
    where = f" (line {line_no})" if line_no is not None else ""
    missing = [f for f in REQUIRED_FIELDS if f not in d]
    if missing:
        raise ValueError(f"Chunk is missing required field(s) {missing}{where}")
    for f in REQUIRED_FIELDS:
        if not isinstance(d[f], str) or not d[f].strip():
            raise ValueError(f"Field '{f}' must be a non-empty string{where}")
    return Chunk(
        chunk_id=d["chunk_id"].strip(),
        text=d["text"].strip(),
        source=d["source"].strip(),
        section=str(d.get("section", "")).strip(),
        url=str(d.get("url", "")).strip(),
    )


def load_chunks(path: str | Path) -> list[Chunk]:
    """Load and validate a chunks.jsonl file. Raises ValueError with a line number on bad data."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Chunks file not found: {path}")
    chunks: list[Chunk] = []
    seen: set[str] = set()
    with path.open(encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_no} of {path}: {exc}") from exc
            chunk = chunk_from_dict(d, line_no)
            if chunk.chunk_id in seen:
                raise ValueError(f"Duplicate chunk_id '{chunk.chunk_id}' (line {line_no})")
            seen.add(chunk.chunk_id)
            chunks.append(chunk)
    if not chunks:
        raise ValueError(f"No chunks found in {path}")
    return chunks


def save_chunks(chunks: Iterable[Chunk], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
