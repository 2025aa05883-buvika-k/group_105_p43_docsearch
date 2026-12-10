"""Central configuration loaded from environment variables and optional .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHUNKS_PATH = Path(os.getenv("CHUNKS_PATH", PROJECT_ROOT / "data" / "processed" / "chunks.jsonl"))
INDEX_DIR = Path(os.getenv("INDEX_DIR", PROJECT_ROOT / "data" / "index"))

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
TOP_K = int(os.getenv("TOP_K", "4"))

# Cosine-similarity cut-off below which a query is treated as out of scope.
MIN_SCORE = float(os.getenv("MIN_SCORE", "0.40"))

# Lexical grounding guard: rejects queries whose content terms never appear in the corpus.
GROUNDING_GUARD = os.getenv("GROUNDING_GUARD", "1") not in {"0", "false", "False", ""}
MAX_UNKNOWN_RATIO = float(os.getenv("MAX_UNKNOWN_RATIO", "0.5"))

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
