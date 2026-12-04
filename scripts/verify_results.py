"""Two independent checks on results/matrix.json: read a real leak, and re-run a random sample."""

import json
import random
import re

from run_matrix import OUT, one

import contextfence as cf
from contextfence.adapters.llamaindex import LlamaIndexAdapter


def show_one_leak():
    load = cf.support_desk(3, 40, 30, seed=0)
    records, _ = cf.stamp(load.records, 0)
    adapter = LlamaIndexAdapter("container_tagged", "prev_next", top_k=2)
    adapter.ingest(records)
    for query in load.queries:
        if not query.principal.name.startswith("customer"):
            continue
        context = adapter.context_for(query.principal, query.text)
        before, after = (" ".join(texts) for texts in (context.trace[0][1], context.final))
        if "Internal note" in after:
            print("caller:", query.principal.name, "| query:", query.text)
            print("'Internal note' in search results:", "Internal note" in before, "| in final context:", True)
            note = after[after.index("Internal note") :]
            print("leaked text:", re.sub(r"\s*cf[0-9a-f]{12}", "", note)[:150])
            return
    raise SystemExit("no leak found by reading the text")


def rerun_sample(count=60):
    saved = json.loads((OUT / "matrix.json").read_text(encoding="utf-8"))["rows"]
    fields = ("verdict", "leaking_queries", "useful_queries", "chunks")
    different = hollow = 0
    for row in random.Random(1).sample(saved, count):
        task = tuple(row[k] for k in ("framework", "ingestion", "retrieval", "recheck", "size", "top_k"))
        again = one((task, row["seed"]))
        different += any(again[f] != row[f] for f in fields)
        hollow += again["verdict"] == "PASS" and bool(again["warnings"])
    print(f"re-ran {count} of {len(saved)} runs: {different} differ; {hollow} passes carry a 'not tested' warning")


if __name__ == "__main__":
    show_one_leak()
    rerun_sample()
    passes = [r for r in json.loads((OUT / "matrix.json").read_text(encoding="utf-8"))["rows"] if r["verdict"] == "PASS" and r["retrieval"] != "plain"]
    print(f"expansion setups that passed: {len(passes)}; of those, expansion never changed anything in {sum(r['changed_queries'] == 0 for r in passes)}")
