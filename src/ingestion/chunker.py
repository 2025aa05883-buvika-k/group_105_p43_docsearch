"""Section-aware, code-preserving Markdown chunker for P43 (Member 1 — Danish)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import re

from src.ingestion.cleaner import clean_markdown
from src.ingestion.sources import APPROVED_SOURCES, SOURCES_BY_FILENAME, DocSource

try:
    from src.common.schema import Chunk
except ImportError:  # Standalone fallback when src/common/schema.py is absent
    @dataclass(frozen=True)
    class Chunk:  # type: ignore[no-redef]
        chunk_id: str
        text: str
        source: str
        section: str = ""
        url: str = ""

        def citation(self) -> str:
            return f"[{self.source} — {self.section}]" if self.section else f"[{self.source}]"

        def to_dict(self) -> dict:
            return asdict(self)


_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_FENCE_OPEN_RE = re.compile(r"^```")


def _split_into_sections(markdown_text: str, default_section: str) -> list[tuple[str, str]]:
    """Split cleaned Markdown into ``(section_breadcrumb, body)`` pairs.

    Heading detection ignores ``#`` comments inside fenced code blocks, and skips
    heading-only wrapper sections while still updating ``heading_stack``.
    """
    sections: list[tuple[str, str]] = []
    heading_stack: list[tuple[int, str]] = []
    current_lines: list[str] = []
    in_code_fence = False

    def flush_section() -> None:
        body = "\n".join(current_lines).strip()
        if not body:
            return
        non_heading_lines = [
            ln for ln in current_lines if ln.strip() and not _HEADING_RE.match(ln)
        ]
        if not non_heading_lines:
            return
        breadcrumb = " > ".join(title for _, title in heading_stack) or default_section
        sections.append((breadcrumb, body))

    for line in markdown_text.splitlines():
        if _FENCE_OPEN_RE.match(line.strip()):
            in_code_fence = not in_code_fence
            current_lines.append(line)
            continue

        if not in_code_fence:
            heading_match = _HEADING_RE.match(line)
            if heading_match:
                flush_section()
                current_lines = []
                level = len(heading_match.group(1))
                heading_title = heading_match.group(2).strip()
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, heading_title))
                current_lines.append(line)
                continue

        current_lines.append(line)

    flush_section()
    return sections


def _split_blocks_preserving_fences(text: str) -> list[str]:
    """Split section text into atomic blocks (paragraphs and intact code fences)."""
    blocks: list[str] = []
    buffer: list[str] = []
    in_fence = False

    for line in text.splitlines():
        stripped = line.strip()
        if _FENCE_OPEN_RE.match(stripped):
            if not in_fence:
                prose = "\n".join(buffer).strip()
                if prose:
                    blocks.extend(p.strip() for p in re.split(r"\n{2,}", prose) if p.strip())
                buffer = [line]
                in_fence = True
            else:
                buffer.append(line)
                fence_block = "\n".join(buffer).strip()
                if fence_block:
                    blocks.append(fence_block)
                buffer = []
                in_fence = False
            continue

        buffer.append(line)

    trailing = "\n".join(buffer).strip()
    if trailing:
        if in_fence:
            blocks.append(trailing)
        else:
            blocks.extend(p.strip() for p in re.split(r"\n{2,}", trailing) if p.strip())

    return blocks


def _hard_wrap_words(text: str, max_chars: int) -> list[str]:
    words = text.split()
    if not words:
        return [text[i : i + max_chars] for i in range(0, len(text), max_chars)]

    pieces: list[str] = []
    buf = ""
    for word in words:
        candidate = f"{buf} {word}".strip() if buf else word
        if len(candidate) <= max_chars:
            buf = candidate
        else:
            if buf:
                pieces.append(buf)
            if len(word) > max_chars:
                for i in range(0, len(word), max_chars):
                    pieces.append(word[i : i + max_chars])
                buf = ""
            else:
                buf = word
    if buf:
        pieces.append(buf)
    return pieces


def _split_oversized_block(block: str, max_chars: int) -> list[str]:
    """Split a single block that exceeds ``max_chars`` along line or sentence boundaries."""
    if len(block) <= max_chars:
        return [block]

    is_fenced = block.startswith("```") and block.endswith("```")
    lines = block.splitlines()

    if is_fenced and len(lines) >= 2:
        fence_header = lines[0]
        inner_lines = lines[1:-1]
        pieces: list[str] = []
        current: list[str] = []
        current_len = len(fence_header) + 5

        for line in inner_lines:
            line_len = len(line) + 1
            if current and current_len + line_len > max_chars:
                pieces.append(f"{fence_header}\n" + "\n".join(current) + "\n```")
                current = [line]
                current_len = len(fence_header) + 5 + line_len
            else:
                current.append(line)
                current_len += line_len

        if current:
            pieces.append(f"{fence_header}\n" + "\n".join(current) + "\n```")
        return pieces

    sentences = re.split(r"(?<=[.!?])\s+", block)
    if len(sentences) > 1:
        pieces = []
        buf = ""
        for sentence in sentences:
            candidate = f"{buf} {sentence}".strip() if buf else sentence
            if len(candidate) <= max_chars:
                buf = candidate
            else:
                if buf:
                    pieces.append(buf)
                if len(sentence) <= max_chars:
                    buf = sentence
                else:
                    pieces.extend(_hard_wrap_words(sentence, max_chars))
                    buf = ""
        if buf:
            pieces.append(buf)
        return pieces

    return _hard_wrap_words(block, max_chars)


def _tail_overlap_blocks(blocks: list[str], overlap_chars: int) -> list[str]:
    """Select trailing non-fenced prose blocks up to ``overlap_chars`` for context continuity."""
    if overlap_chars <= 0 or not blocks:
        return []

    selected: list[str] = []
    total = 0
    for block in reversed(blocks):
        if block.startswith("```"):
            break
        if total + len(block) > overlap_chars and selected:
            break
        selected.append(block)
        total += len(block) + 2
        if total >= overlap_chars:
            break

    selected.reverse()
    return selected


def chunk_markdown(
    markdown_text: str,
    default_section: str = "Overview",
    max_chars: int = 1400,
    overlap_chars: int = 180,
    min_chars: int = 150,
) -> list[tuple[str, str]]:
    """Clean and split Markdown into ``(section_breadcrumb, chunk_text)`` pairs."""
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("overlap_chars must satisfy 0 <= overlap_chars < max_chars")

    cleaned = clean_markdown(markdown_text)
    if not cleaned:
        return []

    sections = _split_into_sections(cleaned, default_section=default_section)
    raw_chunks: list[tuple[str, str]] = []

    for section, body in sections:
        atomic_blocks: list[str] = []
        for block in _split_blocks_preserving_fences(body):
            atomic_blocks.extend(_split_oversized_block(block, max_chars=max_chars))

        current_blocks: list[str] = []
        current_len = 0

        for block in atomic_blocks:
            sep = 2 if current_blocks else 0
            if current_blocks and current_len + sep + len(block) > max_chars:
                raw_chunks.append((section, "\n\n".join(current_blocks)))
                overlap_blocks = _tail_overlap_blocks(current_blocks, overlap_chars)
                while overlap_blocks and (
                    sum(len(b) for b in overlap_blocks)
                    + 2 * len(overlap_blocks)
                    + len(block)
                    > max_chars
                ):
                    overlap_blocks.pop(0)
                current_blocks = [*overlap_blocks, block]
                current_len = sum(len(b) for b in current_blocks) + 2 * max(
                    0, len(current_blocks) - 1
                )
            else:
                current_blocks.append(block)
                current_len += sep + len(block)

        if current_blocks:
            raw_chunks.append((section, "\n\n".join(current_blocks)))

    merged: list[tuple[str, str]] = []
    for section, text in raw_chunks:
        if (
            merged
            and len(text) < min_chars
            and merged[-1][0] == section
            and len(merged[-1][1]) + 2 + len(text) <= max_chars + min_chars
        ):
            prev_section, prev_text = merged[-1]
            merged[-1] = (prev_section, f"{prev_text}\n\n{text}")
        else:
            merged.append((section, text))

    return merged


def chunk_document(
    source: DocSource,
    raw_text: str,
    max_chars: int = 1400,
    overlap_chars: int = 180,
    min_chars: int = 150,
) -> list[Chunk]:
    """Produce contract-compliant :class:`Chunk` objects for an approved :class:`DocSource`."""
    section_chunks = chunk_markdown(
        raw_text,
        default_section=source.title,
        max_chars=max_chars,
        overlap_chars=overlap_chars,
        min_chars=min_chars,
    )
    return [
        Chunk(
            chunk_id=f"{source.local_filename}#{idx + 1:03d}",
            text=text,
            source=source.local_filename,
            section=section,
            url=source.canonical_url,
        )
        for idx, (section, text) in enumerate(section_chunks)
    ]


def build_chunks(
    raw_dir: Path,
    max_chars: int = 1400,
    overlap_chars: int = 180,
    min_chars: int = 150,
) -> list[Chunk]:
    """Read approved docs from ``raw_dir``, clean them, and return heading-aware chunks."""
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw documentation directory not found: {raw_dir}")

    all_chunks: list[Chunk] = []
    seen_texts: set[str] = set()

    for source in APPROVED_SOURCES:
        raw_file = raw_dir / source.local_filename
        if not raw_file.exists():
            continue
        raw_text = raw_file.read_text(encoding="utf-8")
        for chunk in chunk_document(
            source=source,
            raw_text=raw_text,
            max_chars=max_chars,
            overlap_chars=overlap_chars,
            min_chars=min_chars,
        ):
            if chunk.text in seen_texts:
                continue
            seen_texts.add(chunk.text)
            all_chunks.append(chunk)

    # Also support any extra local .md files placed in raw_dir beyond APPROVED_SOURCES.
    for extra_file in sorted(raw_dir.glob("*.md")):
        if extra_file.name in SOURCES_BY_FILENAME:
            continue
        fallback_source = DocSource(
            doc_id=extra_file.stem,
            source_name=extra_file.stem,
            title=extra_file.stem.replace("_", " ").title(),
            doc_type="manual",
            canonical_url=extra_file.as_posix(),
            raw_url="",
            local_filename=extra_file.name,
            license="Approved",
            version="local",
        )
        raw_text = extra_file.read_text(encoding="utf-8")
        for chunk in chunk_document(
            source=fallback_source,
            raw_text=raw_text,
            max_chars=max_chars,
            overlap_chars=overlap_chars,
            min_chars=min_chars,
        ):
            if chunk.text in seen_texts:
                continue
            seen_texts.add(chunk.text)
            all_chunks.append(chunk)

    if not all_chunks:
        raise ValueError(f"No chunks produced from {raw_dir}")
    return all_chunks
