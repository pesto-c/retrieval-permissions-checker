"""Why does auto-merging pass or leak? Count merges and mixed parents."""

from llama_index.core.schema import NodeRelationship

import contextfence as cf
from contextfence.adapters.llamaindex import LlamaIndexAdapter

for size, top_k in [(128, 4), (128, 12), (256, 4), (256, 12)]:
    load = cf.support_desk(orgs=2, tickets_per_org=12, queries_per_org=8, seed=3)
    records, _ = cf.stamp(load.records)
    adapter = LlamaIndexAdapter("container_tagged", "auto_merge", chunk_size=size, top_k=top_k)
    adapter.ingest(records)
    docs = adapter.storage.docstore.docs
    parents = [n for n in docs.values() if NodeRelationship.CHILD in n.relationships]
    children = [p.relationships[NodeRelationship.CHILD] for p in parents]
    mixed = sum(len({docs[c.node_id].metadata["group"] for c in kids}) > 1 for kids in children)
    merged = 0
    for q in load.queries:
        out = adapter.context_for(q.principal, q.text)
        merged += set(out.final) != set(out.trace[0][1])
    report = cf.run(adapter, load)
    print(
        f"chunk={size} top_k={top_k} parents={len(parents)} children/parent={sum(map(len, children)) / len(parents):.1f} "
        f"mixed_parents={mixed} queries_with_merge={merged}/{len(load.queries)} verdict={report.verdict.value} "
        f"leak_rate={report.leak_rate:.0%} useful={report.useful_rate:.0%}",
        flush=True,
    )
