"""Conversation orchestration integrating Member 2 retrieval and Member 3 RAG."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Any

from src.chat.errors import ChatInputError
from src.chat.session import ConversationSession
from src.rag.answer import answer_from_docs, NOT_FOUND
from src.rag.model import AnswerGenerationError
from src.retrieval import InvalidQueryError

MAX_INPUT_CHARS = 1000
FOLLOW_UP_START = re.compile(
    r"^(?:and\b|also\b|what about\b|how about\b|then\b|why\b|"
    r"what if\b|does it\b|can it\b|is it\b|will it\b|"
    r"how do i\b|how can i\b|what happens\b|where is\b|"
    r"which one\b|that\b|this\b|it\b|those\b|these\b)",
    re.IGNORECASE,
)
PRONOUN_ONLY = re.compile(r"\b(it|this|that|they|them|those|these|there|same)\b", re.I)


def validate_user_input(value: object) -> str:
    if not isinstance(value, str):
        raise ChatInputError("Please enter your question as text.")
    value = " ".join(value.split())
    if not value:
        raise ChatInputError("Please enter a question.")
    if len(value) > MAX_INPUT_CHARS:
        raise ChatInputError(f"Your question is too long (maximum {MAX_INPUT_CHARS} characters).")
    return value


def make_standalone_query(question: str, session: ConversationSession) -> str:
    """Resolve elliptical follow-ups before calling Retriever.search.

    Retrieval contract requires a standalone query. We use the previous standalone
    query as topic context rather than passing the assistant's potentially long
    quoted answer back into the embedding/grounding pipeline.
    """
    previous = session.last_standalone_query.strip()
    if not previous:
        return question
    is_follow_up = bool(FOLLOW_UP_START.search(question)) or bool(PRONOUN_ONLY.search(question)) or len(question.split()) <= 3
    if not is_follow_up:
        return question
    suffix = f" Follow-up: {question}"
    available = MAX_INPUT_CHARS - len(suffix)
    if available <= 0:
        return question[:MAX_INPUT_CHARS]
    # Preserve the complete current turn; trim only older context if necessary.
    return f"{previous[:available].rstrip()}{suffix}"


@dataclass
class ChatTurn:
    user_message: str
    retrieval_query: str
    assistant_message: str
    retrieval_reason: str = ""
    citations_present: bool = False


class ChatService:
    """Thin orchestrator; dependencies are injectable for deterministic unit tests."""
    def __init__(
        self,
        retriever: Any,
        *,
        answer_fn: Callable = answer_from_docs,
    ) -> None:
        self.retriever = retriever
        self.answer_fn = answer_fn

    def respond(self, user_message: object, session: ConversationSession) -> ChatTurn:
        question = validate_user_input(user_message)
        retrieval_query = make_standalone_query(question, session)

        try:
            result = self.retriever.search(retrieval_query)
            answer = self.answer_fn(result)
        except (ChatInputError, InvalidQueryError):
            raise
        except AnswerGenerationError:
            # Do not leak credentials, provider URLs, or raw backend details to users.
            answer = "The answer-generation service is temporarily unavailable. Please try again later."
            session.add_user(question)
            session.add_assistant(answer)
            session.last_standalone_query = retrieval_query
            return ChatTurn(question, retrieval_query, answer, "generation_error", False)
        except (FileNotFoundError, RuntimeError, OSError):
            answer = "The documentation search service is temporarily unavailable. Please try again later."
            session.add_user(question)
            session.add_assistant(answer)
            session.last_standalone_query = retrieval_query
            return ChatTurn(question, retrieval_query, answer, "retrieval_error", False)

        if not isinstance(answer, str) or not answer.strip():
            answer = NOT_FOUND

        session.add_user(question)
        session.add_assistant(answer)
        session.last_standalone_query = retrieval_query

        reason = getattr(result, "reason", "ok")
        # RAG returns verbatim source excerpts followed by [source — section] citations.
        has_citation = bool(re.search(r"\[[^\]]+\]", answer))
        return ChatTurn(question, retrieval_query, answer, reason, has_citation)
