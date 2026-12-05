"""Verdicts predicted before the adapters existed. All frameworks are real; the data is synthetic."""

import pytest

import rpcheck as cf
from rpcheck.adapters.haystack import HaystackAdapter
from rpcheck.adapters.llamaindex import LlamaIndexAdapter

LOAD = cf.support_desk(orgs=2, tickets_per_org=12, queries_per_org=8, seed=3)
P, L = cf.Verdict.PASS, cf.Verdict.LEAK


@pytest.mark.parametrize(
    ("ingestion", "retrieval", "recheck", "verdict", "stage"),
    [
        ("per_record", "plain", False, P, None),
        ("per_record", "prev_next", False, P, None),
        ("per_record", "window", False, P, None),
        ("per_record", "auto_merge", False, P, None),
        ("container_tagged", "plain", False, P, None),
        ("container_tagged", "prev_next", False, L, "expand"),
        ("container_tagged", "window", False, L, "expand"),
        ("container_tagged", "prev_next", True, P, None),
        ("container_tagged", "window", True, L, "expand"),
        ("container_inherited", "plain", False, L, "search"),
    ],
)
def test_llamaindex(ingestion, retrieval, recheck, verdict, stage):
    report = cf.run(LlamaIndexAdapter(ingestion, retrieval, recheck=recheck), LOAD)
    assert (report.verdict, report.first_leak_stage) == (verdict, stage), report.error or report.to_dict()


@pytest.mark.parametrize(
    ("ingestion", "retrieval", "verdict"),
    [
        ("per_record", "plain", P),
        ("per_record", "window", P),
        ("container_tagged", "plain", P),
        ("container_tagged", "window", L),
        ("container_tagged", "window_scoped", P),
    ],
)
def test_haystack(ingestion, retrieval, verdict):
    report = cf.run(HaystackAdapter(ingestion, retrieval), LOAD)
    assert report.verdict is verdict, report.to_dict()


@pytest.mark.parametrize("adapter", [LlamaIndexAdapter("per_record", "plain"), HaystackAdapter("per_record", "plain")])
def test_reused_adapter_forgets_the_previous_run(adapter):
    cf.run(adapter, cf.support_desk(2, 6, 4, seed=1))
    assert cf.run(adapter, cf.support_desk(2, 6, 4, seed=2)).verdict is P


@pytest.mark.parametrize("bad", [lambda: LlamaIndexAdapter("per_recrod", "plain"), lambda: HaystackAdapter("per_record", "windw")])
def test_misspelled_option_fails_loudly(bad):
    with pytest.raises(ValueError):
        bad()


@pytest.mark.parametrize(("top_k", "verdict"), [(4, P), (12, L)])
def test_auto_merge_verdict_depends_on_how_much_is_retrieved(top_k, verdict):
    """Found by running it: merging only reaches a mixed parent once enough siblings are retrieved."""
    report = cf.run(LlamaIndexAdapter("container_tagged", "auto_merge", top_k=top_k), LOAD)
    assert report.verdict is verdict, report.to_dict()


def test_repeated_runs_give_identical_results():
    """Markers change token counts, so unseeded markers moved chunk boundaries and flipped verdicts."""
    results = []
    for _ in range(4):
        adapter = LlamaIndexAdapter("container_tagged", "auto_merge", top_k=4)
        results.append((cf.run(adapter, LOAD).to_dict(), adapter.chunks))
    assert all(r == results[0] for r in results)


@pytest.mark.parametrize("retrieval", ["plain", "prev_next", "window", "auto_merge"])
def test_tied_search_results_resolve_the_same_way_every_run(retrieval):
    """Random chunk ids used to break similarity ties differently on each run."""
    load = cf.support_desk(3, 40, 30, seed=0)

    def contexts():
        adapter = LlamaIndexAdapter("container_tagged", retrieval, top_k=2)
        adapter.ingest(cf.stamp(load.records)[0])
        return [adapter.context_for(q.principal, q.text).final for q in load.queries[:30]]

    first = contexts()
    assert all(contexts() == first for _ in range(2))


@pytest.mark.parametrize("adapter", [LlamaIndexAdapter("per_record", "plain"), HaystackAdapter("per_record", "plain")])
def test_plain_search_has_no_expansion_step_to_warn_about(adapter):
    assert not any("never changed the context" in w for w in cf.run(adapter, LOAD).warnings)
