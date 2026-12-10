# Member 4 implementation notes

## Files owned

- `src/chat/session.py`: in-memory session and turn history.
- `src/chat/chat_service.py`: validates the user message, contextualizes elliptical
  follow-ups, calls the existing retriever and RAG answer function, and handles failures.
- `src/chat/errors.py`: chat-specific input errors.
- `src/chat/cli.py`: interactive terminal loop and commands.
- `tests/test_chat.py`, `tests/test_e2e.py`: deterministic tests for the chat layer.

## Actual interfaces consumed

The implementation follows `docs/interface_contract.md`:

```python
retriever.search(standalone_question)  # Member 2
answer_from_docs(retrieval_result)     # Member 3
```

It deliberately does not duplicate the retrieval threshold or change the RAG prompt.
The current RAG implementation returns verbatim excerpts with citations; the chat
application displays those excerpts unchanged.

## Follow-up handling

A message is a follow-up if it starts with a continuation ("and", "what about"), contains a
referring word ("it", "them", "this") or has at most three words. The last fresh, answered
question is added as context. Context is not chained, and a not-found fresh question clears it.

## Run and verify

See `README.md`. Transcripts are saved with `python -m src.chat.cli --log <file>`.
