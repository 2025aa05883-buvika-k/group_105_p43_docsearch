"""Unit and contract tests for src/ingestion/ and data/processed/chunks.jsonl."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from src.ingestion.chunker import build_chunks, chunk_document, chunk_markdown
from src.ingestion.cleaner import clean_markdown
from src.ingestion.sources import APPROVED_SOURCES, SOURCES_BY_FILENAME


class TestCleaner(unittest.TestCase):
    def test_strips_frontmatter_comments_and_anchors(self) -> None:
        raw = (
            "---\ntitle: Sample\n---\n"
            "# Handling Errors { #handling-errors }\n"
            "<!-- internal comment -->\n"
            "Use `HTTPException`.\n"
        )
        cleaned = clean_markdown(raw)
        self.assertNotIn("title: Sample", cleaned)
        self.assertNotIn("internal comment", cleaned)
        self.assertNotIn("{ #handling-errors }", cleaned)
        self.assertIn("# Handling Errors", cleaned)
        self.assertIn("Use `HTTPException`.", cleaned)

    def test_normalizes_admonitions_and_preserves_code_blocks(self) -> None:
        raw = (
            '!!! note "Tip"\n'
            "    Body inside admonition.\n\n"
            '    ```python {test="skip"}\n'
            "    # comment inside code\n"
            "    x = 1\n"
            "    ```\n\n"
            "/// warning\n"
            "Careful here.\n"
            "///\n"
        )
        cleaned = clean_markdown(raw)
        self.assertIn("**NOTE: Tip**", cleaned)
        self.assertIn("Body inside admonition.", cleaned)
        self.assertIn("```python\n# comment inside code\nx = 1\n```", cleaned)
        self.assertIn("**Warning:**", cleaned)


class TestChunker(unittest.TestCase):
    def test_tracks_section_breadcrumbs_and_ignores_code_comments(self) -> None:
        md = (
            "# Root Guide\n\n"
            "## Subtopic\n\n"
            "First paragraph explaining the error in enough detail for a chunk.\n\n"
            "```python\n# Not a markdown heading\nraise ValueError('bad')\n```\n"
        )
        chunks = chunk_markdown(md, max_chars=500, overlap_chars=50, min_chars=20)
        self.assertEqual(len(chunks), 1)
        section, text = chunks[0]
        self.assertEqual(section, "Root Guide > Subtopic")
        self.assertIn("# Not a markdown heading", text)

    def test_preserves_fenced_code_block_without_mid_fence_split(self) -> None:
        para = " ".join(["word"] * 60)
        code = "```python\n" + "\n".join(f"line_{i} = {i}" for i in range(12)) + "\n```"
        md = f"# Guide\n\n{para}\n\n{code}\n\n{para}\n"
        chunks = chunk_markdown(md, max_chars=450, overlap_chars=60, min_chars=50)
        self.assertGreaterEqual(len(chunks), 2)
        for _, text in chunks:
            self.assertEqual(text.count("```") % 2, 0, f"Unbalanced fence in chunk:\n{text}")

    def test_rejects_invalid_overlap_or_max_chars(self) -> None:
        with self.assertRaises(ValueError):
            chunk_markdown("# Hi\n\nText", max_chars=0)
        with self.assertRaises(ValueError):
            chunk_markdown("# Hi\n\nText", max_chars=200, overlap_chars=200)

    def test_chunk_document_matches_schema_contract(self) -> None:
        src = APPROVED_SOURCES[0]
        chunks = chunk_document(
            source=src,
            raw_text="# Handling Errors\n\nReturn 404 when item is missing.",
        )
        self.assertEqual(len(chunks), 1)
        chunk = chunks[0]
        self.assertEqual(chunk.chunk_id, f"{src.local_filename}#001")
        self.assertEqual(chunk.source, src.local_filename)
        self.assertEqual(chunk.section, "Handling Errors")
        self.assertEqual(chunk.url, src.canonical_url)

    def test_build_chunks_missing_dir_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                build_chunks(Path(tmp) / "does_not_exist")


class TestProcessedChunksContract(unittest.TestCase):
    CHUNKS_PATH = Path("data/processed/chunks.jsonl")

    def test_chunks_jsonl_exists_and_matches_schema(self) -> None:
        self.assertTrue(
            self.CHUNKS_PATH.exists(),
            "data/processed/chunks.jsonl must exist; run `python -m src.ingestion.pipeline`.",
        )
        lines = self.CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
        self.assertGreater(len(lines), 100)

        seen_ids: set[str] = set()
        seen_sources: set[str] = set()

        for raw_line in lines:
            row = json.loads(raw_line)
            self.assertEqual(set(row.keys()), {"chunk_id", "text", "source", "section", "url"})
            self.assertNotIn(row["chunk_id"], seen_ids)
            seen_ids.add(row["chunk_id"])
            seen_sources.add(row["source"])

            self.assertIn(row["source"], SOURCES_BY_FILENAME)
            self.assertTrue(isinstance(row["text"], str) and row["text"].strip())
            self.assertTrue(isinstance(row["section"], str) and row["section"].strip())
            self.assertTrue(row["url"].startswith("https://"))
            self.assertEqual(row["text"].count("```") % 2, 0)

        self.assertEqual(seen_sources, set(SOURCES_BY_FILENAME.keys()))


if __name__ == "__main__":
    unittest.main()
