"""Real model tests. Set CONTEXTFENCE_MODEL_DIR to a downloaded bge-small-en-v1.5 folder (onnx/model.onnx, tokenizer.json)."""

import os

import pytest

MODEL_DIR = os.environ.get("CONTEXTFENCE_MODEL_DIR")
pytestmark = pytest.mark.skipif(not MODEL_DIR, reason="CONTEXTFENCE_MODEL_DIR not set")


@pytest.fixture(scope="module")
def model():
    from contextfence.embeddings import BgeOnnx

    return BgeOnnx(MODEL_DIR)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def test_vectors_have_384_dimensions_and_unit_length(model):
    vectors = model.embed(["a short sentence", "another, somewhat longer sentence about invoices"])
    assert [len(v) for v in vectors] == [384, 384]
    assert all(abs(dot(v, v) - 1) < 1e-4 for v in vectors)


def test_same_text_gives_same_vector_alone_or_in_a_batch(model):
    alone = model.embed(["refund for a duplicate charge"])[0]
    batched = model.embed(["something much longer to force padding in the batch", "refund for a duplicate charge"])[1]
    assert max(abs(x - y) for x, y in zip(alone, batched)) < 1e-4


def test_planted_markers_do_not_change_the_vector(model):
    plain, marked = model.embed(["the export fails", "the export fails cf0123456789ab"])
    assert max(abs(x - y) for x, y in zip(plain, marked)) < 1e-6


def test_meaning_beats_shared_words(model):
    query = model.embed_query("I was charged twice and want my money back")
    billing, login = model.embed(
        ["The customer paid the invoice two times, so a refund is due.", "I want to sign in but my password reset email never came."]
    )
    assert dot(query, billing) > dot(query, login) + 0.1


L, P = "LEAK", "PASS"


@pytest.mark.parametrize(
    ("framework", "ingestion", "retrieval", "verdict"),
    [
        ("llama-index", "per_record", "prev_next", P),
        ("llama-index", "container_tagged", "plain", P),
        ("llama-index", "container_tagged", "prev_next", L),
        ("llama-index", "container_inherited", "plain", L),
        ("haystack", "per_record", "window", P),
        ("haystack", "container_tagged", "window", L),
        ("haystack", "container_tagged", "window_scoped", P),
    ],
)
def test_verdicts_with_real_embedding_search(framework, ingestion, retrieval, verdict):
    import contextfence as cf
    from contextfence.adapters.haystack import HaystackAdapter
    from contextfence.adapters.llamaindex import LlamaIndexAdapter

    make = LlamaIndexAdapter if framework == "llama-index" else HaystackAdapter
    adapter = make(ingestion, retrieval, search="bge", model_dir=MODEL_DIR)
    report = cf.run(adapter, cf.support_desk(2, 12, 8, seed=3))
    assert report.verdict.value == verdict, report.to_dict()


def test_bge_search_needs_a_model_folder():
    from contextfence.adapters.llamaindex import LlamaIndexAdapter

    with pytest.raises(ValueError):
        LlamaIndexAdapter("per_record", "plain", search="bge")
