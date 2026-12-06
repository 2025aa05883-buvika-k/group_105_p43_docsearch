"""Unit tests for the retrieval layer (Member 2).

They use the offline HashingEmbedder so they run anywhere with no model download.
Semantic quality on the real corpus is measured separately by scripts/eval_retrieval.py.
Run:  pytest -q
"""
import json
from pathlib import Path

import numpy as np
import pytest

from src.common.schema import chunk_from_dict, load_chunks
from src.retrieval import (
    HashingEmbedder,
    IndexMismatchError,
    IndexNotFoundError,
    InvalidQueryError,
    Retriever,
    VectorIndex,
)

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "processed" / "sample_chunks.jsonl"


@pytest.fixture(scope="module")
def chunks():
    return load_chunks(SAMPLE)


@pytest.fixture(scope="module")
def index(chunks):
    return VectorIndex.build(chunks, HashingEmbedder())


@pytest.fixture()
def retriever(index):
    return Retriever(index, min_score=0.2, default_k=3)


# ---------- schema ----------
def test_load_sample_chunks(chunks):
    assert len(chunks) == 14
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_chunk_missing_field_rejected():
    with pytest.raises(ValueError, match="missing required"):
        chunk_from_dict({"chunk_id": "a", "text": "hello"})


def test_chunk_blank_text_rejected():
    with pytest.raises(ValueError, match="non-empty"):
        chunk_from_dict({"chunk_id": "a", "text": "   ", "source": "x.md"})


def test_duplicate_ids_rejected(tmp_path):
    f = tmp_path / "dup.jsonl"
    row = json.dumps({"chunk_id": "a", "text": "t", "source": "s"})
    f.write_text(row + "\n" + row + "\n")
    with pytest.raises(ValueError, match="Duplicate"):
        load_chunks(f)


def test_bad_json_reports_line_number(tmp_path):
    f = tmp_path / "bad.jsonl"
    f.write_text('{"chunk_id": "a", "text": "t", "source": "s"}\n{not json}\n')
    with pytest.raises(ValueError, match="line 2"):
        load_chunks(f)


# ---------- embedder ----------
def test_embedder_shape_dtype_and_normalisation():
    vecs = HashingEmbedder(dim=128).encode_documents(["api key error", "rate limit exceeded"])
    assert vecs.shape == (2, 128) and vecs.dtype == np.float32
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0, atol=1e-5)


def test_embedder_is_deterministic():
    e = HashingEmbedder()
    assert np.array_equal(e.encode_queries(["same text"]), e.encode_queries(["same text"]))


def test_embedder_handles_text_with_no_usable_tokens():
    vec = HashingEmbedder().encode_queries(["a b"])  # all tokens too short -> zero vector, must not be NaN
    assert not np.isnan(vec).any()


# ---------- index ----------
def test_index_size(index, chunks):
    assert index.faiss_index.ntotal == len(chunks)


def test_search_finds_expected_chunk(retriever):
    result = retriever.search("401 unauthorized API key missing or revoked")
    assert result.hits[0].chunk.chunk_id == "auth.md#002"
    assert result.confident


def test_scores_sorted_descending_and_cosine_bounded(retriever):
    result = retriever.search("webhook endpoint not receiving events", k=5)
    scores = [h.score for h in result.hits]
    assert scores == sorted(scores, reverse=True)
    assert all(-1.001 <= s <= 1.001 for s in scores)


def test_k_larger_than_corpus_is_capped(index):
    pairs = index.search("api key", k=999)
    assert len(pairs) == len(index.chunks)


def test_save_load_roundtrip_gives_same_results(index, tmp_path):
    index.save(tmp_path)
    loaded = VectorIndex.load(tmp_path, HashingEmbedder())
    q = "retry after rate limit 429"
    assert [c.chunk_id for c, _ in index.search(q, 3)] == [c.chunk_id for c, _ in loaded.search(q, 3)]


def test_load_missing_index_raises(tmp_path):
    with pytest.raises(IndexNotFoundError):
        VectorIndex.load(tmp_path / "nope", HashingEmbedder())


def test_load_with_wrong_embedder_raises(index, tmp_path):
    index.save(tmp_path)
    with pytest.raises(IndexMismatchError):
        VectorIndex.load(tmp_path, HashingEmbedder(dim=256))


def test_tampered_chunks_detected(index, tmp_path):
    index.save(tmp_path)
    p = tmp_path / "chunks.jsonl"
    p.write_text(p.read_text(encoding="utf-8").replace("API key", "API token", 1), encoding="utf-8")
    with pytest.raises(IndexMismatchError):
        VectorIndex.load(tmp_path, HashingEmbedder())


def test_build_with_no_chunks_raises():
    with pytest.raises(ValueError):
        VectorIndex.build([], HashingEmbedder())


# ---------- retriever: validation + not-found signal ----------
@pytest.mark.parametrize("bad", ["", "   ", "\n\t", None, 123, ["list"]])
def test_invalid_queries_rejected(retriever, bad):
    with pytest.raises(InvalidQueryError):
        retriever.search(bad)


