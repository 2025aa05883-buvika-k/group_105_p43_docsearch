"""End-to-end integration tests across chat, retrieval, grounding, and RAG answer layers.

Uses deterministic HashingEmbedder and a mocked LLM completion function so the full
pipeline runs offline without downloading models or requiring live API keys, plus
a lightweight FakeRetriever orchestration check.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from src.chat import cli
from src.chat.chat_service import ChatService
from src.chat.errors import ChatInputError
from src.chat.session import ConversationSession
from src.common.schema import Chunk
from src.rag.answer import NOT_FOUND, answer_from_docs
from src.rag.model import AnswerGenerationError
from src.retrieval import HashingEmbedder, Retriever, VectorIndex


class FakeRetriever:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def search(self, query: str) -> SimpleNamespace:
        self.queries.append(query)
        confident = "roman empire" not in query.lower()
        return SimpleNamespace(
            query=query,
            confident=confident,
            reason="ok" if confident else "below_threshold",
            relevant_hits=[],
        )


def fake_grounded_answer(result: SimpleNamespace) -> str:
    if not result.confident:
        return NOT_FOUND
    return "HTTPX raises a TimeoutException after network inactivity.\n\n[httpx_timeouts.md — Timeouts]"


def test_two_turn_conversation_and_out_of_scope_fallback():
    retriever = FakeRetriever()
    app = ChatService(retriever, answer_fn=fake_grounded_answer)
    session = ConversationSession()

    first = app.respond("How does HTTPX handle timeouts?", session)
    follow_up = app.respond("What about this exception?", session)
    unsupported = app.respond("Explain the Roman Empire.", session)

    assert first.citations_present
    assert "HTTPX" in follow_up.retrieval_query
    assert retriever.queries[1].startswith("How does HTTPX handle timeouts?")
    assert unsupported.assistant_message == NOT_FOUND
    assert len(session.messages) == 6


CORPUS = [
    Chunk(
        "fastapi_handling_errors.md#001",
        "To return HTTP responses with errors to the client, use HTTPException. "
        "Raise HTTPException(status_code=404, detail='Item not found').",
        "fastapi_handling_errors.md",
        "Handling Errors > Use HTTPException",
        "https://fastapi.tiangolo.com/tutorial/handling-errors/",
    ),
    Chunk(
        "httpx_timeouts.md#001",
        "Set separate connect and read timeouts with httpx.Timeout(10.0, read=5.0) "
        "or disable timeouts with timeout=None.",
        "httpx_timeouts.md",
        "Timeouts > Fine-grained configuration",
        "https://www.python-httpx.org/advanced/timeouts/",
    ),
    Chunk(
        "fastapi_cors.md#001",
        "Configure CORSMiddleware in FastAPI with allow_origins and set "
        "allow_credentials=True to allow cookies and Authorization headers.",
        "fastapi_cors.md",
        "CORS > Use CORSMiddleware",
        "https://fastapi.tiangolo.com/tutorial/cors/",
    ),
    Chunk(
        "fastapi_dependencies.md#001",
        "Dependency Injection means declaring required dependencies with Depends "
        "so FastAPI resolves shared logic automatically.",
        "fastapi_dependencies.md",
        "Dependencies > First Steps",
        "https://fastapi.tiangolo.com/tutorial/dependencies/",
    ),
]


def _build_e2e_service(complete_fn=None) -> ChatService:
    index = VectorIndex.build(CORPUS, HashingEmbedder())
    retriever = Retriever(index, min_score=0.05, default_k=3, grounding_guard=True, max_unknown_ratio=0.5)
    if complete_fn is None:
        complete_fn = lambda _sys, _payload: json.dumps({"excerpts": [{"passage_id": "P1"}]})
    return ChatService(retriever, answer_fn=lambda res: answer_from_docs(res, complete=complete_fn))


def test_e2e_uc1_and_uc2_return_cited_answers():
    service = _build_e2e_service()
    session = ConversationSession()

    t1 = service.respond("How do I return a 404 error with HTTPException in FastAPI?", session)
    assert t1.retrieval_reason == "ok"
    assert t1.citations_present
    assert "HTTPException" in t1.assistant_message
    assert "fastapi_handling_errors.md" in t1.assistant_message

    t2 = service.respond("How do I configure read timeouts or disable timeouts in HTTPX?", session)
    assert t2.retrieval_reason == "ok"
    assert t2.citations_present
    assert "httpx_timeouts.md" in t2.assistant_message


def test_e2e_uc3_multiturn_followup_uses_prior_topic():
    service = _build_e2e_service()
    session = ConversationSession()

    first = service.respond("How do I configure CORS in FastAPI?", session)
    assert first.citations_present

    second = service.respond("How do I allow credentials with it?", session)
    assert second.retrieval_query.startswith("How do I configure CORS in FastAPI?")
    assert second.citations_present
    assert "allow_credentials=True" in second.assistant_message


def test_e2e_uc4_unsupported_identifier_returns_not_found():
    called = False

    def fail_if_called(_sys, _payload):
        nonlocal called
        called = True
        return '{"excerpts": [{"passage_id": "P1"}]}'

    service = _build_e2e_service(complete_fn=fail_if_called)
    session = ConversationSession()
    turn = service.respond("Why do we use gRPC over FastAPI in microservices?", session)
    assert turn.assistant_message == NOT_FOUND
    assert turn.retrieval_reason == "unsupported_identifier"
    assert not turn.citations_present
    assert not called


def test_e2e_uc5_insufficient_context_model_refusal_returns_not_found():
    service = _build_e2e_service(complete_fn=lambda _sys, _payload: '{"excerpts": []}')
    session = ConversationSession()
    turn = service.respond("What changed in Pydantic v3 about BaseModel?", session)
    assert turn.assistant_message == NOT_FOUND
    assert not turn.citations_present


def test_e2e_negative_inputs_and_llm_failure_controlled():
    service = _build_e2e_service(complete_fn=lambda _s, _p: (_ for _ in ()).throw(AnswerGenerationError("down")))
    session = ConversationSession()

    try:
        service.respond("   ", session)
        assert False, "Expected ChatInputError for blank input"
    except ChatInputError:
        pass

    turn = service.respond("What is dependency injection in FastAPI?", session)
    assert turn.retrieval_reason == "generation_error"
    assert "temporarily unavailable" in turn.assistant_message


def test_e2e_cli_script_and_log_roundtrip(tmp_path, monkeypatch):
    script_file = tmp_path / "inputs.txt"
    log_file = tmp_path / "transcript.log"
    script_file.write_text(
        "How do I return a 404 error with HTTPException in FastAPI?\n/history\n/reset\n/quit\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(cli, "build_service", lambda: _build_e2e_service())
    rc = cli.main(["--script", str(script_file), "--log", str(log_file)])
    assert rc == 0
    logged = Path(log_file).read_text(encoding="utf-8")
    assert "HTTPException" in logged
    assert "Conversation context cleared." in logged
