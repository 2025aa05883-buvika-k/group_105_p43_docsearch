"""Single-turn interactive helper for testing retrieval + grounded LLM generation."""
from __future__ import annotations

from urllib.error import HTTPError

from src.common import config
from src.rag.answer import answer_from_docs
from src.rag.model import AnswerGenerationError, request_completion
from src.retrieval import InvalidQueryError, Retriever, get_embedder


def show_model_reply(system_prompt: str, payload: str) -> str:
    reply = request_completion(system_prompt, payload)
    print("\nRaw LLM reply:", repr(reply))
    return reply


def main() -> int:
    embedder = get_embedder("st", config.EMBEDDING_MODEL)
    retriever = Retriever.from_dir(config.INDEX_DIR, embedder)

    print(f"Loaded index from {config.INDEX_DIR}. LLM provider: {config.LLM_PROVIDER} ({config.LLM_MODEL})")
    print("Type /quit to exit.")

    while True:
        try:
            question = input("\nYour question: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if question.lower() == "/quit":
            return 0
        if not question:
            print("Please enter a question.")
            continue

        try:
            result = retriever.search(question)
        except InvalidQueryError as exc:
            print(exc)
            continue

        try:
            answer = answer_from_docs(result, complete=show_model_reply)
        except AnswerGenerationError as exc:
            error = exc.__cause__
            if isinstance(error, HTTPError):
                print(f"LLM service ({config.LLM_PROVIDER}) returned HTTP {error.code}")
                print(error.read().decode("utf-8", errors="replace"))
                continue
            print(f"Model service error: {exc}")
            continue

        print(answer)


if __name__ == "__main__":
    raise SystemExit(main())
