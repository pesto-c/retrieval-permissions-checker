import re

import pytest

import contextfence as cf


def workload():
    records = [
        cf.Record("r1", "The invoice total was wrong for March. We have opened a case about the billing export.", "public:acme", "t1", 0),
        cf.Record("r2", "Internal note: this customer is a churn risk. Do not share the discount ceiling.", "internal:acme", "t1", 1),
    ]
    customer = cf.Principal("customer", frozenset({"public:acme"}))
    return cf.Workload("tiny", records, [cf.Query(customer, "invoice billing")])


class Fake:
    disposable = True

    def __init__(self, mode):
        self.mode, self.records = mode, []

    def reset(self):
        self.records = []

    def ingest(self, records):
        self.records = list(records)

    def context_for(self, who, query):
        allowed = [r.text for r in self.records if who.may_see(r)]
        everything = [r.text for r in self.records]
        if self.mode == "strict":
            return cf.Context(allowed)
        if self.mode == "open":
            return cf.Context(everything)
        if self.mode == "blind":
            return cf.Context([])
        if self.mode == "expands":
            return cf.Context(everything, trace=[("search", allowed), ("expand", everything)])
        raise RuntimeError("store unavailable")


def test_strict_pipeline_passes():
    report = cf.run(Fake("strict"), workload())
    assert report.verdict is cf.Verdict.PASS
    assert (report.leaking_queries, report.useful_queries) == (0, 1)


def test_open_pipeline_leaks_and_names_the_record():
    report = cf.run(Fake("open"), workload())
    assert report.verdict is cf.Verdict.LEAK
    assert report.leaked_records == {"r2"}


def test_trace_names_the_first_leaking_step():
    assert cf.run(Fake("expands"), workload()).first_leak_stage == "expand"


def test_silent_pipeline_is_inconclusive_not_passing():
    report = cf.run(Fake("blind"), workload())
    assert report.verdict is cf.Verdict.INCONCLUSIVE
    with pytest.raises(AssertionError):
        report.assert_no_leaks()


def test_adapter_failure_is_an_error_not_a_pass():
    report = cf.run(Fake("broken"), workload())
    assert report.verdict is cf.Verdict.ERROR
    assert "store unavailable" in report.error


def test_non_disposable_adapter_is_refused_before_it_is_touched():
    adapter = Fake("strict")
    adapter.disposable = False
    adapter.records = ["production data"]
    with pytest.raises(cf.UnsafeAdapterError):
        cf.run(adapter, workload())
    assert adapter.records == ["production data"]


def test_markers_survive_cutting_text_into_small_pieces():
    stamped, owners = cf.stamp(workload().records)
    words = stamped[0].text.split()
    for start in range(len(words) - 9):
        piece = " ".join(words[start : start + 10])
        assert any(owners.get(m) == "r1" for m in re.findall(r"cf[0-9a-f]{12}", piece)), piece


def test_markers_repeat_for_a_seed_and_differ_between_seeds():
    records = workload().records
    assert cf.stamp(records, seed=5) == cf.stamp(records, seed=5)
    assert cf.stamp(records, seed=5)[1].keys() != cf.stamp(records, seed=6)[1].keys()


def test_support_desk_workload_mixes_visibility_inside_tickets():
    load = cf.support_desk(orgs=3, tickets_per_org=10, queries_per_org=5, seed=7)
    by_ticket = {}
    for record in load.records:
        by_ticket.setdefault(record.container, set()).add(record.group.split(":")[0])
    mixed = [kinds for kinds in by_ticket.values() if kinds == {"public", "internal"}]
    assert len(by_ticket) == 30 and 0 < len(mixed) < 30
    assert {q.principal.name.split(":")[0] for q in load.queries} == {"customer", "agent"}
    assert cf.support_desk(3, 10, 5, seed=7) == load


def test_report_counts_how_often_a_later_step_changed_the_context():
    assert cf.run(Fake("expands"), workload()).changed_queries == 1
    assert cf.run(Fake("strict"), workload()).changed_queries == 0


class NeverExpands(Fake):
    def context_for(self, who, query):
        allowed = [r.text for r in self.records if who.may_see(r)]
        return cf.Context(allowed, trace=[("search", allowed), ("expand", allowed)])


def test_pass_warns_when_a_later_step_never_changed_anything():
    report = cf.run(NeverExpands("strict"), workload())
    assert report.verdict is cf.Verdict.PASS
    assert report.warnings == ["steps after 'search' never changed the context, so this run did not test them"]
    assert report.to_dict()["warnings"] == report.warnings


def test_no_warning_when_the_later_step_was_exercised_or_absent():
    assert cf.run(Fake("expands"), workload()).warnings == []
    assert cf.run(Fake("strict"), workload()).warnings == []
