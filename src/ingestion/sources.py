"""Approved technical documentation source registry for P43.

Every document listed here is an official, publicly available open-source
manual or API/troubleshooting page. This registry is the single source of truth
for both ``src/ingestion/fetch_docs.py`` and ``docs/approved_sources.md``.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DocSource:
    """Metadata describing one approved documentation page."""

    doc_id: str
    source_name: str
    title: str
    doc_type: str
    canonical_url: str
    raw_url: str
    local_filename: str
    license: str
    version: str


APPROVED_SOURCES: tuple[DocSource, ...] = (
    # --- FastAPI (MIT) ---
    DocSource(
        doc_id="fastapi_handling_errors",
        source_name="FastAPI",
        title="FastAPI — Handling Errors",
        doc_type="troubleshooting",
        canonical_url="https://fastapi.tiangolo.com/tutorial/handling-errors/",
        raw_url="https://raw.githubusercontent.com/fastapi/fastapi/master/docs/en/docs/tutorial/handling-errors.md",
        local_filename="fastapi_handling_errors.md",
        license="MIT",
        version="0.115+",
    ),
    DocSource(
        doc_id="fastapi_debugging",
        source_name="FastAPI",
        title="FastAPI — Debugging",
        doc_type="troubleshooting",
        canonical_url="https://fastapi.tiangolo.com/tutorial/debugging/",
        raw_url="https://raw.githubusercontent.com/fastapi/fastapi/master/docs/en/docs/tutorial/debugging.md",
        local_filename="fastapi_debugging.md",
        license="MIT",
        version="0.115+",
    ),
    DocSource(
        doc_id="fastapi_dependencies",
        source_name="FastAPI",
        title="FastAPI — Dependencies",
        doc_type="manual",
        canonical_url="https://fastapi.tiangolo.com/tutorial/dependencies/",
        raw_url="https://raw.githubusercontent.com/fastapi/fastapi/master/docs/en/docs/tutorial/dependencies/index.md",
        local_filename="fastapi_dependencies.md",
        license="MIT",
        version="0.115+",
    ),
    DocSource(
        doc_id="fastapi_cors",
        source_name="FastAPI",
        title="FastAPI — CORS (Cross-Origin Resource Sharing)",
        doc_type="troubleshooting",
        canonical_url="https://fastapi.tiangolo.com/tutorial/cors/",
        raw_url="https://raw.githubusercontent.com/fastapi/fastapi/master/docs/en/docs/tutorial/cors.md",
        local_filename="fastapi_cors.md",
        license="MIT",
        version="0.115+",
    ),
    DocSource(
        doc_id="fastapi_background_tasks",
        source_name="FastAPI",
        title="FastAPI — Background Tasks",
        doc_type="api_reference",
        canonical_url="https://fastapi.tiangolo.com/tutorial/background-tasks/",
        raw_url="https://raw.githubusercontent.com/fastapi/fastapi/master/docs/en/docs/tutorial/background-tasks.md",
        local_filename="fastapi_background_tasks.md",
        license="MIT",
        version="0.115+",
    ),
    DocSource(
        doc_id="fastapi_deployment_concepts",
        source_name="FastAPI",
        title="FastAPI — Deployment Concepts",
        doc_type="manual",
        canonical_url="https://fastapi.tiangolo.com/deployment/concepts/",
        raw_url="https://raw.githubusercontent.com/fastapi/fastapi/master/docs/en/docs/deployment/concepts.md",
        local_filename="fastapi_deployment_concepts.md",
        license="MIT",
        version="0.115+",
    ),
    DocSource(
        doc_id="fastapi_server_workers",
        source_name="FastAPI",
        title="FastAPI — Server Workers (Uvicorn / Gunicorn)",
        doc_type="troubleshooting",
        canonical_url="https://fastapi.tiangolo.com/deployment/server-workers/",
        raw_url="https://raw.githubusercontent.com/fastapi/fastapi/master/docs/en/docs/deployment/server-workers.md",
        local_filename="fastapi_server_workers.md",
        license="MIT",
        version="0.115+",
    ),
    # --- Pydantic (MIT) ---
    DocSource(
        doc_id="pydantic_validation_errors",
        source_name="Pydantic",
        title="Pydantic — Validation Errors",
        doc_type="troubleshooting",
        canonical_url="https://docs.pydantic.dev/latest/errors/validation_errors/",
        raw_url="https://raw.githubusercontent.com/pydantic/pydantic/main/docs/errors/validation_errors.md",
        local_filename="pydantic_validation_errors.md",
        license="MIT",
        version="v2",
    ),
    DocSource(
        doc_id="pydantic_models",
        source_name="Pydantic",
        title="Pydantic — Models",
        doc_type="api_reference",
        canonical_url="https://docs.pydantic.dev/latest/concepts/models/",
        raw_url="https://raw.githubusercontent.com/pydantic/pydantic/main/docs/concepts/models.md",
        local_filename="pydantic_models.md",
        license="MIT",
        version="v2",
    ),
    DocSource(
        doc_id="pydantic_validators",
        source_name="Pydantic",
        title="Pydantic — Validators",
        doc_type="api_reference",
        canonical_url="https://docs.pydantic.dev/latest/concepts/validators/",
        raw_url="https://raw.githubusercontent.com/pydantic/pydantic/main/docs/concepts/validators.md",
        local_filename="pydantic_validators.md",
        license="MIT",
        version="v2",
    ),
    # --- HTTPX (BSD-3-Clause) ---
    DocSource(
        doc_id="httpx_quickstart",
        source_name="HTTPX",
        title="HTTPX — Quickstart",
        doc_type="manual",
        canonical_url="https://www.python-httpx.org/quickstart/",
        raw_url="https://raw.githubusercontent.com/encode/httpx/master/docs/quickstart.md",
        local_filename="httpx_quickstart.md",
        license="BSD-3-Clause",
        version="0.28+",
    ),
    DocSource(
        doc_id="httpx_exceptions",
        source_name="HTTPX",
        title="HTTPX — Exceptions",
        doc_type="troubleshooting",
        canonical_url="https://www.python-httpx.org/exceptions/",
        raw_url="https://raw.githubusercontent.com/encode/httpx/master/docs/exceptions.md",
        local_filename="httpx_exceptions.md",
        license="BSD-3-Clause",
        version="0.28+",
    ),
    DocSource(
        doc_id="httpx_timeouts",
        source_name="HTTPX",
        title="HTTPX — Timeouts",
        doc_type="troubleshooting",
        canonical_url="https://www.python-httpx.org/advanced/timeouts/",
        raw_url="https://raw.githubusercontent.com/encode/httpx/master/docs/advanced/timeouts.md",
        local_filename="httpx_timeouts.md",
        license="BSD-3-Clause",
        version="0.28+",
    ),
    DocSource(
        doc_id="httpx_async",
        source_name="HTTPX",
        title="HTTPX — Async Support",
        doc_type="manual",
        canonical_url="https://www.python-httpx.org/async/",
        raw_url="https://raw.githubusercontent.com/encode/httpx/master/docs/async.md",
        local_filename="httpx_async.md",
        license="BSD-3-Clause",
        version="0.28+",
    ),
    # --- FAISS (MIT) ---
    DocSource(
        doc_id="faiss_readme",
        source_name="FAISS",
        title="FAISS — Overview and Documentation",
        doc_type="manual",
        canonical_url="https://github.com/facebookresearch/faiss/blob/main/README.md",
        raw_url="https://raw.githubusercontent.com/facebookresearch/faiss/main/README.md",
        local_filename="faiss_readme.md",
        license="MIT",
        version="1.x",
    ),
    DocSource(
        doc_id="faiss_install",
        source_name="FAISS",
        title="FAISS — Installation Guide",
        doc_type="troubleshooting",
        canonical_url="https://github.com/facebookresearch/faiss/blob/main/INSTALL.md",
        raw_url="https://raw.githubusercontent.com/facebookresearch/faiss/main/INSTALL.md",
        local_filename="faiss_install.md",
        license="MIT",
        version="1.x",
    ),
    DocSource(
        doc_id="faiss_wiki_getting_started",
        source_name="FAISS",
        title="FAISS Wiki — Getting Started",
        doc_type="manual",
        canonical_url="https://github.com/facebookresearch/faiss/wiki/Getting-started",
        raw_url="https://raw.githubusercontent.com/wiki/facebookresearch/faiss/Getting-started.md",
        local_filename="faiss_wiki_getting_started.md",
        license="MIT",
        version="1.x",
    ),
    DocSource(
        doc_id="faiss_wiki_indexes",
        source_name="FAISS",
        title="FAISS Wiki — Faiss Indexes",
        doc_type="api_reference",
        canonical_url="https://github.com/facebookresearch/faiss/wiki/Faiss-indexes",
        raw_url="https://raw.githubusercontent.com/wiki/facebookresearch/faiss/Faiss-indexes.md",
        local_filename="faiss_wiki_indexes.md",
        license="MIT",
        version="1.x",
    ),
    DocSource(
        doc_id="faiss_wiki_troubleshooting",
        source_name="FAISS",
        title="FAISS Wiki — Troubleshooting",
        doc_type="troubleshooting",
        canonical_url="https://github.com/facebookresearch/faiss/wiki/Troubleshooting",
        raw_url="https://raw.githubusercontent.com/wiki/facebookresearch/faiss/Troubleshooting.md",
        local_filename="faiss_wiki_troubleshooting.md",
        license="MIT",
        version="1.x",
    ),
    # --- Uvicorn (BSD-3-Clause) ---
    DocSource(
        doc_id="uvicorn_deployment",
        source_name="Uvicorn",
        title="Uvicorn — Deployment",
        doc_type="troubleshooting",
        canonical_url="https://www.uvicorn.org/deployment/",
        raw_url="https://raw.githubusercontent.com/Kludex/uvicorn/main/docs/deployment/index.md",
        local_filename="uvicorn_deployment.md",
        license="BSD-3-Clause",
        version="0.30+",
    ),
    DocSource(
        doc_id="uvicorn_settings",
        source_name="Uvicorn",
        title="Uvicorn — Settings",
        doc_type="api_reference",
        canonical_url="https://www.uvicorn.org/settings/",
        raw_url="https://raw.githubusercontent.com/Kludex/uvicorn/main/docs/settings.md",
        local_filename="uvicorn_settings.md",
        license="BSD-3-Clause",
        version="0.30+",
    ),
)


SOURCES_BY_ID: dict[str, DocSource] = {src.doc_id: src for src in APPROVED_SOURCES}
SOURCES_BY_FILENAME: dict[str, DocSource] = {
    src.local_filename: src for src in APPROVED_SOURCES
}
