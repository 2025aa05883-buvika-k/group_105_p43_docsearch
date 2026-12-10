"""In-memory conversation session state and store for multi-turn dialogue."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field


@dataclass
class ConversationSession:
    """Stores turn history and the active standalone topic for a single chat session."""

    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    messages: list[dict[str, str]] = field(default_factory=list)
    last_standalone_query: str = ""

    def add_user(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content})

    def add_assistant(self, content: str) -> None:
        self.messages.append({"role": "assistant", "content": content})

    def recent_history(self, limit: int | None = None) -> list[dict[str, str]]:
        """Return recent conversation turns in chronological order."""
        if limit is None:
            return list(self.messages)
        if limit <= 0:
            return []
        return list(self.messages[-limit:])

    def clear(self) -> None:
        """Reset turn history and active topic context."""
        self.messages.clear()
        self.last_standalone_query = ""


class SessionStore:
    """Process-local registry isolating multiple concurrent conversation sessions."""

    def __init__(self) -> None:
        self._sessions: dict[str, ConversationSession] = {}

    def create(self) -> ConversationSession:
        session = ConversationSession()
        self._sessions[session.session_id] = session
        return session

    def get(self, session_id: str) -> ConversationSession | None:
        return self._sessions.get(session_id)

    def delete(self, session_id: str) -> bool:
        return self._sessions.pop(session_id, None) is not None
