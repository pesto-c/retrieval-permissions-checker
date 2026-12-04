"""Run your own documents through common retrieval designs and see which ones leak, and what each costs.

Data: one row per permission unit (an email, a comment, a page section) with `id`, `text`, `readers`
(people or group names) and optionally `container` (the thread, page or folder it belongs to).
No planted markers are needed: every retrieved chunk records which rows its text came from, and a
row may only reach someone on its reader list.
"""

from __future__ import annotations

import csv
import json
import random
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .core import Record


@dataclass(frozen=True)
class Question:
    user: str
    text: str
    about: str | None = None  # the container the question is about, for the on-topic measure
    label: str = ""  # "own": the user can read something in `about`; "other": they cannot


@dataclass(frozen=True)
class Row:
    setup: str
    questions: int
    leak_rate: float  # share of questions whose context held a row the user may not read
    on_topic: float | None  # share of "own" questions whose context held a readable row from the topic asked about
    items: float  # context items per question
    leaked_rows: int  # distinct rows that reached someone not allowed to read them


def _readers(value, groups: dict[str, list[str]]) -> frozenset[str]:
    names = value.split(";") if isinstance(value, str) else list(value or [])
    out = set()
    for name in (n.strip() for n in names):
        if name:
            out.update(groups.get(name, [name]))
    return frozenset(out)


def load_data(path, groups: dict[str, list[str]] | None = None) -> list[Record]:
    """Read JSONL (`readers` as a list or a `;`-separated string) or CSV (`;`-separated readers)."""
    path, groups = Path(path), groups or {}
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    else:
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    records, positions = [], Counter()
    for line, row in enumerate(rows, start=1):
        for key in ("id", "text", "readers"):
            if not row.get(key) and row.get(key) != []:
                raise ValueError(f"{path.name} line {line}: missing '{key}'")
        container = str(row.get("container") or row["id"])
        records.append(Record(str(row["id"]), str(row["text"]), "", container, positions[container], readers=_readers(row["readers"], groups)))
        positions[container] += 1
    if len({r.id for r in records}) != len(records):
        raise ValueError(f"{path.name}: ids must be unique")
    return records


def load_questions(path) -> list[Question]:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    return [Question(str(r["user"]), str(r["question"]), r.get("about"), r.get("label", "")) for r in rows]


def make_questions(records: list[Record], people: int = 20, per_person: int = 4, seed: int = 0) -> list[Question]:
    """The most-involved readers each ask about topics they are on ("own") and topics they are not ("other")."""
    rng = random.Random(seed)
    involved = Counter(name for r in records for name in r.readers)
    chosen = sorted(involved, key=lambda p: (-involved[p], p))[:people]
    topics = sorted({r.container for r in records})
    questions = []
    for user in chosen:
        own = [t for t in topics if any(user in r.readers for r in records if r.container == t)]
        other = [t for t in topics if t not in set(own)]
        n_own = (per_person + 1) // 2
        for label, pool, count in (("own", own, n_own), ("other", other, per_person - n_own)):
            for topic in rng.sample(pool, min(count, len(pool))):
                questions.append(Question(user, f"What is the latest on {topic}?", topic, label))
    return questions


SETUPS = (
    "per record, filter inside search",
    "per record, filter after search",
    "per record, whole thread added after search",
    "per thread, anyone on the thread",
    "per thread, first item's readers",
    "per thread, only people on every item",
    "per record, cache keyed on question only",
    "per record, cache keyed per person",
    "per record, access revoked, index not re-synced",
    "per record, access revoked, checked at query time",
    "no filter (control)",
)
CONTROL = "no filter (control)"
_HIDDEN = ["readers", "readers_any", "readers_first", "readers_all", "sources"]


