"""End-to-end orchestration tests using the real chat service contract.

The backend dependencies are fakes here so the test is deterministic and does not
require downloading an embedding model or calling an LLM. A separate manual run
must still be performed against the real FAISS index and configured model.
"""
from types import SimpleNamespace

from src.chat.chat_service import ChatService
from src.chat.session import ConversationSession
from src.rag.answer import NOT_FOUND


class FakeRetriever:
    def __init__(self):
        self.queries = []

    def search(self, query):
        self.queries.append(query)
        confident = "roman empire" not in query.lower()
        return SimpleNamespace(
            query=query,
            confident=confident,
            reason="ok" if confident else "below_threshold",
            relevant_hits=[],
        )


def fake_grounded_answer(result):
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
