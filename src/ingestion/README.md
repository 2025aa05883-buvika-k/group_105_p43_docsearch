# src/ingestion  —  OWNER: Member 1 (Danish)

**Task:** collect the approved documentation, clean it, split it into chunks.

**Output (the contract):** `data/processed/chunks.jsonl`, one JSON object per line:

```json
{"chunk_id": "auth.md#002", "source": "authentication.md", "section": "Authentication > Troubleshooting 401 errors", "url": "https://...", "text": "cleaned passage text ..."}
```

Rules: `chunk_id` unique + stable, `text` non-empty. Use `src/common/schema.py` (`Chunk`, `save_chunks`, `load_chunks`) so the file is validated.
Suggested chunk size: ~150–300 words, split on headings first, small overlap; keep code snippets with their explanation.
Record every source (name, URL, licence, date fetched) in `docs/approved_sources.md`.

Replace the placeholder below with real code — this file is a stub, not an implementation.
