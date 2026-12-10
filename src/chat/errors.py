"""Custom exceptions for the conversational chat layer."""
from __future__ import annotations


class ChatInputError(ValueError):
    """Raised when user input is missing, non-textual, or exceeds length limits."""
