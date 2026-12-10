"""Member 4 tests: sessions, follow-up query construction and chat orchestration."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.chat.chat_service import (
    ChatService, make_standalone_query, validate_user_input,
)
from src.chat.errors import ChatInputError
from src.chat.session import ConversationSession, SessionStore
from src.rag.answer import NOT_FOUND
from src.rag.model import AnswerGenerationError
from src.retrieval import HashingEmbedder, Retriever, VectorIndex
from src.common.schema import Chunk


def test_session_store_keeps_sessions_separate():
    store = SessionStore()
    first, second = store.create(), store.create()
    first.add_user("hello")
    assert first.session_id != second.session_id
    assert len(first.recent_history()) == 1
    assert second.recent_history() == []


def test_session_history_limit_and_reset():
    session = ConversationSession()
    session.add_user("one")
    session.add_assistant("two")
    assert session.recent_history(1) == [{"role": "assistant", "content": "two"}]
    session.clear()
    assert session.recent_history() == []
    assert session.last_standalone_query == ""


@pytest.mark.parametrize("bad", ["", "  ", None, 42, "x" * 1001])
def test_input_validation_rejects_bad_values(bad):
    with pytest.raises(ChatInputError):
        validate_user_input(bad)


def test_input_validation_normalises_whitespace():
    assert validate_user_input("  how  do  I\nfix it? ") == "how do I fix it?"


def test_follow_up_is_rewritten_using_previous_topic():
    session = ConversationSession(last_standalone_query="How do I configure API authentication?")
    query = make_standalone_query("What about Windows?", session)
    assert query == "How do I configure API authentication? Follow-up: What about Windows?"


def test_new_standalone_question_does_not_inherit_old_topic():
    session = ConversationSession(last_standalone_query="How do I configure API authentication?")
    assert make_standalone_query("Explain CORS middleware configuration.", session) == "Explain CORS middleware configuration."


def test_chat_service_calls_retriever_with_rewritten_query_and_updates_history():
    result = SimpleNamespace(reason="ok")
    retriever = Mock()
    retriever.search.return_value = result
    service = ChatService(retriever, answer_fn=Mock(return_value="Quoted evidence.\n\n[guide.md — Auth]"))
    session = ConversationSession(last_standalone_query="How do I configure API authentication?")
    turn = service.respond("What about Windows?", session)

    expected = "How do I configure API authentication? Follow-up: What about Windows?"
    retriever.search.assert_called_once_with(expected)
    assert turn.retrieval_query == expected
    assert turn.citations_present
    assert session.recent_history() == [
        {"role": "user", "content": "What about Windows?"},
        {"role": "assistant", "content": "Quoted evidence.\n\n[guide.md — Auth]"},
    ]
    assert session.last_standalone_query == "How do I configure API authentication?"


def test_low_confidence_not_found_is_preserved():
    retriever = Mock()
    retriever.search.return_value = SimpleNamespace(reason="below_threshold")
    service = ChatService(retriever, answer_fn=Mock(return_value=NOT_FOUND))
    turn = service.respond("Explain a topic absent from these docs.", ConversationSession())
    assert turn.assistant_message == NOT_FOUND
    assert not turn.citations_present


def test_generation_failure_is_controlled_and_session_continues():
    retriever = Mock()
    retriever.search.return_value = object()
    service = ChatService(retriever, answer_fn=Mock(side_effect=AnswerGenerationError("secret detail")))
    session = ConversationSession()
    turn = service.respond("How does authentication work?", session)
    assert turn.retrieval_reason == "generation_error"
    assert "temporarily unavailable" in turn.assistant_message
    assert "secret detail" not in turn.assistant_message
    assert len(session.messages) == 2


def test_real_retriever_and_chat_service_integration_without_external_llm():
    chunks = [
        Chunk("auth#1", "API keys authenticate requests. Send the key in the Authorization header.",
              "authentication.md", "API keys"),
        Chunk("cors#1", "Configure CORSMiddleware and allow_origins for browser requests.",
              "fastapi_cors.md", "CORS"),
    ]
    retriever = Retriever(VectorIndex.build(chunks, HashingEmbedder()), min_score=0.0, grounding_guard=False)
    service = ChatService(retriever, answer_fn=lambda result: (
        f"{result.relevant_hits[0].chunk.text}\n\n{result.relevant_hits[0].chunk.citation()}"
        if result.confident else NOT_FOUND
    ))
    session = ConversationSession()
    first = service.respond("How do API keys authenticate requests?", session)
    second = service.respond("What about this?", session)
    assert first.assistant_message != NOT_FOUND
    assert second.retrieval_query.startswith("How do API keys authenticate requests?")
    assert len(session.messages) == 4

def test_retrieval_failure_is_controlled():
    retriever = Mock()
    retriever.search.side_effect = RuntimeError("Internal backend details")

    service = ChatService(retriever)
    session = ConversationSession()

    turn = service.respond(
        "How does FastAPI handle errors?",
        session
    )

    assert turn.retrieval_reason == "retrieval_error"
    assert "temporarily unavailable" in turn.assistant_message
    assert "Internal backend details" not in turn.assistant_message

@pytest.mark.parametrize("question", ["How do I set a read timeout in HTTPX?", "Why is my FAISS index not trained?"])
def test_topic_change_does_not_inherit_context(question):
    session = ConversationSession(last_standalone_query="How do I configure CORS in FastAPI?")
    assert make_standalone_query(question, session) == question


def test_not_found_question_does_not_stick_as_context():
    retriever = Mock()
    retriever.search.return_value = SimpleNamespace(reason="unsupported_identifier")
    session = ConversationSession(last_standalone_query="old topic")
    ChatService(retriever, answer_fn=Mock(return_value=NOT_FOUND)).respond("Why use gRPC?" + " in production systems", session)
    assert session.last_standalone_query == ""
