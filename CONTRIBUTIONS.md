# Contributions (fill with REAL commit IDs and video timestamps — never invent them)

Project: **P43 – Technical Documentation Search Assistant**
Project number: ((5239 + 5467 + 5883 + 5403) mod 50) + 1 = (21,992 mod 50) + 1 = 42 + 1 = **43**

| Member | Name | Reg. No. | Responsibility | Source files | Tests / artifact | Commit IDs | Video timestamp |
|---|---|---|---|---|---|---|---|
| 1 | Danish | [ ] | Collect, clean, chunk docs | `src/ingestion/` | [ ] | [ ] | [ ] |
| 2 | Buvika (KAREKE BUVIKA) | 2025AA05883 | Embeddings, FAISS index, retrieval, not-found threshold | `src/retrieval/` (incl. `grounding.py`), `scripts/build_index.py`, `scripts/search_cli.py`, `scripts/eval_retrieval.py`, `scripts/eval_grounding.py` | `tests/test_retrieval.py`; `eval/retrieval_queries.json`; `evidence/retrieval/eval_*.md`, `grounding_*.md` | [ ] | [ ] |
| 3 | Anant (confirm) | [ ] | RAG prompt, citations, grounded answer | `src/rag/` | [ ] | [ ] | [ ] |
| 4 | Smita | [ ] | Chat loop, multi-turn context, errors, end-to-end tests, submission | `src/chat/` | [ ] | [ ] | [ ] |

Each member also needs: one cross-module review (who reviewed whose code, link to PR/comments) and an individual AI-use declaration.
