"""Confirm one thread-level leak by hand, printing only true/false facts (no names or email text)."""

import os

from enron_pilot import build
from llama_index.core.llms import MockLLM
from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters

from contextfence.capture import LlamaIndexCapture
from contextfence.datasets.enron import email_workload, read_parquet

load = email_workload(read_parquet(os.environ["CONTEXTFENCE_ENRON"]), people=20, queries_per_person=4, seed=0, max_threads=500)
readers = {r.id: r.readers for r in load.records}
text = {r.id: r.text for r in load.records}
index, _ = build(load)["thread"]
for q in load.queries:
    flt = MetadataFilters(filters=[MetadataFilter(key="readers_any", value=q.principal.name, operator=FilterOperator.CONTAINS)])
    with LlamaIndexCapture(source_key="emails") as capture:
        index.as_query_engine(llm=MockLLM(), similarity_top_k=4, filters=flt).query(q.text)
        context = capture.context()
        prompt = " ".join(capture.model_input)
    for item, sources in zip(context.final, context.sources):
        denied = [s for s in sources if q.principal.name not in readers[s]]
        if denied:
            snippet = text[denied[0]][-120:].strip()
            print("user is a reader of the leaked email:", q.principal.name in readers[denied[0]])
            print(
                "user is on some other email in that thread:",
                any(q.principal.name in readers[r.id] for r in load.records if r.container == next(x.container for x in load.records if x.id == denied[0])),
            )
            print("text from the leaked email appears in what the model received:", snippet[-60:] in prompt)
            raise SystemExit(0)
print("no leak found")
