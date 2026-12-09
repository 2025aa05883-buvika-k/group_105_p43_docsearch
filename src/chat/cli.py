"""Interactive command-line interface for the P43 documentation assistant.

Run from the repository root: python -m src.chat.cli
"""
from __future__ import annotations

import sys
from urllib.error import HTTPError, URLError

from src.chat.chat_service import ChatService
from src.chat.errors import ChatInputError
from src.chat.session import SessionStore
from src.common import config
from src.rag.model import AnswerGenerationError
from src.retrieval import IndexMismatchError, IndexNotFoundError, get_embedder, Retriever


def build_service() -> ChatService:
    embedder = get_embedder("st", config.EMBEDDING_MODEL)
    retriever = Retriever.from_dir(config.INDEX_DIR, embedder)
    return ChatService(retriever)


def main() -> int:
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
            raw = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        command = raw.strip().lower()
        if command in {"/quit", "/exit"}:
            print("Goodbye.")
            break
        if command == "/help":
            print("Ask a technical documentation question. Follow-ups use the current session context.")
            print("/history shows recent turns; /reset starts a fresh conversation; /quit exits.")
            continue
        if command == "/history":
            history = session.recent_history()
            if not history:
                print("No conversation history yet.")
            else:
                for item in history:
                    print(f"{item['role'].title()}: {item['content']}")
            continue
        if command == "/reset":
            session.clear()
            print("Conversation context cleared.")
            continue

        try:
            turn = service.respond(raw, session)
            print(f"\nAssistant: {turn.assistant_message}")
        except ChatInputError as exc:
            print(f"Assistant: {exc}")
        except Exception as exc:  # final safety boundary for unexpected runtime failures
            print("Assistant: Something went wrong while processing that question. Please try again.")
            print(f"[diagnostic] {type(exc).__name__}: {exc}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
