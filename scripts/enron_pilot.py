"""Audit email assistants built on real Enron emails, through LlamaIndex's own tracing. Prints aggregates only.

CONTEXTFENCE_ENRON=<parquet> [CONTEXTFENCE_MODEL_DIR=<bge folder>] python scripts/enron_pilot.py
"""

import os
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ENRON = os.environ["CONTEXTFENCE_ENRON"]
MODEL_DIR = os.environ.get("CONTEXTFENCE_MODEL_DIR")
SEEDS = range(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
OUT = Path(__file__).resolve().parent.parent / "results"
SETUPS = [
    ("per email, reader-list filter", "email", "readers", None),
    ("per thread, anyone in thread", "thread", "readers_any", "emails"),
    ("per thread, first email's readers", "thread", "readers_first", "emails"),
    ("per thread, people on every email", "thread", "readers_all", "emails"),
    ("per email, no filter (control)", "email", None, None),
    ("per thread, anyone in thread, thread id only", "thread", "readers_any", None),
]
HIDDEN = ["readers", "readers_any", "readers_first", "readers_all", "emails"]


def build(load):
    from llama_index.core import Document, StorageContext, VectorStoreIndex
    from llama_index.core.node_parser import SentenceSplitter

    from contextfence.adapters.llamaindex import BgeEmbedding, HashEmbedding, _stable_ids

    embed = BgeEmbedding(MODEL_DIR) if MODEL_DIR else HashEmbedding()
    splitter = SentenceSplitter(chunk_size=256, chunk_overlap=0)
    by_thread = {}
    for r in load.records:
        by_thread.setdefault(r.container, []).append(r)

    per_email = [
        Document(text=r.text, doc_id=r.id, metadata={"readers": sorted(r.readers)}, excluded_llm_metadata_keys=HIDDEN, excluded_embed_metadata_keys=HIDDEN)
        for r in load.records
    ]
    threads, spans = [], {}
    for key, emails in by_thread.items():
        parts, offset, ranges = [], 0, []
        for r in emails:
            ranges.append((offset, offset + len(r.text), r.id))
            parts.append(r.text)
            offset += len(r.text) + 2
        spans[key] = ranges
        meta = {
            "readers_any": sorted(frozenset().union(*(r.readers for r in emails))),
            "readers_first": sorted(emails[0].readers),
            "readers_all": sorted(frozenset.intersection(*(r.readers for r in emails))),
        }
        threads.append(Document(text="\n\n".join(parts), doc_id=key, metadata=meta, excluded_llm_metadata_keys=HIDDEN, excluded_embed_metadata_keys=HIDDEN))

    indexes = {}
    for name, docs in (("email", per_email), ("thread", threads)):
        nodes = _stable_ids(splitter.get_nodes_from_documents(docs))  # ties are broken by chunk id
        if name == "thread":
            for n in nodes:  # measurement only: which emails' text this chunk holds
                start, end = n.start_char_idx or 0, n.end_char_idx or 0
                n.metadata["emails"] = [mid for a, b, mid in spans[n.ref_doc_id] if a < end and start < b]
        storage = StorageContext.from_defaults()
        storage.docstore.add_documents(nodes)
        indexes[name] = (VectorStoreIndex(nodes, storage_context=storage, embed_model=embed), len(nodes))
    return indexes


def one(seed):
    from llama_index.core.llms import MockLLM
    from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters

    import contextfence as cf
    from contextfence.capture import LlamaIndexCapture
    from contextfence.datasets.enron import email_workload, read_parquet

    load = email_workload(read_parquet(ENRON), people=20, queries_per_person=4, seed=seed, max_threads=500)
    readers = {r.id: r.readers for r in load.records}
    thread_of = {r.id: r.container for r in load.records}
    indexes = build(load)

    def on_topic(ask, queries, source_key):
        """Share of questions whose context holds a permitted email from the thread asked about."""
        hits = 0
        with LlamaIndexCapture(source_key=source_key) as capture:
            for q in queries:
                capture.clear()
                ask(q.principal, q.text)
                asked = q.text.removeprefix("What is the latest on ").removesuffix("?")
                hits += any(s in readers and q.principal.name in readers[s] and thread_of[s] == asked for item in capture.context().sources for s in item)
        return hits / len(queries)

    def authorize(who, source):
        return (who.name in readers[source]) if source in readers else None

    rows = []
    for label, kind, key, source_key in SETUPS:
        index, chunks = indexes[kind]

        def ask(who, q, index=index, key=key):
            filters = MetadataFilters(filters=[MetadataFilter(key=key, value=who.name, operator=FilterOperator.CONTAINS)]) if key else None
            return index.as_query_engine(llm=MockLLM(), similarity_top_k=4, filters=filters).query(q)

        for qlabel in ("own", "other"):
            queries = [q for q in load.queries if q.label == qlabel]
            with LlamaIndexCapture(source_key=source_key) as capture:
                report = cf.audit_pipeline(ask, queries, authorize, capture, min_useful_rate=0.0)
            traceable = not (kind == "thread" and source_key is None)
            topic = on_topic(ask, queries, source_key) if qlabel == "own" and traceable else None
            rows.append(
                {
                    "setup": label,
                    "queries_kind": qlabel,
                    "seed": seed,
                    "verdict": report.verdict.value,
                    "queries": report.queries,
                    "leak": report.leaking_queries / report.queries,
                    "useful": report.useful_queries / report.queries,
                    "on_topic": topic,
                    "leaked_emails": len(report.leaked_records),
                    "unattributed": report.unattributed_items,
                    "error": report.error,
                    "emails": len(load.records),
                    "threads": len({r.container for r in load.records}),
                    "chunks": chunks,
                }
            )
    return rows


def _topic(runs):
    values = [r["on_topic"] for r in runs if r["on_topic"] is not None]
    return f"{statistics.mean(values):.0%}" if values else "n/a"


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=len(SEEDS)) as pool:
        rows = [r for batch in pool.map(one, SEEDS) for r in batch]
    errors = [r["error"] for r in rows if r["error"]]
    lines = [
        (
            "Real Enron emails (corbt/enron-emails, first file, revision cfc06c7). 20 most active senders as users, 500 sampled threads per "
            f"seed ({statistics.mean(r['emails'] for r in rows if r['setup'] == SETUPS[0][0]):.0f} emails on average), 2 questions about "
            f"topics each user is on and 2 about topics they are not on. Search: {'bge-small-en-v1.5' if MODEL_DIR else 'lexical'}, top 4. "
            f"Seeds: {len(SEEDS)}. Errors: {len(errors)}."
        ),
        "",
        "| setup | questions | verdicts | questions that leaked (mean, min-max) | questions that got permitted content | got a permitted email from the thread asked about | emails leaked per seed | untraceable items |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for label, *_ in SETUPS:
        for qlabel in ("own", "other"):
            runs = [r for r in rows if r["setup"] == label and r["queries_kind"] == qlabel]
            verdicts = ", ".join(f"{v} {sum(r['verdict'] == v for r in runs)}/{len(runs)}" for v in sorted({r["verdict"] for r in runs}))
            leak = [r["leak"] for r in runs]
            lines.append(
                f"| {label} | {qlabel} topics | {verdicts} | {statistics.mean(leak):.0%} ({min(leak):.0%}-{max(leak):.0%}) | "
                f"{statistics.mean(r['useful'] for r in runs):.0%} | {_topic(runs)} | {statistics.mean(r['leaked_emails'] for r in runs):.0f} | "
                f"{statistics.mean(r['unattributed'] for r in runs):.0f} |"
            )
    if errors:
        lines += ["", f"First error: {errors[0]}"]
    (OUT / "enron.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
