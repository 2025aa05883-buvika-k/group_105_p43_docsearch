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

The retriever requires a standalone question. When a message is elliptical (for
example, "What about Windows?" or "Why does that happen?"), the service prepends
the previous standalone retrieval query and then appends the new follow-up. A new
self-contained question is sent to retrieval unchanged. Only the last standalone
query is used as retrieval context; the full user/assistant transcript remains
available in the session for `/history`.

## Run locally

1. Install `requirements.txt`.
2. Copy `.env.example` to `.env` and configure the LLM endpoint/model/key.
3. Build the real semantic index: `python -m scripts.build_index`.
4. Start the chat: `python -m src.chat.cli`.
5. Run tests: `pytest -q`.

The test suite in this development environment could not be executed because
`faiss-cpu` is not installed and package installation is unavailable offline.
Python syntax compilation succeeded. Run the tests in the project virtual
environment before treating them as passing evidence.

## Manual verification still required

- Start the CLI with the real index and configured LLM.
- Run five in-scope questions including one follow-up sequence.
- Run an out-of-scope question and an empty input.
- Capture actual transcripts/screenshots and record pass/fail results.
- Confirm the model endpoint returns expected JSON for the Member 3 prompt.
- Add the real commit ID, cross-module review, and video timestamp to
  `CONTRIBUTIONS.md`.
