# P43 — Technical Documentation Search Assistant
Conversational AI (S1-26_AIMLCZG521) · Assignment 1, Phase I · Group 105

A RAG conversational assistant that answers developer troubleshooting questions **only** from approved technical documentation, cites its sources (`[source — section] URL`), and replies `"not found in the approved documentation"` instead of guessing.

- **Core workflow (L1–L3):** Input validation, multi-turn session history, follow-up query contextualization, and controlled error handling.
- **Selected Phase I capabilities:** **L6** (local semantic retrieval with FAISS + lexical grounding guard) and **L7–L8** (grounded RAG with strict JSON passage-ID selection and citation rendering).

## Architecture (high level)
```
User input -> ChatService (validate -> follow-up rewrite using last standalone topic)
           -> Retriever (embed -> FAISS IndexFlatIP cosine search -> MIN_SCORE + grounding guard)
           -> Grounded RAG (LLM selects passage_id(s) -> verbatim excerpt + [source — section] URL)
           -> Validated reply or "not found in the approved documentation"
```
Details: `docs/interface_contract.md`.

## Prerequisites
- Python 3.10 or newer
- Internet once to download the embedding model (`sentence-transformers/all-MiniLM-L6-v2`, ~91 MB)
- An LLM backend (either local or API-based):
  - **Option A — Local Ollama (default):** Install [Ollama](https://ollama.com), start the service, and pull a model (e.g., `ollama pull qwen2.5:7b`).
  - **Option B — API-based OpenAI-compatible provider:** An API key for `groq`, `openai`, `openrouter`, or a `custom` OpenAI-compatible endpoint.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```
Edit `.env` to select your LLM provider (never commit `.env`):
- For **Ollama (default):** keep `LLM_PROVIDER=ollama`, `LLM_BASE_URL=http://127.0.0.1:11434/v1`, `LLM_MODEL=qwen2.5:7b`, `LLM_API_KEY=ollama`.
- For **API providers** (e.g. Groq or OpenAI): set `LLM_PROVIDER=groq` (or `openai`, `openrouter`, `custom`), `LLM_MODEL=...`, and `LLM_API_KEY=...` (or `GROQ_API_KEY` / `OPENAI_API_KEY` / `OPENROUTER_API_KEY`).

## Run Commands

### 1. Ingestion (optional — `data/processed/chunks.jsonl` is already included)
```bash
python -m src.ingestion.fetch_docs
python -m src.ingestion.pipeline
```

### 2. Build FAISS Index
```bash
python -m scripts.build_index --sample   # synthetic dev corpus (14 chunks)
python -m scripts.build_index            # real corpus (468 chunks -> data/index/)
```

### 3. Retrieval & Grounding Evaluation
```bash
python -m scripts.search_cli "How do I fix CORS errors in FastAPI?"
python -m scripts.eval_grounding
python -m scripts.eval_retrieval --queries eval/retrieval_queries.json \
    --models sentence-transformers/all-MiniLM-L6-v2 BAAI/bge-small-en-v1.5 --compare-section
```

### 4. Conversational Application (End-to-End)
```bash
python -m src.chat.cli
```
Scripted run with transcript logging (for reproducible evidence):
```bash
python -m src.chat.cli --script evidence/usecases.txt --log evidence/transcripts/usecases_run.log
```
Single-turn debug helper:
```bash
python -m scripts.ask_once
```
Chat commands: `/help`, `/history`, `/reset`, `/quit`.

## Testing
Run the full offline test suite (uses `HashingEmbedder` and mocked LLM responses — no model download or API key needed):
```bash
pytest -q
```
Run individual suites:
```bash
python -m unittest tests/test_ingestion.py tests/test_rag_answer.py tests/test_config_and_model.py -v
pytest -q tests/test_retrieval.py
pytest -q tests/test_chat.py tests/test_e2e.py
```

## Expected Input and Output
- **Input:** Plain-English technical troubleshooting question (1–1000 characters).
- **Output:** One or more verbatim documentation excerpts, each followed by `[source — section] URL`, or `not found in the approved documentation`.

## Repository Layout
| Path | Owner | Purpose |
|---|---|---|
| `src/common/` | Shared (Member 2 lead) | `config.py` (env + LLM provider config), `schema.py` (`Chunk` contract) |
| `src/ingestion/` | Member 1 | Collect, clean, and chunk 21 approved Markdown docs |
| `src/retrieval/`, `scripts/` | Member 2 | Embeddings, FAISS `IndexFlatIP`, lexical grounding guard, CLI & eval scripts |
| `src/rag/` | Member 3 | Provider-agnostic LLM client (`model.py`), grounded prompt & citation check (`answer.py`) |
| `src/chat/` | Member 4 | `session.py`, `errors.py`, `chat_service.py`, `cli.py` |
| `tests/` | All | `test_ingestion.py`, `test_retrieval.py`, `test_rag_answer.py`, `test_config_and_model.py`, `test_chat.py`, `test_e2e.py` |
| `docs/`, `eval/`, `evidence/`, `report/` | All | Design contracts, evaluation queries, real logs, Phase I PDF report |

## Limitations
- Answers are verbatim documentation excerpts rather than paraphrased summaries.
- Follow-up detection is rule-based: very short queries (<= 3 words) are treated as follow-ups, and `"What about <unknown product>?"` can inherit known words from the prior turn.
- The default cosine threshold (`MIN_SCORE=0.40`) is calibrated for `all-MiniLM-L6-v2` and must be recalibrated if the embedding model changes.
- Some FastAPI code examples in upstream docs are external file references and are not expanded inline.
- English only; conversation history is in-memory per process.

## Team Ownership
See `CONTRIBUTIONS.md`.


## Run — conversational application (Member 4)

Build the real FAISS index first (the embedding model downloads on first use):

```bash
python -m scripts.build_index
python -m src.chat.cli
```

The chat commands are `/help`, `/history`, `/reset`, and `/quit`. Conversation history
is held in memory for the lifetime of the CLI process; `/reset` clears the current
session. Follow-up questions are made standalone by adding the previous standalone
retrieval query before calling `Retriever.search()`, as required by
`docs/interface_contract.md`.

The chat layer calls the existing `Retriever.search(query)` and
`answer_from_docs(retrieval_result)` interfaces. It does not duplicate retrieval
thresholds, FAISS logic, or the RAG prompt. The RAG module currently returns
verbatim supporting excerpts with citations rather than a separately composed
natural-language summary; the chat layer displays that output unchanged.

### Member 4 tests

```bash
pytest -q tests/test_chat.py tests/test_e2e.py
```

These tests use deterministic fakes for retrieval/model calls. They validate chat
orchestration, session isolation, follow-up query construction, citation display,
not-found handling, and controlled service failures. Also run the complete suite
and a real manual conversation after installing dependencies and configuring `.env`.
