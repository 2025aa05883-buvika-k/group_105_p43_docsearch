"""Interactive command-line interface for the P43 documentation assistant.

Run from the repository root: python -m src.chat.cli
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from src.chat.chat_service import ChatService
from src.chat.errors import ChatInputError
from src.chat.session import SessionStore
from src.common import config
from src.retrieval import IndexMismatchError, IndexNotFoundError, Retriever, get_embedder


def build_service() -> ChatService:
    """Initialize the embedding model, load the persisted FAISS index, and build ChatService."""
    embedder = get_embedder("st", config.EMBEDDING_MODEL)
    retriever = Retriever.from_dir(config.INDEX_DIR, embedder)
    return ChatService(retriever)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="P43 documentation assistant")
    parser.add_argument("--script", help="read inputs from a file, one per line")
    parser.add_argument("--log", help="append inputs and real outputs to this transcript file")
    args = parser.parse_args(argv)
    scripted = iter(Path(args.script).read_text(encoding="utf-8-sig").splitlines()) if args.script else None
    if args.log:
        Path(args.log).parent.mkdir(parents=True, exist_ok=True)

    def record(text: str) -> None:
        if args.log:
            with open(args.log, "a", encoding="utf-8") as fh:
                fh.write(f"[{datetime.now().isoformat(timespec='seconds')}] {text}\n")

    def say(text: str) -> None:
        print(text)
        record(text)

    try:
        service = build_service()
    except (ImportError, FileNotFoundError, IndexNotFoundError, IndexMismatchError, OSError, ValueError) as exc:
        print(f"Startup failed: {exc}", file=sys.stderr)
        print("Check dependencies, .env settings, and build the FAISS index first.", file=sys.stderr)
        return 1

    sessions = SessionStore()
    session = sessions.create()
    print("=" * 58)
    print(" P43 — Technical Documentation Search Assistant")
    print("=" * 58)
    print("Ask questions about the indexed approved documentation.")
    print("Commands: /help, /history, /reset, /quit")

    while True:
        try:
            if scripted is None:
                raw = input("\nYou: ")
            else:
                raw = next(scripted)
                print(f"\nYou: {raw}")
            record(f"You: {raw}")
        except (EOFError, KeyboardInterrupt, StopIteration):
            print("\nGoodbye.")
            break

        command = raw.strip().lower()
        if command in {"/quit", "/exit"}:
            print("Goodbye.")
            break
        if command == "/help":
            say("Ask a technical documentation question. Follow-ups use the current session context.")
            say("/history shows recent turns; /reset starts a fresh conversation; /quit exits.")
            continue
        if command == "/history":
            history = session.recent_history()
            if not history:
                say("No conversation history yet.")
            else:
                for item in history:
                    say(f"{item['role'].title()}: {item['content']}")
            continue
        if command == "/reset":
            session.clear()
            say("Conversation context cleared.")
            continue

        try:
            turn = service.respond(raw, session)
            if turn.retrieval_query != " ".join(raw.split()):
                say(f"[search query used: {turn.retrieval_query}]")
            say(f"\nAssistant: {turn.assistant_message}")
            say(f"[reason: {turn.retrieval_reason}]")
        except ChatInputError as exc:
            say(f"Assistant: {exc}")
        except Exception as exc:  # final safety boundary for unexpected runtime failures
            say("Assistant: Something went wrong while processing that question. Please try again.")
            print(f"[diagnostic] {type(exc).__name__}: {exc}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
