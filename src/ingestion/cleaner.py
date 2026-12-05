"""Markdown normalization and cleaning utilities for technical documentation."""

from __future__ import annotations

import re

_FRONTMATTER_RE = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_MKDOCS_ANCHOR_RE = re.compile(r"\s*\{\s*#[^}]+\}")
_MKDOCS_ATTR_RE = re.compile(r"\{[.:][^}]+\}")
_HEADING_ANCHOR_RE = re.compile(r"^(#{1,6}\s+.*?)\s*\{\s*#[^}]+\}\s*$", re.MULTILINE)
_ADMONITION_HEADER_RE = re.compile(r"^(?:!!!|\?\?\?)\s+(\w+)(?:\s+\"([^\"]+)\")?\s*$")
_FENCE_LINE_RE = re.compile(r"^```([a-zA-Z0-9_+-]*)(?:\s+\{[^}]+\})?\s*$")
_FENCED_BLOCK_RE = re.compile(r"(```[^\n]*\n.*?\n```)", re.DOTALL)
_INCLUDE_DIRECTIVE_RE = re.compile(r"^\{\*\s*([^*\n]+?)\s*\*\}\s*$", re.MULTILINE)
_SNIPPET_DIRECTIVE_RE = re.compile(r"^\{!\s*([^!\n]+?)\s*!\}\s*$", re.MULTILINE)


def _strip_frontmatter(text: str) -> str:
    return _FRONTMATTER_RE.sub("", text, count=1)


def _normalize_admonitions_and_fences(text: str) -> str:
    """Dedent MkDocs admonition blocks (!!! / ???) and normalize fence headers."""
    lines = text.splitlines()
    out: list[str] = []
    in_admonition = False
    in_fence = False

    for raw_line in lines:
        line = raw_line.rstrip()
        stripped = line.strip()

        if in_admonition:
            if line.startswith("    "):
                line = line[4:]
                stripped = line.strip()
            elif stripped == "":
                out.append("")
                continue
            else:
                in_admonition = False

        if _FENCE_LINE_RE.match(stripped) and not in_fence:
            match = _FENCE_LINE_RE.match(stripped)
            lang = match.group(1) if match else ""
            out.append(f"```{lang}".rstrip())
            in_fence = True
            continue

        if in_fence:
            if stripped == "```":
                out.append("```")
                in_fence = False
            else:
                out.append(line)
            continue

        admonition_match = _ADMONITION_HEADER_RE.match(stripped)
        if admonition_match:
            kind = admonition_match.group(1).upper()
            label = admonition_match.group(2)
            out.append(f"**{kind}: {label}**" if label else f"**{kind}:**")
            in_admonition = True
            continue

        out.append(line)

    return "\n".join(out)


def _clean_prose_segment(segment: str) -> str:
    """Clean non-code-block Markdown prose while preserving headings and structure."""
    segment = _HTML_COMMENT_RE.sub("", segment)
    segment = _HEADING_ANCHOR_RE.sub(r"\1", segment)
    segment = _MKDOCS_ANCHOR_RE.sub("", segment)
    segment = _MKDOCS_ATTR_RE.sub("", segment)

    # Convert MkDocs/FastAPI include placeholders into readable code references.
    segment = _INCLUDE_DIRECTIVE_RE.sub(r"[Code example reference: `\1`]", segment)
    segment = _SNIPPET_DIRECTIVE_RE.sub(r"[Snippet reference: `\1`]", segment)

    cleaned_lines: list[str] = []
    for raw_line in segment.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        # Normalize FastAPI/PyMdown `///` block markers (e.g., `/// tab | ...`, `/// note`, `///`).
        if stripped.startswith("///"):
            directive = stripped[3:].strip()
            if not directive:
                continue
            cleaned_lines.append(f"**{directive.capitalize()}:**")
            continue

        # Strip simple inline HTML break/heading wrapper tags common in MkDocs prose.
        line = re.sub(r"</?h[1-6]>", "", line).replace("<br>", " ").replace("<br/>", " ")
        cleaned_lines.append(line)

    result = "\n".join(cleaned_lines)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result


def clean_markdown(raw_text: str) -> str:
    """Normalize raw Markdown documentation while keeping fenced code blocks intact."""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = _strip_frontmatter(text)
    text = _normalize_admonitions_and_fences(text)

    parts = _FENCED_BLOCK_RE.split(text)
    cleaned_parts: list[str] = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            cleaned_parts.append(part.strip())
        else:
            cleaned_parts.append(_clean_prose_segment(part))

    combined = "\n".join(p for p in cleaned_parts if p is not None)
    combined = re.sub(r"\n{3,}", "\n\n", combined)
    return combined.strip()