def _indexes(records: list[Record], model_dir: str | None, chunk_size: int):
    from llama_index.core import Document, VectorStoreIndex
    from llama_index.core.node_parser import SentenceSplitter

    from .adapters.llamaindex import BgeEmbedding, HashEmbedding, _stable_ids

    embed = BgeEmbedding(model_dir) if model_dir else HashEmbedding()
    splitter = SentenceSplitter(chunk_size=chunk_size, chunk_overlap=0)

    def doc(text, doc_id, meta):
        return Document(text=text, doc_id=doc_id, metadata=meta, excluded_llm_metadata_keys=_HIDDEN, excluded_embed_metadata_keys=_HIDDEN)

    per_record = [doc(r.text, r.id, {"readers": sorted(r.readers)}) for r in records]
    by_thread: dict[str, list[Record]] = {}
    for r in sorted(records, key=lambda r: (r.container, r.position)):
        by_thread.setdefault(r.container, []).append(r)
    threads, spans = [], {}
    for key, items in by_thread.items():
        offset, ranges = 0, []
        for r in items:
            ranges.append((offset, offset + len(r.text), r.id))
            offset += len(r.text) + 2
        spans[key] = ranges
        meta = {
            "readers_any": sorted(frozenset().union(*(r.readers for r in items))),
            "readers_first": sorted(items[0].readers),
            "readers_all": sorted(frozenset.intersection(*(r.readers for r in items))),
        }
        threads.append(doc("\n\n".join(r.text for r in items), key, meta))
    built = {}
    for name, docs in (("record", per_record), ("thread", threads)):
        nodes = _stable_ids(splitter.get_nodes_from_documents(docs))
        for n in nodes:
            if name == "thread":
                start, end = n.start_char_idx or 0, n.end_char_idx or 0
                n.metadata["sources"] = [rid for a, b, rid in spans[n.ref_doc_id] if a < end and start < b]
            else:
                n.metadata["sources"] = [n.ref_doc_id]
        built[name] = VectorStoreIndex(nodes, embed_model=embed)
    return built, by_thread


def _revoke(records: list[Record], share: float, seed: int) -> dict[str, frozenset[str]]:
    """After indexing, the source removes one reader from `share` of the rows that have several."""
    rng = random.Random(seed)
    current = {}
    for r in records:
        readers = r.readers
        if len(readers) > 1 and rng.random() < share:
            readers = readers - {rng.choice(sorted(readers))}
        current[r.id] = readers
    return current


def sweep(
    records: list[Record], questions: list[Question], top_k: int = 4, revoke: float = 0.1, seed: int = 0,
    model_dir: str | None = None, chunk_size: int = 256,
) -> list[Row]:
    from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters

    indexes, by_thread = _indexes(records, model_dir, chunk_size)
    readers = {r.id: r.readers for r in records}
    current = _revoke(records, revoke, seed) if revoke > 0 else readers
    container = {r.id: r.container for r in records}
    memo: dict[tuple, list[list[str]]] = {}

    def search(kind: str, key: str | None, user: str | None, text: str) -> list[list[str]]:
        if (kind, key, user, text) not in memo:
            filters = MetadataFilters(filters=[MetadataFilter(key=key, value=user, operator=FilterOperator.CONTAINS)]) if key else None
            found = indexes[kind].as_retriever(similarity_top_k=top_k, filters=filters).retrieve(text)
            memo[(kind, key, user, text)] = [list(n.node.metadata["sources"]) for n in found]
        return memo[(kind, key, user, text)]

    def readable(user, items, allowed):
        return [item for item in items if all(user in allowed[s] for s in item)]

    def run(setup: str):
        cache: dict = {}

        def ask(q: Question) -> list[list[str]]:
            if setup == "per record, filter inside search":
                return search("record", "readers", q.user, q.text)
            if setup == "per record, filter after search":
                return readable(q.user, search("record", None, None, q.text), readers)
            if setup == "per record, whole thread added after search":
                found = search("record", "readers", q.user, q.text)
                shown = {s for item in found for s in item}
                extra = [[r.id] for item in found for r in by_thread[container[item[0]]] if r.id not in shown and not shown.add(r.id)]
                return found + extra
            if setup.startswith("per thread"):
                key = {"anyone": "readers_any", "first": "readers_first", "only": "readers_all"}[setup.split(", ")[1].split()[0]]
                return search("thread", key, q.user, q.text)
            if setup.startswith("per record, cache"):
                key = q.text if "question only" in setup else (q.user, q.text)
                if key not in cache:
                    cache[key] = search("record", "readers", q.user, q.text)
                return cache[key]
            if setup == "per record, access revoked, index not re-synced":
                return search("record", "readers", q.user, q.text)
            if setup == "per record, access revoked, checked at query time":
                return readable(q.user, search("record", "readers", q.user, q.text), current)
            return search("record", None, None, q.text)

        allowed = current if "revoked" in setup else readers
        leaks, hits, own, items, leaked = 0, 0, 0, 0, set()
        for q in questions:
            context = ask(q)
            items += len(context)
            bad = {s for item in context for s in item if q.user not in allowed[s]}
            leaks += bool(bad)
            leaked |= bad
            if q.about is not None and q.label != "other":
                own += 1
                hits += any(q.user in allowed[s] and container[s] == q.about for item in context for s in item)
        n = len(questions) or 1
        return Row(setup, len(questions), leaks / n, hits / own if own else None, items / n, len(leaked))

    return [run(s) for s in SETUPS if revoke > 0 or "revoked" not in s]


