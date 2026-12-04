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
