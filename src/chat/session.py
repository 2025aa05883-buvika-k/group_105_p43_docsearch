"""In-memory conversation sessions for the P43 documentation assistant.

A session stores dialogue turns and the standalone retrieval query used for each turn.
It is deliberately process-local: Phase I does not require durable user accounts.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4


@dataclass
class Message:
    role: str
    content: str


@dataclass
class ConversationSession:
    session_id: str = field(default_factory=lambda: str(uuid4()))
    messages: list[Message] = field(default_factory=list)
    last_standalone_query: str = ""

    def add_user(self, content: str) -> None:
        self.messages.append(Message("user", content))

    def add_assistant(self, content: str) -> None:
        self.messages.append(Message("assistant", content))

    def recent_history(self, max_messages: int = 8) -> list[dict[str, str]]:
        if max_messages < 0:
            raise ValueError("max_messages cannot be negative")
        return [{"role": m.role, "content": m.content} for m in self.messages[-max_messages:]] if max_messages else []

    def clear(self) -> None:
        self.messages.clear()
        self.last_standalone_query = ""


class SessionStore:
    """Simple in-memory store supporting multiple independent sessions."""
    def __init__(self) -> None:
        self._sessions: dict[str, ConversationSession] = {}

    def create(self) -> ConversationSession:
        session = ConversationSession()
        self._sessions[session.session_id] = session
        return session

    def get(self, session_id: str) -> ConversationSession:
        try:
            return self._sessions[session_id]
        except KeyError as exc:
            raise KeyError(f"Unknown conversation session: {session_id}") from exc

    def close(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
