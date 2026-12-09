"""Exceptions and safe user-facing error messages for the chat layer."""


class ChatError(RuntimeError):
    """Base exception for controlled chat-layer failures."""


class ChatInputError(ValueError):
    """Raised when user input is empty, non-text or too long."""
