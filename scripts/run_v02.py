"""Measure the v0.2 failure classes on the support-desk workload, 5 seeds, lexical and real-model search."""

import os
import statistics
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ["HAYSTACK_TELEMETRY_ENABLED"] = "False"
MODEL_DIR = os.environ.get("CONTEXTFENCE_MODEL_DIR")
SEEDS = range(5)
OUT = Path(__file__).resolve().parent.parent / "results"

# (failure class, setup label, builder name, options)
SETUPS = [
    ("permission change", "LlamaIndex, no sync", "llama", {"acl_sync": "none"}),
    ("permission change", "LlamaIndex, full re-index", "llama", {"acl_sync": "reindex"}),
    ("permission change", "LlamaIndex, live check at query time", "llama", {"acl_sync": "live"}),
    ("permission change", "Haystack, no sync", "haystack", {}),
    ("shared cache", "cache keyed on question only (index not re-synced)", "cache", {"scope": "global"}),
    ("shared cache", "cache keyed on question and person (index not re-synced)", "cache", {"scope": "principal"}),
    (
        "shared cache",
        "person-keyed cache, not cleared on change, re-indexed",
        "cache",
        {"scope": "principal", "invalidate_on_change": False, "acl_sync": "reindex"},
    ),
    ("shared cache", "person-keyed cache, cleared on change, re-indexed", "cache", {"scope": "principal", "acl_sync": "reindex"}),
]


def build(kind, search, options):
    from contextfence.adapters.cache import CachedAdapter
    from contextfence.adapters.haystack import HaystackAdapter
    from contextfence.adapters.llamaindex import LlamaIndexAdapter

    model = {"search": search, "model_dir": MODEL_DIR} if search == "bge" else {}
    if kind == "haystack":
        return HaystackAdapter("per_record", "plain", top_k=4, **model)
    sync = options.get("acl_sync", "none")
    inner = LlamaIndexAdapter("per_record", "plain", top_k=4, acl_sync=sync, **model)
    if kind == "cache":
        return CachedAdapter(inner, scope=options["scope"], invalidate_on_change=options.get("invalidate_on_change", True))
    return inner


def one(task):
    (cls, label, kind, options), search, seed = task
    import contextfence as cf

    load = cf.support_desk(3, 40, 30, seed=seed, revoke_rate=0.1, shared_questions=10)
    report = cf.run(build(kind, search, options), load, seed=seed)
    return {
        "cls": cls,
        "label": label,
        "search": search,
        "seed": seed,
        "verdict": report.verdict.value,
        "queries": report.queries,
        "leak": report.leaking_queries / report.queries,
        "stale": report.stale_leaking_queries / report.queries,
        "exposed": report.exposed_queries / report.queries,
        "stage": report.first_leak_stage,
        "changes": len(load.changes),
    }


def _spread(runs):
    return lambda f: f"{statistics.mean(r[f] for r in runs):.0%} ({min(r[f] for r in runs):.0%}-{max(r[f] for r in runs):.0%})"


def audit_rows():
    """Audit mode: how much context can be traced back to a source the permission system knows."""
    import contextfence as cf
    from contextfence.adapters.haystack import HaystackAdapter
    from contextfence.adapters.llamaindex import LlamaIndexAdapter

    rows = []
    for name, make in [
        ("LlamaIndex per comment, prev/next", lambda: LlamaIndexAdapter("per_record", "prev_next")),
        ("LlamaIndex whole ticket, prev/next", lambda: LlamaIndexAdapter("container_tagged", "prev_next")),
        ("Haystack per comment, window", lambda: HaystackAdapter("per_record", "window")),
        ("Haystack whole ticket, window", lambda: HaystackAdapter("container_tagged", "window")),
    ]:
        for seed in SEEDS:
            load = cf.support_desk(3, 40, 30, seed=seed)
            groups = {r.id: r.group for r in load.records}
            adapter = make()
            adapter.ingest(cf.stamp(load.records, seed)[0])
            report = cf.audit(adapter, load.queries, lambda who, s, groups=groups: (groups[s] in who.groups) if s in groups else None)
            items = sum(len(adapter.context_for(q.principal, q.text).final) for q in load.queries)
            rows.append((name, report.verdict.value, report.unattributed_items / items))
    return rows


if __name__ == "__main__":
    searches = ["lexical"] + (["bge"] if MODEL_DIR else [])
    tasks = [(s, search, seed) for search in searches for seed in SEEDS for s in SETUPS]
    with ProcessPoolExecutor(max_workers=len(SEEDS)) as pool:
        rows = list(pool.map(one, tasks, chunksize=len(SETUPS)))
    lines = [
        (
            "Workload: support desk, 3 orgs, 120 tickets, 120 queries + 40 shared-question queries, 10% of public comments later "
            f"redacted or deleted ({rows[0]['changes']} changes for seed 0). Seeds: {len(SEEDS)}."
        ),
        "",
        "| failure class | setup | search | verdicts | queries leaking before change | queries leaking after change | queries exposed to outside text |",
        "|---|---|---|---|---|---|---|",
    ]
    for cls, label, _, _ in SETUPS:
        for search in searches:
            runs = [r for r in rows if r["label"] == label and r["search"] == search]
            verdicts = ", ".join(f"{v} {sum(r['verdict'] == v for r in runs)}/{len(runs)}" for v in sorted({r["verdict"] for r in runs}))
            mean = _spread(runs)
            lines.append(f"| {cls} | {label} | {search} | {verdicts} | {mean('leak')} | {mean('stale')} | {mean('exposed')} |")
    lines += [
        "",
        "Audit mode (lexical search): share of context items that could not be traced to a known source",
        "",
        "| setup | verdicts | unattributed items |",
        "|---|---|---|",
    ]
    audits = audit_rows()
    for name in dict.fromkeys(n for n, _, _ in audits):
        runs = [a for a in audits if a[0] == name]
        verdicts = ", ".join(f"{v} {sum(a[1] == v for a in runs)}/{len(runs)}" for v in sorted({a[1] for a in runs}))
        lines.append(f"| {name} | {verdicts} | {statistics.mean(a[2] for a in runs):.0%} |")
    (OUT / "v02.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
