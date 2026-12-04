"""PLACEHOLDER - Member 1 (Danish) owns this module. Replace with the real implementation."""
from pathlib import Path

from src.common.schema import Chunk


def build_chunks(raw_dir: Path) -> list[Chunk]:
    """Read approved docs from raw_dir, clean them, and return heading-aware chunks."""
    raise NotImplementedError("Member 1: implement document cleaning + chunking")
