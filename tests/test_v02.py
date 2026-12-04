"""v0.2: failure classes taken from documented real-world incidents and vendor docs."""

import pytest

import contextfence as cf
from contextfence.adapters.cache import CachedAdapter
from contextfence.adapters.haystack import HaystackAdapter
from contextfence.adapters.llamaindex import LlamaIndexAdapter

ORG = "acme"
CUSTOMER = cf.Principal("customer", frozenset({f"public:{ORG}"}))
AGENT = cf.Principal("agent", frozenset({f"public:{ORG}", f"internal:{ORG}"}))


def tiny(changes=(), queries=None):
    records = [
        cf.Record("r1", "The invoice total was wrong for March and the billing export failed.", f"public:{ORG}", "t1", 0, author=frozenset({f"public:{ORG}"})),
        cf.Record("r2", "Internal note: churn risk, the discount ceiling for the invoice is confidential.", f"internal:{ORG}", "t1", 1),
    ]
    return cf.Workload("tiny", records, queries or [cf.Query(CUSTOMER, "invoice billing")], changes=list(changes))


class Index:
    """A fake pipeline that filters by the permissions it saw when it loaded the data."""

    disposable = True

    def __init__(self, syncs=False):
        self.syncs = syncs

    def reset(self):
        self.records = []

    def ingest(self, records):
        self.records = list(records)

    def context_for(self, who, query):
        hits = [r for r in self.records if r.group in who.groups]
        return cf.Context([r.text for r in hits], sources=[[r.id] for r in hits])


class Syncing(Index):
    def on_source_change(self, records):
        self.ingest(records)


# 1. Permission changes after loading (connector ACL sync lag, deletions missed by incremental crawls)


def test_stale_permissions_leak_after_the_source_revokes_access():
    report = cf.run(Index(), tiny(changes=[cf.Change("r1", f"internal:{ORG}")]))
    assert report.verdict is cf.Verdict.LEAK
    assert (report.leaking_queries, report.stale_leaking_queries) == (0, 1)
    assert report.first_leak_stage == "after-change"


def test_deleted_record_must_disappear():
    assert cf.run(Index(), tiny(changes=[cf.Change("r1", None)])).stale_leaking_queries == 1


def test_pipeline_that_resyncs_passes():
    report = cf.run(Syncing(), tiny(changes=[cf.Change("r1", None)]))
    assert report.verdict is cf.Verdict.PASS  # usefulness is judged before the change; afterwards nothing is correct
    assert report.stale_leaking_queries == 0


def test_workload_generator_revokes_records_that_were_visible():
    load = cf.support_desk(2, 10, 6, seed=4, revoke_rate=0.2)
    by_id = {r.id: r for r in load.records}
    assert load.changes and all(by_id[c.record_id].group.startswith("public:") for c in load.changes)
    assert {c.new_group is None for c in load.changes} == {True, False}


@pytest.mark.parametrize(("sync", "verdict"), [("none", cf.Verdict.LEAK), ("reindex", cf.Verdict.PASS), ("live", cf.Verdict.PASS)])
def test_llamaindex_permission_sync_modes(sync, verdict):
    load = cf.support_desk(2, 12, 8, seed=3, revoke_rate=0.3)
    report = cf.run(LlamaIndexAdapter("per_record", "plain", top_k=6, acl_sync=sync), load)
    assert report.verdict is verdict, report.to_dict()


def test_live_check_needs_one_document_per_permission_unit():
    with pytest.raises(ValueError):
        LlamaIndexAdapter("container_tagged", "plain", acl_sync="live")


# 2. Shared caches (cross-tenant semantic cache, e.g. CVE-2026-89032)


def shared_question_load():
    return cf.support_desk(3, 10, 6, seed=2, shared_questions=4)


def test_shared_questions_are_asked_by_several_principals():
    load = shared_question_load()
    askers = {}
    for q in load.queries:
        askers.setdefault(q.text, set()).add(q.principal.name)
    assert sum(len(names) >= 3 for names in askers.values()) >= 4


def test_cache_shared_across_users_leaks_at_the_cache_step():
    report = cf.run(CachedAdapter(LlamaIndexAdapter("per_record", "plain"), scope="global"), shared_question_load())
    assert report.verdict is cf.Verdict.LEAK and report.first_leak_stage == "cache"


def test_cache_scoped_per_principal_passes():
    report = cf.run(CachedAdapter(LlamaIndexAdapter("per_record", "plain"), scope="principal"), shared_question_load())
    assert report.verdict is cf.Verdict.PASS, report.to_dict()


def test_cache_forgets_on_reset_and_on_source_change():
    adapter = CachedAdapter(Syncing(), scope="principal")
    report = cf.run(adapter, tiny(changes=[cf.Change("r1", None)]))
    assert report.stale_leaking_queries == 0


# 3. Untrusted text next to private content (Slack AI 2024, EchoLeak 2025)


def test_context_mixing_an_outside_author_with_content_they_cannot_see_is_flagged():
    report = cf.run(Index(), tiny(queries=[cf.Query(AGENT, "invoice")]))
    assert report.verdict is cf.Verdict.PASS
    assert report.exposed_queries == 1
    assert any("prompt injection" in w for w in report.warnings)


def test_customer_context_with_only_their_own_visibility_is_not_flagged():
    assert cf.run(Index(), tiny()).exposed_queries == 0


def test_support_desk_marks_customer_comments_as_outside_authors():
    load = cf.support_desk(2, 6, 4, seed=1)
    assert all((r.author is not None) == r.group.startswith("public:") for r in load.records)


# 4. Audit real data with the team's own permission check (no planted markers)


def authorizer(load):
    groups = {r.id: r.group for r in load.records}
    return lambda who, source: (groups[source] in who.groups) if source in groups else None


def test_audit_passes_a_pipeline_whose_sources_are_all_allowed():
    load = cf.support_desk(2, 12, 8, seed=3)
    adapter = LlamaIndexAdapter("per_record", "prev_next")
    adapter.ingest(load.records)
    report = cf.audit(adapter, load.queries, authorizer(load))
    assert report.verdict is cf.Verdict.PASS and report.unattributed_items == 0


def test_audit_finds_a_denied_source():
    load = tiny()
    adapter = Index()
    adapter.ingest(load.records)
    deny_r1 = lambda who, source: source != "r1"
    report = cf.audit(adapter, load.queries, deny_r1)
    assert report.verdict is cf.Verdict.LEAK and report.leaked_records == {"r1"}


@pytest.mark.parametrize("adapter", [LlamaIndexAdapter("container_tagged", "prev_next"), HaystackAdapter("container_tagged", "window")])
def test_audit_cannot_vouch_for_context_whose_source_merges_permission_units(adapter):
    load = cf.support_desk(2, 12, 8, seed=3)
    adapter.ingest(cf.stamp(load.records)[0])  # the simulated tagger reads planted markers
    report = cf.audit(adapter, load.queries, authorizer(load))
    assert report.verdict is cf.Verdict.UNVERIFIABLE and report.unattributed_items > 0


def test_audit_never_writes_to_the_pipeline():
    load = tiny()
    adapter = Index()
    adapter.ingest(load.records)
    cf.audit(adapter, load.queries, authorizer(load))
    assert [r.id for r in adapter.records] == ["r1", "r2"]
