# P43 — Technical Documentation Search Assistant
Conversational AI (S1-26_AIMLCZG521) · Assignment 1, Phase I

A RAG chatbot that answers troubleshooting questions **only** from approved technical documentation,
cites its sources, and replies "not found" instead of guessing.
Capabilities: **L6** (semantic retrieval) and **L7–L8** (grounded RAG), on top of L1–L3 (conversation workflow).

## Architecture (high level)
```
user question → chat loop (history, follow-up rewrite) → Retriever (embed → FAISS cosine search → threshold)
              → RAG answer (prompt only with retrieved chunks, cite sources) → validated reply / "not found"
```
Details: `docs/interface_contract.md`.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit values; never commit .env
```
The embedding model (~90 MB) downloads automatically on first run (internet needed once).

## Run — retrieval layer (Member 2)
```bash
python -m scripts.build_index --sample                 # build index from the synthetic dev corpus
python -m scripts.build_index                          # build from data/processed/chunks.jsonl (real corpus)
python -m scripts.search_cli "How do I fix CORS errors in FastAPI?"
python -m scripts.eval_grounding                       # offline check of the lexical grounding guard
python -m scripts.eval_retrieval --queries eval/retrieval_queries.json \
    --models sentence-transformers/all-MiniLM-L6-v2 BAAI/bge-small-en-v1.5 --compare-section
pytest -q                                              # unit tests (offline)
```

## Repository layout
| Path | Owner | Purpose |
|---|---|---|
| `src/ingestion/` | Member 1 | collect, clean, chunk docs |
| `src/retrieval/`, `scripts/` | Member 2 | embeddings, FAISS index, retrieval, evaluation |
| `src/rag/` | Member 3 | prompt, citations, not-found rule |
| `src/chat/` | Member 4 | chat loop, multi-turn context, error handling |
| `tests/`, `evidence/`, `docs/` | all | tests, real run outputs, design docs |

## Limitations
_To be completed from real test results (D4)._

## Team ownership
See `CONTRIBUTIONS.md`.
