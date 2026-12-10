# Contributions (fill with REAL commit IDs and video timestamps — never invent them)

Project: **P43 – Technical Documentation Search Assistant**
Project number: ((5239 + 5467 + 5883 + 5403) mod 50) + 1 = (21,992 mod 50) + 1 = 42 + 1 = **43**

| Member | Name | Reg. No. | Responsibility | Source files | Tests / artifact | Commit IDs | Video timestamp |
|---|---|---|---|---|---|---|---|
| 1 | Danish | 2025AA05467 | Collect, clean, chunk docs | `src/ingestion/` (`sources.py`, `fetch_docs.py`, `cleaner.py`, `chunker.py`, `pipeline.py`), `data/raw/`, `data/processed/chunks.jsonl`, `docs/approved_sources.md` | `tests/test_ingestion.py` (8/8 passing); `data/processed/chunks.jsonl` (468 chunks, 21 docs) | `341f942` (PR #1) | 00:00–04:18 |
| 2 | Buvika (KAREKE BUVIKA) | 2025AA05883 | Embeddings, FAISS index, retrieval, not-found threshold | `src/retrieval/` (incl. `grounding.py`), `scripts/build_index.py`, `scripts/search_cli.py`, `scripts/eval_retrieval.py`, `scripts/eval_grounding.py` | `tests/test_retrieval.py`; `eval/retrieval_queries.json`; `evidence/retrieval/eval_*.md`, `grounding_*.md` | [ ] | 04:18–09:02 |
| 3 | Anant Jalota | 2025AA05403 | RAG prompt, citations, grounded answer | `src/rag/model.py`, `src/rag/answer.py`, `scripts/ask_once.py` | `tests/test_rag_answer.py` | `cfffe8d` | 09:02–13:07 |
| 4 | Smita | 2025AB05239 | Chat loop, multi-turn context, errors, end-to-end tests, submission | `src/chat/session.py`, `src/chat/chat_service.py`, `src/chat/errors.py`, `src/chat/cli.py` | `tests/test_chat.py`, `tests/test_e2e.py`, real conversation transcripts (to be captured) | [add actual commit] | 13:07–19:44 |

Each member also needs: one cross-module review (who reviewed whose code, link to PR/comments) and an individual AI-use declaration.

---

### Member 1 (Danish) — Cross-Module Review & AI-Use Declaration

- **Cross-module review:** Reviewed Member 3's RAG PR #3 (`src/rag/answer.py`, `tests/test_rag_answer.py`): https://github.com/2025aa05883-buvika-k/group_105_p43_docsearch/pull/3#pullrequestreview-6240761457  
  *Findings:* Identified contract mismatch between `answer_from_docs()` (`passage_id`-only) and `tests/test_rag_answer.py` (`passage_id` + `quote`), suggested stripping markdown code fences before `json.loads()` for local models (`qwen2.5:7b`), and flagged the `tothe` typo in `SYSTEM_PROMPT`.
- **AI-use declaration:**
  - **Tool:** Antigravity (coding assistant)
  - **Purpose:** Boilerplate scaffolding and debugging help for Markdown regex cleaning, unit test edge cases, and report formatting.
  - **Parts assisted:** Initial drafts of helper functions in `src/ingestion/cleaner.py`, `src/ingestion/chunker.py`, and `tests/test_ingestion.py`, plus formatting `docs/approved_sources.md`.
  - **What I did, tested, and verified myself:** Selected the 5 Python libraries and 21 official documentation pages, adapted `chunker.py` (`build_chunks`) and `pipeline.py` to match our team's `src/common/schema.py` contract, resolved Windows SSL (`certifi`), MkDocs note-indentation, and heading-only section bugs, ran `fetch_docs` (21/21), `pipeline` (468 chunks), and `tests/test_ingestion.py` (8/8 passing) locally, and reviewed PR #3 on GitHub.

### Member 3 (Anant Jalota) - Cross module Review and AI use declaration.
- **Cross-module review:** Reviewed Member 2's retrieval (`src/retrieval.py`): https://github.com/2025aa05883-buvika-k/group_105_p43_docsearch
  *Findings:* Reported a false positive case ("Why do we use gRPC over FastAPI in microservices?") which was not expected to have response generated or the confident flag as True. Member 2 identified and performed the fix (also covered in demo) - PR request 2 https://github.com/2025aa05883-buvika-k/group_105_p43_docsearch/tree/task2_fixes where the grounding guard was added which would make the responses from LLM be based off the confident chunks.

- **AI-use declaration**
  - **Tool:** ChatGPT/Codex (OpenAI)
  - **Purpose:** Learning and Designing: test script and model setup, defining system prompt and ideas to resolve the false positive cases and citation capturing.
  - **Parts assisted:** src/rag/model.py, tests/test_rag_answer.py, src/rag/answer.py - took the structure of code of the test script, inspiration to come up with an apt System prompt, fetch citation location and url.
  - **What I changed, tested, and verified:** I refined the system prompt to resolve technical challenge including the output format in src/answer.py.
Based on this, I added restructured the test cases script and updated the output format in tests/test_rag_answer.py.


### Member 4 (Smita) — implementation record (complete after local verification)

- **Owned implementation:** `src/chat/session.py` (in-memory sessions and history),
  `src/chat/chat_service.py` (input validation, follow-up contextualization, retrieval/RAG
  orchestration, citation-preserving output and controlled service failures),
  `src/chat/errors.py`, and `src/chat/cli.py` (interactive commands).
- **Tests added:** `tests/test_chat.py` and `tests/test_e2e.py`.
- **Cross-module review to record:** review one of Member 2/3's modules or tests and add
  the actual PR/comment URL and concrete findings here.
- **AI-use declaration:** ChatGPT was used to assist with understanding the existing
  interface contract, drafting the Member 4 chat/session implementation and tests, and
  reviewing integration/error-handling choices. The member must adapt, understand, run,
  and verify the code in the team's environment, then describe the actual changes and
  test outcomes here before submission.
