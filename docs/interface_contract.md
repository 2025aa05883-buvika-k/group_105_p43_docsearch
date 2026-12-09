# Interface contract (agree on this first — then everyone can work in parallel)

```
Member 1  ──chunks.jsonl──▶  Member 2  ──RetrievalResult──▶  Member 3  ──answer + citations──▶  Member 4
(ingestion)                  (index+search)                  (RAG)                               (chat loop)
```

## 1. Member 1 → Member 2: `data/processed/chunks.jsonl`
One JSON per line: `chunk_id` (unique, stable), `text`, `source`, optional `section`, `url`. Validated by `src/common/schema.py`.

## 2. Member 2 → Member 3: `Retriever.search(question) -> RetrievalResult`
```python
result = retriever.search("Why do I get a 401 error?", k=4)
result.confident          # bool  - False => answer "not found in the approved documentation"
result.relevant_hits      # hits with score >= threshold (what the LLM may use)
result.hits               # raw top-k (debugging / evaluation)
hit.chunk.text, hit.chunk.chunk_id, hit.chunk.citation(), hit.score, hit.rank
result.top_score, result.threshold, result.latency_ms
```
Raises `InvalidQueryError` (empty/oversized/non-text query or bad k), `IndexNotFoundError`, `IndexMismatchError`.

## 3. Member 4 → Member 2: the question must be STANDALONE
`search("and on Windows?")` will retrieve garbage. The chat loop rewrites follow-ups using history first
(e.g. "How do I fix 401 errors on Windows?") and only then calls `search()`.

## 4. Member 3 → Member 4
`answer_from_docs(result) -> str` (final text with citations, or the fixed not-found message). Exact signature to be agreed by Members 3 & 4.

### Update (Member 2): extra fields on `RetrievalResult`
`result.reason` is `"ok"`, `"below_threshold"`, `"unsupported_identifier"` or `"mostly_unknown_terms"`; `result.unknown_terms` lists query terms that never appear in the approved docs (for example `('gRPC', 'microservices')`). When the lexical grounding guard fires, `confident` is `False` and `relevant_hits` is empty, so Member 3's existing not-found check handles it with no code change. Member 3 may use `unknown_terms` to word the reply ("the approved documentation does not mention gRPC").


## 5. Member 4 chat integration (implemented)

- `ChatService.respond(user_message, session)` validates input, makes a follow-up query
  standalone, calls `Retriever.search(query)`, then calls `answer_from_docs(result)`.
- Follow-up rewriting uses the previous standalone retrieval query, not the full quoted
  assistant answer. This avoids injecting large passages into the lexical grounding guard.
- `ConversationSession` stores user/assistant turns and the last standalone query.
  Session storage is in-memory and process-local for Phase I.
- The CLI supports `/help`, `/history`, `/reset`, and `/quit`.
- `AnswerGenerationError` and retrieval runtime failures are converted into controlled
  user-facing messages. Raw backend details are not shown to the user.
- Member 3's current `answer_from_docs()` returns selected verbatim excerpts plus source
  citations. The chat layer preserves that contract and does not fabricate a summary.
