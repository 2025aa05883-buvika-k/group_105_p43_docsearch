"""Ingestion and chunking package for the P43 Technical Documentation Search Assistant."""

from src.ingestion.chunker import Chunk, build_chunks, chunk_document, chunk_markdown
from src.ingestion.cleaner import clean_markdown
from src.ingestion.sources import APPROVED_SOURCES, DocSource

__all__ = [
    "APPROVED_SOURCES",
    "Chunk",
    "DocSource",
    "build_chunks",
    "chunk_document",
    "chunk_markdown",
    "clean_markdown",
]
