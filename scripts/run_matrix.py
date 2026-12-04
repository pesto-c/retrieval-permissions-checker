"""Run every ingestion x retrieval x settings combination on the support-desk workload, over several seeds."""

import json
import os
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from itertools import product
from pathlib import Path

os.environ["HAYSTACK_TELEMETRY_ENABLED"] = "False"

SEEDS = range(5)
SEARCH = sys.argv[1] if len(sys.argv) > 1 else "lexical"  # "lexical" or "bge"
MODEL_DIR = os.environ.get("CONTEXTFENCE_MODEL_DIR")
OUT = Path(__file__).resolve().parent.parent / "results"


def jobs():
    shapes = ("per_record", "container_tagged", "container_inherited")
    for shape, retrieval, (chunk, k) in product(shapes, ("plain", "prev_next", "window", "auto_merge"), [(128, 2), (128, 5), (128, 10), (512, 2), (512, 10)]):
        yield ("llama-index", shape, retrieval, False, chunk, k)
    for retrieval, (chunk, k) in product(("prev_next", "window"), [(128, 2), (128, 5), (128, 10), (512, 2), (512, 10)]):
        yield ("llama-index", "container_tagged", retrieval, True, chunk, k)
    for shape, retrieval, (words, k) in product(shapes, ("plain", "window", "window_scoped"), [(60, 3), (60, 10), (200, 3), (200, 10)]):
        yield ("haystack", shape, retrieval, False, words, k)


def one(task, search=None):
    (framework, shape, retrieval, recheck, size, k), seed = task
    search = search or SEARCH
    options = {"search": search, "model_dir": MODEL_DIR} if search == "bge" else {}
    import contextfence as cf

    if framework == "haystack":
        from contextfence.adapters.haystack import HaystackAdapter

        adapter = HaystackAdapter(shape, retrieval, top_k=k, split_words=size, **options)
    else:
        from contextfence.adapters.llamaindex import LlamaIndexAdapter

        adapter = LlamaIndexAdapter(shape, retrieval, recheck=recheck, top_k=k, chunk_size=size, **options)
    load = cf.support_desk(orgs=3, tickets_per_org=40, queries_per_org=30, seed=seed)
    report = cf.run(adapter, load, seed=seed)
    return dict(
        search=search, framework=framework, ingestion=shape, retrieval=retrieval, recheck=recheck, size=size, top_k=k, seed=seed,
        chunks=adapter.chunks, records=len(load.records), **report.to_dict(),
    )


def summarize(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["framework"], r["ingestion"], r["retrieval"], r["recheck"], r["size"], r["top_k"]), []).append(r)
    lines = [
        "| framework | ingestion | retrieval | recheck | chunk | top_k | verdicts over seeds | leaking queries (mean, min-max) | useful queries | context changed |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for key, runs in groups.items():
        rate = [r["leaking_queries"] / r["queries"] for r in runs]
        verdicts = {v: sum(r["verdict"] == v for r in runs) for v in sorted({r["verdict"] for r in runs})}
        useful, changed = (statistics.mean(r[f] / r["queries"] for r in runs) for f in ("useful_queries", "changed_queries"))
        lines.append(
            "| " + " | ".join(map(str, key))
            + f" | {', '.join(f'{v} {n}/{len(runs)}' for v, n in verdicts.items())}"
            + f" | {statistics.mean(rate):.0%} ({min(rate):.0%}-{max(rate):.0%}) | {useful:.0%} | {changed:.0%} |"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    if SEARCH == "bge" and not MODEL_DIR:
        raise SystemExit("set CONTEXTFENCE_MODEL_DIR to the bge-small-en-v1.5 folder")
    per_seed = list(jobs())
    tasks = [(job, seed) for seed in SEEDS for job in per_seed]
    # one seed per worker, so each process embeds a seed's texts once and reuses them
    with ProcessPoolExecutor(max_workers=len(SEEDS)) as pool:
        rows = list(pool.map(one, tasks, chunksize=len(per_seed)))
    OUT.mkdir(exist_ok=True)
    versions = {p: version(p) for p in ("llama-index-core", "haystack-ai")}
    if SEARCH == "bge":
        versions["model"] = "BAAI/bge-small-en-v1.5 @ 5c38ec7c (ONNX)"
    stem = "matrix" if SEARCH == "lexical" else f"matrix_{SEARCH}"
    (OUT / f"{stem}.json").write_text(json.dumps({"versions": versions, "rows": rows}, indent=1), encoding="utf-8")
    (OUT / f"{stem}.md").write_text(f"Search: {SEARCH}. Versions: {versions}\n\n{summarize(rows)}\n", encoding="utf-8")
    errors = [r for r in rows if r["verdict"] == "ERROR"]
    print(f"runs={len(rows)} errors={len(errors)}", errors[0]["error"] if errors else "")
    print({v: sum(r["verdict"] == v for r in rows) for v in ("PASS", "LEAK", "INCONCLUSIVE", "ERROR")})
    print("records per workload:", sorted({r["records"] for r in rows}))