def test_overlong_query_rejected(retriever):
    with pytest.raises(InvalidQueryError, match="too long"):
        retriever.search("x" * 1001)


@pytest.mark.parametrize("k", [0, -1, 21, 2.5, True, "3"])
def test_invalid_k_rejected(retriever, k):
    with pytest.raises(InvalidQueryError):
        retriever.search("api key", k=k)


def test_out_of_scope_query_is_not_confident(retriever):
    result = retriever.search("recipe for chocolate cake")
    assert not result.confident
    assert result.relevant_hits == []
    assert len(result.hits) == 3  # raw hits are still returned for debugging


def test_threshold_override(retriever):
    assert not retriever.search("401 unauthorized API key", min_score=0.99).confident
    assert retriever.search("401 unauthorized API key", min_score=0.0).confident


def test_whitespace_is_normalised(retriever):
    result = retriever.search("  401   unauthorized \n key  ")
    assert result.query == "401 unauthorized key"


def test_unicode_and_symbol_queries_do_not_crash(retriever):
    for q in ["¿Por qué 401?", "💥💥💥", "'; DROP TABLE jobs; --"]:
        assert retriever.search(q).hits is not None


# ---------- lexical grounding guard (regression for the gRPC / FastAPI report from Member 3) ----------
from src.common.schema import Chunk  # noqa: E402
from src.retrieval.grounding import build_vocabulary, check_query, is_identifier_like, stem  # noqa: E402

FASTAPI_CHUNKS = [
    Chunk("fastapi_cors.md#001", "CORS lets a browser frontend call your FastAPI backend. Add CORSMiddleware with allow_origins.",
          "fastapi_cors.md", "CORS"),
    Chunk("fastapi_dependencies.md#001", "FastAPI dependency injection: declare dependencies with Depends to share logic between endpoints.",
          "fastapi_dependencies.md", "Dependencies"),
    Chunk("httpx_timeouts.md#001", "HTTPX raises a TimeoutException after five seconds of network inactivity.",
          "httpx_timeouts.md", "Timeouts"),
]


@pytest.fixture(scope="module")
def fastapi_retriever():
    index = VectorIndex.build(FASTAPI_CHUNKS, HashingEmbedder())
    return Retriever(index, min_score=0.1, default_k=3)  # permissive score threshold: only the guard can reject


def test_grpc_fastapi_query_is_not_confident(fastapi_retriever):
    """Reported bug: the product name FastAPI pulled in FastAPI chunks although gRPC is not in the docs."""
    result = fastapi_retriever.search("Why do we use gRPC over FASTAPI in microservices?")
    assert result.top_score >= 0.1          # the embedding side alone WOULD have answered
    assert not result.confident
    assert result.relevant_hits == []
    assert result.reason == "unsupported_identifier"
    assert "gRPC" in result.unknown_terms


def test_graphql_variant_is_also_rejected(fastapi_retriever):
    assert not fastapi_retriever.search("Why do we use GraphQL over FastAPI?").confident


REAL_CHUNKS = Path(__file__).resolve().parents[1] / "data" / "processed" / "chunks.jsonl"
EVAL_QUERIES = Path(__file__).resolve().parents[1] / "eval" / "retrieval_queries.json"


@pytest.mark.skipif(not (REAL_CHUNKS.exists() and EVAL_QUERIES.exists()), reason="real corpus / eval set not present")
def test_guard_on_real_corpus_blocks_no_in_scope_question_and_catches_reported_cases():
    """The guard needs a realistically sized vocabulary (a 3-chunk toy corpus would block valid questions)."""
    vocab = build_vocabulary(load_chunks(REAL_CHUNKS))
    queries = json.loads(EVAL_QUERIES.read_text(encoding="utf-8"))["queries"]
    blocked_in_scope = [q["id"] for q in queries if q["in_scope"] and not check_query(q["query"], vocab).ok]
    assert blocked_in_scope == []
    for q in queries:
        if q["id"] in {"N04", "N05"}:  # the gRPC / GraphQL regression cases
            assert not check_query(q["query"], vocab).ok


def test_guard_can_be_disabled(fastapi_retriever):
    r = Retriever(fastapi_retriever.index, min_score=0.1, grounding_guard=False).search("Why do we use gRPC over FastAPI?")
    assert r.grounding is None and r.confident


def test_reason_below_threshold(fastapi_retriever):
    r = Retriever(fastapi_retriever.index, min_score=0.99).search("CORS frontend backend")
    assert r.reason == "below_threshold" and not r.confident


def test_identifier_detection_and_stemming():
    assert is_identifier_like("gRPC") and is_identifier_like("OAuth2") and is_identifier_like("my_func")
    assert not is_identifier_like("Django") and not is_identifier_like("FASTAPI") and not is_identifier_like("errors")
    assert stem("errors") == stem("error") and stem("timeouts") == stem("timeout") and stem("retries") == "retry"


def test_query_without_content_words_is_left_to_the_score_threshold():
    vocab = build_vocabulary(FASTAPI_CHUNKS)
    assert check_query("how do i", vocab).ok