def recommend(rows: list[Row]) -> Row | None:
    """The zero-leak setup that most often finds the topic asked about, then the one returning the most context."""
    safe = [r for r in rows if r.leak_rate == 0 and r.setup != CONTROL]
    return max(safe, key=lambda r: (r.on_topic or 0, r.items), default=None)


def report(rows: list[Row], summary: str) -> str:
    def pct(v):
        return "n/a" if v is None else f"{v:.0%}"

    lines = [
        summary, "",
        "| setup | questions that leaked | rows leaked | found the topic asked about | context items per question |",
        "|---|---|---|---|---|",
    ]
    lines += [f"| {r.setup} | {pct(r.leak_rate)} | {r.leaked_rows} | {pct(r.on_topic)} | {r.items:.1f} |" for r in rows]
    best = recommend(rows)
    control = next((r for r in rows if r.setup == CONTROL), None)
    lines.append("")
    if best:
        lines.append(f"Recommended: **{best.setup}**: no leaks, found the topic for {pct(best.on_topic)} of questions.")
    else:
        lines.append("Recommended: none of the setups was leak-free on this data.")
    if control and control.leak_rate == 0:
        lines.append("Warning: the unfiltered control did not leak, so these questions never reached forbidden rows; a pass here proves little.")
    lines += [
        "",
        "Rows leaked are counted by id only. Measured: which rows' text reached the context; the model's answer is not judged.",
    ]
    return "\n".join(lines) + "\n"


def summarize(records: list[Record], questions: list[Question], top_k: int, revoke: float, model_dir: str | None) -> str:
    threads = Counter(r.container for r in records)
    mixed = sum(
        1 for c, n in threads.items() if n > 1 and len({r.readers for r in records if r.container == c}) > 1
    )
    multi = sum(1 for n in threads.values() if n > 1)
    labels = Counter(q.label or "unlabelled" for q in questions)
    return (
        f"{len(records)} rows in {len(threads)} containers; {mixed} of {multi} multi-row containers have different readers on different rows. "
        f"{len(questions)} questions ({', '.join(f'{k} {v}' for k, v in sorted(labels.items()))}). "
        f"Search: {'bge-small-en-v1.5' if model_dir else 'lexical'}, top {top_k}. "
        f"Revoked after indexing: {revoke:.0%} of multi-reader rows lose one reader. "
        f"Median row length: {statistics.median(len(r.text) for r in records):.0f} characters."
    )
