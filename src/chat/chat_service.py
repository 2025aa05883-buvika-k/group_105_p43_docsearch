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
# Only explicit continuations or referring words count as follow-ups.
FOLLOW_UP_START = re.compile(r"^(?:and|also|then|what about|how about|what if|why does that|why is that)\b", re.I)
PRONOUN_ONLY = re.compile(r"\b(it|its|this|that|they|them|those|these|same)\b", re.I)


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
            if retrieval_query == question:
                session.last_standalone_query = question
            return ChatTurn(question, retrieval_query, answer, "generation_error", False)
        except (FileNotFoundError, RuntimeError, OSError):
            answer = "The documentation search service is temporarily unavailable. Please try again later."
            session.add_user(question)
            session.add_assistant(answer)
            if retrieval_query == question:
                session.last_standalone_query = question
            return ChatTurn(question, retrieval_query, answer, "retrieval_error", False)

        if not isinstance(answer, str) or not answer.strip():
            answer = NOT_FOUND

        session.add_user(question)
        session.add_assistant(answer)
        # Keep only a fresh, answered question as the topic, so context never chains or sticks.
        if retrieval_query == question:
            session.last_standalone_query = "" if answer == NOT_FOUND else question

        reason = getattr(result, "reason", "ok")
        # RAG returns verbatim source excerpts followed by [source — section] citations.
        has_citation = bool(re.search(r"\[[^\]]+\]", answer))
        return ChatTurn(question, retrieval_query, answer, reason, has_citation)
