# Contributions — Group 105 (P43: Technical Documentation Search Assistant)

Project number computation:
`((5239 + 5467 + 5883 + 5403) mod 50) + 1 = (21,992 mod 50) + 1 = 42 + 1 = 43` (P43 — Technical Documentation Search Assistant).

| Member | Name | Reg. No. | Responsibility | Source files | Tests / artifacts | Commit IDs | Video timestamp |
|---|---|---|---|---|---|---|---|
| 1 | Danish | 2025AA05467 | Collect, clean, chunk docs | `src/ingestion/` (`sources.py`, `fetch_docs.py`, `cleaner.py`, `chunker.py`, `pipeline.py`), `data/raw/`, `data/processed/chunks.jsonl`, `docs/approved_sources.md` | `tests/test_ingestion.py` (8/8 passing); `data/processed/chunks.jsonl` (468 chunks, 21 docs) | `341f942` (PR #1), `9ba2ecb` | [mm:ss–mm:ss] |
| 2 | Kareke Buvika | 2025AA05883 | Embeddings, FAISS index, retrieval, grounding guard, schema & config | `src/retrieval/` (`embedder.py`, `index.py`, `retriever.py`, `grounding.py`), `src/common/` (`schema.py`, `config.py`), `scripts/build_index.py`, `scripts/search_cli.py`, `scripts/eval_retrieval.py`, `scripts/eval_grounding.py`, `docs/interface_contract.md` | `tests/test_retrieval.py` (34 tests), `tests/test_config_and_model.py` (5 tests); `eval/retrieval_queries.json`; `evidence/retrieval/eval_*.md`, `grounding_*.md` | `122c414`, `fb09aa4` (+ current audit sync) | [mm:ss–mm:ss] |
| 3 | Anant Jalota | 2025AA05403 | RAG prompt, citations, not-found rule, LLM client | `src/rag/model.py`, `src/rag/answer.py`, `scripts/ask_once.py` | `tests/test_rag_answer.py` (6/6 passing) | `e8ea95d`, `ca5721e`, `47844fe`, `81ce091` | [mm:ss–mm:ss] |
| 4 | Smita | 2025AB05239 | Chat loop, multi-turn context, errors, end-to-end tests | `src/chat/session.py`, `src/chat/chat_service.py`, `src/chat/errors.py`, `src/chat/cli.py` | `tests/test_chat.py`, `tests/test_e2e.py`, `evidence/usecases.txt` | `9b5f71c` (+ current audit sync) | [mm:ss–mm:ss] |

---

### Member 1 (Danish) — Cross-Module Review & AI-Use Declaration
- **Cross-module review:** Reviewed Member 3's RAG PR #3 (`src/rag/answer.py`, `tests/test_rag_answer.py`): https://github.com/2025aa05883-buvika-k/group_105_p43_docsearch/pull/3#pullrequestreview-6240761457
  *Findings:* Identified contract mismatch between `answer_from_docs()` (`passage_id`-only) and `tests/test_rag_answer.py` (`passage_id` + `quote`), suggested stripping markdown code fences before `json.loads()` for local models (`qwen2.5:7b`), and flagged the `tothe` typo in `SYSTEM_PROMPT`.
- **AI-use declaration:**
  - **Tool:** Antigravity (Google DeepMind AI coding assistant)
  - **Purpose:** Designing and implementing the document ingestion/chunking pipeline, test suite, and source registry for P43.
  - **Parts assisted:** `src/ingestion/*`, `tests/test_ingestion.py`, `docs/approved_sources.md`, and cross-module review notes.
  - **What I changed, tested, and verified:** Aligned `chunker.py` (`build_chunks`) and `pipeline.py` with `src/common/schema.py` (`Chunk`, `save_chunks`, `load_chunks`), resolved MkDocs admonition indentation and heading-only section bugs on the downloaded docs, executed `python -m src.ingestion.fetch_docs` (21/21 docs), `python -m src.ingestion.pipeline` (468 chunks), and `python -m unittest tests/test_ingestion.py -v` (8/8 passing), and manually reviewed PR #3 on GitHub.

### Member 2 (Kareke Buvika) — Implementation, Debugging, Cross-Module Review & AI-Use Declaration
- **Owned implementation & integration:**
  - Defined the shared data contract (`src/common/schema.py`) and central environment/provider configuration (`src/common/config.py`, `.env.example`, supporting both local Ollama and API-based providers).
  - Implemented the retrieval subsystem (`src/retrieval/embedder.py`, `src/retrieval/index.py`, `src/retrieval/retriever.py`, `src/retrieval/grounding.py`) using L2-normalized embeddings (`all-MiniLM-L6-v2`), FAISS `IndexFlatIP`, SHA-256 index fingerprinting, and a deterministic `HashingEmbedder` for offline tests.
  - Built evaluation and CLI tooling (`scripts/build_index.py`, `scripts/search_cli.py`, `scripts/eval_retrieval.py`, `scripts/eval_grounding.py`) and the 40-query evaluation benchmark (`eval/retrieval_queries.json`).
  - Integrated and synchronized the cross-module pipeline (`docs/interface_contract.md`), repaired missing chat session/error modules and `cli.py` stderr diagnostic bug during final audit, and added `tests/test_config_and_model.py` and `tests/test_e2e.py`.
- **Technical challenges & bugs resolved:**
  1. *gRPC/FastAPI false positive in dense retrieval (`src/retrieval/grounding.py`, `retriever.py`):* Shared product tokens (`FastAPI`) pushed irrelevant chunks above `MIN_SCORE=0.40` on `"Why do we use gRPC over FastAPI in microservices?"`. Implemented the 3,342-term lexical grounding guard (`max_unknown_ratio=0.5`), catching 7/12 out-of-scope queries with 0/28 in-scope false rejects.
  2. *Broken LLM configuration contract (`src/common/config.py`, `src/rag/model.py`):* `model.py` read `config.LLM_BASE_URL`, `config.LLM_MODEL`, and `config.LLM_API_KEY`, which were undefined in `config.py` (raising `AttributeError`). Added provider-aware `resolve_llm_config()` and `validate_llm_config()` supporting both local Ollama and API-based providers (`groq`, `openai`, `openrouter`, `custom`) with URL and API-key validation.
  3. *Missing chat session & error modules (`src/chat/session.py`, `src/chat/errors.py`):* Restored `ConversationSession`, `SessionStore`, and `ChatInputError` required by `chat_service.py`, `cli.py`, and `tests/test_chat.py`.
  4. *CLI exception-handler crash (`src/chat/cli.py`):* Fixed `say(..., file=sys.stderr)` (`TypeError`, as `say()` only takes `text: str`) to `print(..., file=sys.stderr)`.
  5. *Eager `faiss` import coupling & duplicate passage IDs (`src/retrieval/index.py`, `src/rag/answer.py`):* Lazy-loaded `faiss` via `_require_faiss()` and moved `RetrievalResult` under `TYPE_CHECKING` so offline RAG/grounding checks run without `faiss-cpu`; deduplicated repeated `passage_id`s in `answer_from_docs()`.
  6. *Missing end-to-end & config tests (`tests/test_e2e.py`, `tests/test_config_and_model.py`):* Authored the missing E2E suite referenced in `README.md` and added provider/validation unit tests.
- **Experimental artifact:** Model and heading-prefix comparison (`all-MiniLM-L6-v2` vs `BAAI/bge-small-en-v1.5`) and threshold calibration sweep in `evidence/retrieval/eval_20261207_011550.md` and `grounding_20261207_014301.md`.
- **Cross-module review:** Reviewed Member 1's ingestion output (`data/processed/chunks.jsonl`, `src/ingestion/`) and Member 4's chat integration (`src/chat/cli.py`, `src/chat/chat_service.py`) against `docs/interface_contract.md`, verifying schema compliance (468 chunks), fixing the missing `session.py`/`errors.py` and `cli.py` `say(..., file=sys.stderr)` bug, and adding end-to-end integration tests.
- **AI-use declaration:**
  - **Tools:** Claude (Anthropic) and Gemini (Google)
  - **Purpose:** Learning FAISS/embedding design trade-offs, scaffolding initial retrieval/evaluation scripts, and auditing repository-wide integration, LLM provider configuration, and report synchronization.
  - **Parts assisted:** `src/retrieval/*`, `src/common/*`, `scripts/*`, `tests/test_retrieval.py`, `tests/test_config_and_model.py`, `tests/test_e2e.py`, and report synchronization.
  - **What I changed, tested, and verified:** Ran `eval_retrieval.py` across 40 queries and two models, calibrated `MIN_SCORE=0.40` and `MAX_UNKNOWN_RATIO=0.5`, executed `eval_grounding.py` (0/28 false rejects, 7/12 out-of-scope caught), and verified offline `unittest` suites (19/19 passing).

### Member 3 (Anant Jalota) — Cross-Module Review & AI-Use Declaration
- **Cross-module review:** Reviewed Member 2's retrieval (`src/retrieval/`): https://github.com/2025aa05883-buvika-k/group_105_p43_docsearch
  *Findings:* Reported a false positive case (`"Why do we use gRPC over FastAPI in microservices?"`) which was not expected to generate a confident response. Member 2 implemented the lexical grounding guard in `task2_fixes` (`src/retrieval/grounding.py`).
- **AI-use declaration:**
  - **Tool:** ChatGPT/Codex (OpenAI)
  - **Purpose:** Learning and designing test scripts, system prompt structure, and citation extraction.
  - **Parts assisted:** `src/rag/model.py`, `src/rag/answer.py`, `tests/test_rag_answer.py`.
  - **What I changed, tested, and verified:** Refined `SYSTEM_PROMPT` and JSON passage-ID validation in `src/rag/answer.py`, restructured `tests/test_rag_answer.py` (6/6 passing), and verified grounded citations and fail-closed fallback behavior.

### Member 4 (Smita) — Implementation Record & AI-Use Declaration
- **Owned implementation:** `src/chat/session.py` (in-memory sessions and history), `src/chat/chat_service.py` (input validation, follow-up contextualization, retrieval/RAG orchestration, controlled service failures), `src/chat/errors.py`, and `src/chat/cli.py` (interactive commands, `--script`, `--log`).
- **Tests & artifacts:** `tests/test_chat.py`, `tests/test_e2e.py`, `evidence/usecases.txt`.
- **Cross-module review:** [Add PR/comment URL and concrete review findings after verifying].
- **AI-use declaration:**
  - **Tools:** ChatGPT (OpenAI) and Claude (Anthropic)
  - **Purpose:** Understanding the interface contract, drafting chat/session orchestration and tests, and reviewing follow-up context handling and CLI `--script`/`--log` flags.
  - **Parts assisted:** `src/chat/*`, `tests/test_chat.py`, `docs/member4_implementation.md`.
  - **What I changed, tested, and verified:** [Smita to record after running local `pytest` and live `cli.py --script evidence/usecases.txt` verification].
