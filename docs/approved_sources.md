# Approved documentation sources (Member 1 fills this in)

| # | Product / doc set | URL | Licence | Date fetched | Pages used | Chunks produced |
|---|---|---|---|---|---|---|
| 1 | FastAPI Official Docs (Errors, Debugging, Dependencies, CORS, Background Tasks, Deployment, Workers) | https://fastapi.tiangolo.com/ | MIT | 2026-12-05 | 7 | 92 |
| 2 | Pydantic v2 Official Docs (Validation Errors, Models, Validators) | https://docs.pydantic.dev/latest/ | MIT | 2026-12-05 | 3 | 206 |
| 3 | HTTPX Official Docs (Quickstart, Exceptions, Timeouts, Async) | https://www.python-httpx.org/ | BSD-3-Clause | 2026-12-05 | 4 | 42 |
| 4 | FAISS Official Docs & Wiki (README, Install, Getting Started, Indexes, Troubleshooting) | https://github.com/facebookresearch/faiss/wiki | MIT | 2026-12-05 | 5 | 91 |
| 5 | Uvicorn Official Docs (Deployment, Settings) | https://www.uvicorn.org/ | BSD-3-Clause | 2026-12-05 | 2 | 37 |
| **Total** | **5 approved open-source technical doc sets** | — | **MIT / BSD-3-Clause** | **2026-12-05** | **21** | **468** |

Only these sources may appear in answers. Do not include personal data, credentials, or confidential material.

---

## Per-Page Registry (21 Approved Pages)

| `source` | Library | Title | Type | Licence | Chunks | Canonical URL |
|---|---|---|---|---|---:|---|
| `fastapi_handling_errors.md` | FastAPI | FastAPI — Handling Errors | `troubleshooting` | MIT | 13 | https://fastapi.tiangolo.com/tutorial/handling-errors/ |
| `fastapi_debugging.md` | FastAPI | FastAPI — Debugging | `troubleshooting` | MIT | 5 | https://fastapi.tiangolo.com/tutorial/debugging/ |
| `fastapi_dependencies.md` | FastAPI | FastAPI — Dependencies | `manual` | MIT | 15 | https://fastapi.tiangolo.com/tutorial/dependencies/ |
| `fastapi_cors.md` | FastAPI | FastAPI — CORS (Cross-Origin Resource Sharing) | `troubleshooting` | MIT | 10 | https://fastapi.tiangolo.com/tutorial/cors/ |
| `fastapi_background_tasks.md` | FastAPI | FastAPI — Background Tasks | `api_reference` | MIT | 8 | https://fastapi.tiangolo.com/tutorial/background-tasks/ |
| `fastapi_deployment_concepts.md` | FastAPI | FastAPI — Deployment Concepts | `manual` | MIT | 31 | https://fastapi.tiangolo.com/deployment/concepts/ |
| `fastapi_server_workers.md` | FastAPI | FastAPI — Server Workers (Uvicorn / Gunicorn) | `troubleshooting` | MIT | 10 | https://fastapi.tiangolo.com/deployment/server-workers/ |
| `pydantic_validation_errors.md` | Pydantic | Pydantic — Validation Errors | `troubleshooting` | MIT | 112 | https://docs.pydantic.dev/latest/errors/validation_errors/ |
| `pydantic_models.md` | Pydantic | Pydantic — Models | `api_reference` | MIT | 64 | https://docs.pydantic.dev/latest/concepts/models/ |
| `pydantic_validators.md` | Pydantic | Pydantic — Validators | `api_reference` | MIT | 30 | https://docs.pydantic.dev/latest/concepts/validators/ |
| `httpx_quickstart.md` | HTTPX | HTTPX — Quickstart | `manual` | BSD-3-Clause | 20 | https://www.python-httpx.org/quickstart/ |
| `httpx_exceptions.md` | HTTPX | HTTPX — Exceptions | `troubleshooting` | BSD-3-Clause | 3 | https://www.python-httpx.org/exceptions/ |
| `httpx_timeouts.md` | HTTPX | HTTPX — Timeouts | `troubleshooting` | BSD-3-Clause | 5 | https://www.python-httpx.org/advanced/timeouts/ |
| `httpx_async.md` | HTTPX | HTTPX — Async Support | `manual` | BSD-3-Clause | 14 | https://www.python-httpx.org/async/ |
| `faiss_readme.md` | FAISS | FAISS — Overview and Documentation | `manual` | MIT | 10 | https://github.com/facebookresearch/faiss/blob/main/README.md |
| `faiss_install.md` | FAISS | FAISS — Installation Guide | `troubleshooting` | MIT | 32 | https://github.com/facebookresearch/faiss/blob/main/INSTALL.md |
| `faiss_wiki_getting_started.md` | FAISS | FAISS Wiki — Getting Started | `manual` | MIT | 15 | https://github.com/facebookresearch/faiss/wiki/Getting-started |
| `faiss_wiki_indexes.md` | FAISS | FAISS Wiki — Faiss Indexes | `api_reference` | MIT | 19 | https://github.com/facebookresearch/faiss/wiki/Faiss-indexes |
| `faiss_wiki_troubleshooting.md` | FAISS | FAISS Wiki — Troubleshooting | `troubleshooting` | MIT | 15 | https://github.com/facebookresearch/faiss/wiki/Troubleshooting |
| `uvicorn_deployment.md` | Uvicorn | Uvicorn — Deployment | `troubleshooting` | BSD-3-Clause | 20 | https://www.uvicorn.org/deployment/ |
| `uvicorn_settings.md` | Uvicorn | Uvicorn — Settings | `api_reference` | BSD-3-Clause | 17 | https://www.uvicorn.org/settings/ |

---

## Out-of-Scope / Excluded Sources
- Third-party blog posts, StackOverflow answers, or unvetted forum threads.
- Proprietary/internal docs, personal data, API keys, or `.env` secrets.
- Live web scraping at query time (Phase I answers strictly from `data/processed/chunks.jsonl`).

## Reproducing `data/processed/chunks.jsonl`
```bash
python -m src.ingestion.fetch_docs      # fetches raw markdown into data/raw/
python -m src.ingestion.pipeline        # cleans, chunks, validates, writes data/processed/chunks.jsonl
pytest -q tests/test_ingestion.py       # verifies cleaner, chunker, and chunks.jsonl contract
```
