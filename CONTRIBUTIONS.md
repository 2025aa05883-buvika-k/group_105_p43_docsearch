# Contributions — Group 105 (P43: Technical Documentation Search Assistant)

Project: **P43 – Technical Documentation Search Assistant**
Project number: `((5239 + 5467 + 5883 + 5403) mod 50) + 1 = (21,992 mod 50) + 1 = 42 + 1 = 43`

| Member | Name | Reg. No. | Responsibility | Source files | Tests / artifact | Commit IDs | Video timestamp |
|---|---|---|---|---|---|---|---|
| 1 | Danish | 2025AA05467 | Collect, clean, chunk docs | `src/ingestion/` (`sources.py`, `fetch_docs.py`, `cleaner.py`, `chunker.py`, `pipeline.py`), `data/raw/`, `data/processed/chunks.jsonl`, `docs/approved_sources.md` | `tests/test_ingestion.py` (8 tests); `data/processed/chunks.jsonl` (468 chunks, 21 docs) | `341f942`, `9ba2ecb`, `868d474` | `00:00–04:18` |
| 2 | Buvika (KAREKE BUVIKA) | 2025AA05883 | Embeddings, FAISS index, retrieval, grounding guard, schema & LLM config, PR merges & audit | `src/retrieval/` (`embedder.py`, `index.py`, `retriever.py`, `grounding.py`), `src/common/` (`schema.py`, `config.py`), `scripts/build_index.py`, `search_cli.py`, `eval_retrieval.py`, `eval_grounding.py`, `docs/interface_contract.md` | `tests/test_retrieval.py` (41 tests), `tests/test_config_and_model.py` (5 tests), `tests/test_e2e.py` (6 real-pipeline E2E tests); `eval/retrieval_queries.json`; `evidence/retrieval/` | `122c414`, `067189c`, `afb7e5b`, `de4211f` (PR #1), `fb09aa4`, `639489b` (PR #2), `cfffe8d` (PR #3), `33276ce` (PR #4) | `04:18–09:02` |
| 3 | Anant Jalota | 2025AA05403 | RAG prompt, citations, grounded answer | `src/rag/model.py`, `src/rag/answer.py`, `scripts/ask_once.py` | `tests/test_rag_answer.py` (5 tests, 6 subtests) | `e8ea95d`, `ca5721e`, `47844fe`, `81ce091`, `d39f704` | `09:02–13:07` |
| 4 | Smita | 2025AB05239 | Chat loop, multi-turn context, errors, chat & orchestration tests | `src/chat/session.py`, `src/chat/chat_service.py`, `src/chat/errors.py`, `src/chat/cli.py` | `tests/test_chat.py` (15 tests), `tests/test_e2e.py` (`FakeRetriever` orchestration test), `evidence/usecases.txt` | `9b5f71c`, `26ebcce` | `13:07–19:44` |

---

### Member 1 (Danish) — Cross-Module Review & AI-Use Declaration

- **Cross-module review:** Reviewed Member 3's RAG PR #3 (`src/rag/answer.py`, `tests/test_rag_answer.py`): https://github.com/2025aa05883-buvika-k/group_105_p43_docsearch/pull/3#pullrequestreview-6240761457  
  *Findings:* Identified contract mismatch between `answer_from_docs()` (`passage_id`-only) and `tests/test_rag_answer.py` (`passage_id` + `quote`), suggested stripping markdown code fences before `json.loads()` for local models (`qwen2.5:7b`), and flagged the `tothe` typo in `SYSTEM_PROMPT`.
- **AI-use declaration:**
  - **Tool:** Antigravity (coding assistant)
  - **Purpose:** Boilerplate scaffolding and debugging help for Markdown regex cleaning, unit test edge cases, and report formatting.
  - **Parts assisted:** Initial drafts of helper functions in `src/ingestion/cleaner.py`, `src/ingestion/chunker.py`, and `tests/test_ingestion.py`, plus formatting `docs/approved_sources.md`.
  - **What I did, tested, and verified myself:** Selected the 5 Python libraries and 21 official documentation pages, adapted `chunker.py` (`build_chunks`) and `pipeline.py` to match our team's `src/common/schema.py` contract, resolved Windows SSL (`certifi`), MkDocs note-indentation, and heading-only section bugs, ran `fetch_docs` (21/21), `pipeline` (468 chunks), and `tests/test_ingestion.py` (8/8 passing) locally, and reviewed PR #3 on GitHub.

### Member 2 (Kareke Buvika) — Implementation, Debugging, Cross-Module Review & AI-Use Declaration

- **Owned implementation & integration:**
  - Defined the shared data contract (`src/common/schema.py`) and central environment/provider configuration (`src/common/config.py`, `.env.example`, supporting both local Ollama and API-based OpenAI-compatible providers).
  - Implemented the retrieval subsystem (`src/retrieval/embedder.py`, `src/retrieval/index.py`, `src/retrieval/retriever.py`, `src/retrieval/grounding.py`) using L2-normalized embeddings (`all-MiniLM-L6-v2`), FAISS `IndexFlatIP`, SHA-256 index fingerprinting, and a deterministic `HashingEmbedder` for offline tests.
  - Built evaluation and CLI tooling (`scripts/build_index.py`, `scripts/search_cli.py`, `scripts/eval_retrieval.py`, `scripts/eval_grounding.py`) and the 40-query evaluation benchmark (`eval/retrieval_queries.json`).
  - Integrated and synchronized the cross-module pipeline (`docs/interface_contract.md`), reviewed and merged team PRs (`#1`, `#2`, `#3`, `#4`), authored `tests/test_retrieval.py` (41 tests), `tests/test_config_and_model.py` (5 tests), and the 6 real-pipeline E2E tests in `tests/test_e2e.py`, and updated `README.md` and `report/Group_105_A1_PhaseI_Report.{docx,pdf}`.
- **Technical challenges & bugs resolved:**
  1. *gRPC/FastAPI false positive in dense retrieval (`src/retrieval/grounding.py`, `retriever.py`):* Shared product tokens (`FastAPI`) pushed irrelevant chunks above `MIN_SCORE=0.40` on `"Why do we use gRPC over FastAPI in microservices?"`. Implemented the 3,342-term lexical grounding guard (`max_unknown_ratio=0.5`), catching 7/12 out-of-scope queries with 0/28 in-scope false rejects.
  2. *Broken LLM configuration contract (`src/common/config.py`, `src/rag/model.py`, `scripts/ask_once.py`):* `model.py` read `config.LLM_BASE_URL`, `config.LLM_MODEL`, and `config.LLM_API_KEY`, which were undefined in `config.py` (raising `AttributeError`). Added provider-aware `resolve_llm_config()` and `validate_llm_config()` supporting both local Ollama and API-based providers (`groq`, `openai`, `openrouter`, `custom`) with URL and API-key validation.
  3. *CLI integration & script flags (`src/chat/cli.py`):* Fixed `say(..., file=sys.stderr)` (`TypeError`, as `say()` only takes `text: str`) to `print(..., file=sys.stderr)` and integrated `--script` and `--log` flags for reproducible transcript capture.
  4. *Eager `faiss` import coupling & duplicate passage IDs (`src/retrieval/index.py`, `src/rag/answer.py`):* Lazy-loaded `faiss` via `_require_faiss()` and moved `RetrievalResult` under `TYPE_CHECKING` so offline RAG/grounding checks run without `faiss-cpu`; deduplicated repeated `passage_id`s in `answer_from_docs()`.
  5. *Missing end-to-end & config tests (`tests/test_e2e.py`, `tests/test_config_and_model.py`):* Authored the 6 real-pipeline E2E tests (alongside Member 4's `FakeRetriever` test) and added provider/validation unit tests.
- **Experimental artifact:** Model and heading-prefix comparison (`all-MiniLM-L6-v2` vs `BAAI/bge-small-en-v1.5`) and threshold calibration sweep in `evidence/retrieval/eval_20261207_011550.md` and `grounding_20261207_014301.md`.
- **Cross-module review & PR merges:**
  - Reviewed and merged Member 1's ingestion PR #1 (`de4211f`, `src/ingestion/`, 468 chunks in `data/processed/chunks.jsonl`) and report/contributions PR #4 (`33276ce`) against `src/common/schema.py`.
  - Reviewed and merged Member 3's RAG PR #3 (`cfffe8d`, `src/rag/answer.py`, `src/rag/model.py`, `tests/test_rag_answer.py`), fixed the `config.py`/`model.py` contract mismatch and duplicate `passage_id` handling, and verified `answer_from_docs()` end-to-end.
  - Reviewed Member 4's chat integration (`src/chat/cli.py`, `src/chat/chat_service.py`, `tests/test_chat.py`) and the final integrated codebase against `docs/interface_contract.md`, fixing the `cli.py` `say(..., file=sys.stderr)` crash and merging `tests/test_e2e.py`.
- **AI-use declaration:**
  - **Tools:** Claude (Anthropic) and Gemini (Google)
  - **Purpose:** Learning FAISS/embedding design trade-offs, scaffolding initial retrieval/evaluation scripts, and auditing repository-wide integration, LLM provider configuration, and report synchronization.
  - **Parts assisted:** `src/retrieval/*`, `src/common/*`, `scripts/*`, `tests/test_retrieval.py`, `tests/test_config_and_model.py`, `tests/test_e2e.py`, and report synchronization.
  - **What I changed, tested, and verified:** Ran `eval_retrieval.py` across 40 queries and two models, calibrated `MIN_SCORE=0.40` and `MAX_UNKNOWN_RATIO=0.5`, executed `eval_grounding.py` (0/28 false rejects, 7/12 out-of-scope caught), and verified `81 passed, 9 subtests passed` in Prayogshala (`pytest -q`) + live CLI `usecases_run.log`.

### Member 3 (Anant Jalota) — Cross-Module Review & AI-Use Declaration

- **Cross-module review:** Reviewed Member 2's retrieval (`src/retrieval.py`): https://github.com/2025aa05883-buvika-k/group_105_p43_docsearch  
  *Findings:* Reported a false positive case ("Why do we use gRPC over FastAPI in microservices?") which was not expected to have response generated or the confident flag as True. Member 2 identified and performed the fix (also covered in demo) - PR request 2 https://github.com/2025aa05883-buvika-k/group_105_p43_docsearch/tree/task2_fixes where the grounding guard was added which would make the responses from LLM be based off the confident chunks.
- **AI-use declaration:**
  - **Tool:** ChatGPT/Codex (OpenAI)
  - **Purpose:** Learning and Designing: test script and model setup, defining system prompt and ideas to resolve the false positive cases and citation capturing.
  - **Parts assisted:** `src/rag/model.py`, `tests/test_rag_answer.py`, `src/rag/answer.py` - took the structure of code of the test script, inspiration to come up with an apt System prompt, fetch citation location and url.
  - **What I changed, tested, and verified:** I refined the system prompt to resolve technical challenge including the output format in `src/rag/answer.py`. Based on this, I added restructured the test cases script and updated the output format in `tests/test_rag_answer.py`.

### Member 4 (Smita) — Implementation Record, Cross-Module Review & AI-Use Declaration

- **Owned implementation:** `src/chat/session.py` (in-memory `ConversationSession` and `SessionStore`), `src/chat/chat_service.py` (input validation, follow-up contextualization, retrieval/RAG orchestration, citation-preserving output, and controlled service failures), `src/chat/errors.py` (`ChatError`, `ChatInputError`), and `src/chat/cli.py` (interactive `/help`, `/history`, `/reset`, `/quit` loop).
- **Tests added:** `tests/test_chat.py` (15 tests) and `FakeRetriever` orchestration test in `tests/test_e2e.py`.
- **Cross-module review:** Reviewed integration of Member 2's `Retriever.search()` and Member 3's `answer_from_docs()` against `docs/interface_contract.md` (`docs/member4_implementation.md`), verifying that follow-up rewriting uses `last_standalone_query` rather than quoted assistant passages to avoid polluting the lexical grounding guard.
- **AI-use declaration:**
  - **Tool:** ChatGPT (OpenAI)
  - **Purpose:** Understanding the existing interface contract, drafting the Member 4 chat/session implementation and tests, and reviewing integration/error-handling choices.
  - **Parts assisted:** `src/chat/session.py`, `src/chat/chat_service.py`, `src/chat/errors.py`, `src/chat/cli.py`, `tests/test_chat.py`, and `docs/member4_implementation.md`.
  - **What I changed, tested, and verified:** Adapted and verified the chat orchestration, input validation, and controlled `AnswerGenerationError`/retrieval-failure handling (`tests/test_chat.py`: 15/15 passing, `FakeRetriever` E2E test passing).
