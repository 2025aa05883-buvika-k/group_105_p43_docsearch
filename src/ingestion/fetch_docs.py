"""Fetch approved official documentation pages into data/raw/."""

from __future__ import annotations

import argparse
from pathlib import Path
import ssl
import urllib.error
import urllib.request

try:
    import certifi
except ImportError:  # pragma: no cover - optional fallback to system certs
    certifi = None

from src.ingestion.sources import APPROVED_SOURCES, DocSource

DEFAULT_RAW_DIR = Path("data/raw")
USER_AGENT = "P43-TechDoc-Ingestion/1.0 (+https://github.com/bits-conv-ai)"


def _build_ssl_context() -> ssl.SSLContext:
    if certifi is not None:
        return ssl.create_default_context(cafile=certifi.where())
    return ssl.create_default_context()


def fetch_source(
    source: DocSource,
    output_dir: Path = DEFAULT_RAW_DIR,
    force: bool = False,
    timeout: int = 20,
) -> tuple[bool, str]:
    """Download one approved documentation file if missing or forced.

    Returns:
        Tuple of ``(success, status_message)``.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / source.local_filename

    if target.exists() and not force and target.stat().st_size > 0:
        return True, f"skipped (exists): {target}"

    req = urllib.request.Request(source.raw_url, headers={"User-Agent": USER_AGENT})
    ssl_ctx = _build_ssl_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl_ctx) as resp:
            if resp.status != 200:
                return False, f"HTTP {resp.status} for {source.raw_url}"
            content = resp.read().decode("utf-8")
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, UnicodeDecodeError) as exc:
        return False, f"error fetching {source.raw_url}: {exc}"

    if not content.strip():
        return False, f"empty response for {source.raw_url}"

    target.write_text(content, encoding="utf-8")
    return True, f"downloaded ({len(content)} chars): {target}"


def fetch_all(
    output_dir: Path = DEFAULT_RAW_DIR,
    force: bool = False,
) -> dict[str, list[str]]:
    """Fetch all approved sources and return summary of succeeded/failed doc_ids."""
    succeeded: list[str] = []
    failed: list[str] = []

    for source in APPROVED_SOURCES:
        ok, msg = fetch_source(source, output_dir=output_dir, force=force)
        print(f"[{source.doc_id}] {msg}")
        if ok:
            succeeded.append(source.doc_id)
        else:
            failed.append(source.doc_id)

    return {"succeeded": succeeded, "failed": failed}


def main() -> int:
    parser = argparse.ArgumentParser(description="Download approved P43 raw documentation.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help="Directory to store downloaded raw Markdown files.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download files even if they already exist locally.",
    )
    args = parser.parse_args()

    result = fetch_all(output_dir=args.output_dir, force=args.force)
    print(
        f"\nCompleted: {len(result['succeeded'])} succeeded, {len(result['failed'])} failed."
    )
    return 0 if not result["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
