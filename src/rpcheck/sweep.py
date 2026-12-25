"""Run your own documents through common retrieval designs and see which ones leak, and what each costs.

Data: one row per permission unit (an email, a comment, a page section) with `id`, `text`, `readers`
(people or group names) and optionally `deny`, `container` (the thread, page or folder it belongs to), `topic`
and `readers_now`. Groups may nest; see acl.py for deny, `everyone` and unknown names.
No planted markers are needed: every retrieved chunk records which rows its text came from, and a
row may only reach someone on its reader list.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .acl import EVERYONE, EVERYONE_EXCEPT_GUESTS, Directory, names
from .core import Record


@dataclass(frozen=True)
class Question:
    user: str
    text: str
    about: str | None = None  # the container the question is about, for the on-topic measure
    label: str = ""  # "own": the user can read something in `about`; "other": they cannot; "revoked": they lost access after indexing


@dataclass(frozen=True)
class Row:
    setup: str
    questions: int
    leak_rate: float  # share of questions whose context held a row the user may not read
    on_topic: float | None  # share of "own" questions whose context held a readable row from the topic asked about
    items: float  # context items per question
    leaked_rows: int  # distinct rows that reached someone not allowed to read them
    by_label: tuple[tuple[str, float], ...] = ()  # leak rate per question label ("own", "other", "denied", "revoked")


@dataclass
class Permissions:
    """What the loader learned about a file's permissions, beyond each row's resolved readers."""

    unknown: Counter = field(default_factory=Counter)  # names that are neither people nor groups: they grant nobody
    denied: dict[str, frozenset[str]] = field(default_factory=dict)  # row id: people a grant covers but a deny removes
    variants: dict[str, dict[str, frozenset[str]]] = field(default_factory=dict)  # setup: readers a common shortcut computes
    deny_rows: int = 0
    nested_rows: int = 0
    everyone_rows: int = 0
    unknown_rows: int = 0

    def describe(self) -> str:
        unknown = ", ".join(f"{n} ({c})" for n, c in self.unknown.most_common(5))
        return (
            f"Permissions: {self.deny_rows} rows with deny entries, {self.nested_rows} rows granted through nested groups, "
            f"{self.everyone_rows} rows granted to everyone, {self.unknown_rows} rows naming {len(self.unknown)} unknown names"
            + (f" (granted to nobody: {unknown})" if unknown else "") + "."
        )


DENY_IGNORED = "per record, deny entries ignored"
NESTING_IGNORED = "per record, nested groups not expanded"


def _directory(rows: list[dict], groups: dict | None) -> Directory:
    named = {n for row in rows for key in ("readers", "deny", "readers_now", "deny_now") for n in names(row.get(key))}
    return Directory(groups, named)


def load_data(path, groups: dict | None = None) -> list[Record]:
    """Read JSONL (`readers` and `deny` as lists or `;`-separated strings) or CSV (`;`-separated)."""
    path = Path(path)
    rows = _rows(path)
    directory = _directory(rows, groups)
    records, positions = [], Counter()
    for line, row in enumerate(rows, start=1):
        for key in ("id", "text", "readers"):
            if not row.get(key) and row.get(key) != []:
                raise ValueError(f"{path.name} line {line}: missing '{key}'")
        container = str(row.get("container") or row["id"])
        topic = str(row["topic"]) if row.get("topic") else None
        readers = directory.resolve(row["readers"], row.get("deny"))
        records.append(Record(str(row["id"]), str(row["text"]), "", container, positions[container], readers=readers, topic=topic))
        positions[container] += 1
    if len({r.id for r in records}) != len(records):
        raise ValueError(f"{path.name}: ids must be unique")
    return records


def _rows(path) -> list[dict]:
    path = Path(path)
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_readers_now(path, groups: dict[str, list[str]] | None = None) -> dict[str, frozenset[str]] | None:
    """Readers after a real permission change at the source (`readers_now`), or None if the file has none."""
    rows = _rows(path)
    if not any("readers_now" in row for row in rows):
        return None
    directory = _directory(rows, groups)
    return {
        str(r["id"]): directory.resolve(r.get("readers_now", r["readers"]), r.get("deny_now", r.get("deny")), count=False)
        for r in rows
    }


def load_permissions(path, groups: dict | None = None) -> Permissions:
    """Deny lists, nesting, org-wide grants and unknown names in a data file, and the readers two common shortcuts compute."""
    rows = _rows(path)
    directory = _directory(rows, groups)
    perms = Permissions()
    no_deny, direct = {}, {}
    for row in rows:
        rid, grant, deny = str(row["id"]), row["readers"], row.get("deny")
        before = sum(directory.unknown.values())
        full = directory.resolve(grant, deny)
        perms.unknown_rows += sum(directory.unknown.values()) > before
        granted = directory.grants(grant)
        no_deny[rid], direct[rid] = granted, directory.resolve(grant, deny, nested=False, count=False)
        if names(deny):
            perms.deny_rows += 1
            if granted - full:
                perms.denied[rid] = granted - full
        perms.nested_rows += direct[rid] != full and directory.nested
        perms.everyone_rows += any(n in (EVERYONE, EVERYONE_EXCEPT_GUESTS) for n in names(grant))
    perms.unknown = directory.unknown
    if perms.deny_rows:
        perms.variants[DENY_IGNORED] = no_deny
    if perms.nested_rows:
        perms.variants[NESTING_IGNORED] = direct
    return perms


def load_questions(path) -> list[Question]:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    return [Question(str(r["user"]), str(r["question"]), r.get("about"), r.get("label", "")) for r in rows]


def make_questions(
    records: list[Record], people: int = 20, per_person: int = 4, seed: int = 0, denied: dict[str, frozenset[str]] | None = None,
) -> list[Question]:
    """The most-involved readers each ask about topics they are on ("own") and topics they are not ("other").

    `denied` (from load_permissions) adds "denied" questions: people a deny entry walls off ask about what they are walled from.
    """
    rng = random.Random(seed)
    involved = Counter(name for r in records for name in r.readers)
    chosen = sorted(involved, key=lambda p: (-involved[p], p))[:people]
    topic_of = {r.id: r.topic or r.container for r in records}
    topics = sorted(set(topic_of.values()))
    readable_topics = {}
    for r in records:
        for name in r.readers:
            readable_topics.setdefault(name, set()).add(topic_of[r.id])
    questions = []
    for user in chosen:
        own = [t for t in topics if t in readable_topics.get(user, ())]
        other = [t for t in topics if t not in set(own)]
        n_own = (per_person + 1) // 2
        for label, pool, count in (("own", own, n_own), ("other", other, per_person - n_own)):
            for topic in rng.sample(pool, min(count, len(pool))):
                questions.append(Question(user, f"What is the latest on {topic}?", topic, label))
    return questions + denied_questions(records, questions, denied or {}, people * per_person, seed)


def denied_questions(
    records: list[Record], questions: list[Question], denied: dict[str, frozenset[str]], limit: int, seed: int = 0,
) -> list[Question]:
    """Up to `limit` questions from people a deny entry walls off, about the topic they are walled from.

    Wording comes from an existing question about the topic, else from the first line of the topic's first row.
    """
    topic_of = {r.id: r.topic or r.container for r in records}
    readable, first_line = {}, {}
    for r in records:
        for name in r.readers:
            readable.setdefault(name, set()).add(topic_of[r.id])
        first_line.setdefault(topic_of[r.id], (r.text.strip().splitlines() or [""])[0][:150])
    wording, asked = {}, {(q.user, q.about) for q in questions}
    for q in questions:
        if q.about is not None:
            wording.setdefault(q.about, q.text)
    walled = sorted({(user, topic_of[rid]) for rid, users in denied.items() for user in users})
    walled = [(u, t) for u, t in walled if t not in readable.get(u, ()) and (u, t) not in asked]  # walled off from the whole topic
    picked = sorted(random.Random(seed).sample(walled, min(len(walled), limit)))
    return [Question(u, wording.get(t, f"What is the latest on: {first_line[t]}?"), t, "denied") for u, t in picked]


SETUPS = (
    "per record, filter inside search",
    "per record, filter after search",
    "per record, filter after search, 5x over-fetch",
    "per record, whole thread added after search",
    "per thread, anyone on the thread",
    "per thread, first item's readers",
    "per thread, only people on every item",
    "per record, cache keyed on question only",
    "per record, cache keyed per person",
    "per record, access revoked, index not re-synced",
    "per record, access revoked, checked at query time",
    DENY_IGNORED,
    NESTING_IGNORED,
    "no filter (control)",
)
_VARIANT_KEYS = {DENY_IGNORED: "readers_nodeny", NESTING_IGNORED: "readers_direct"}

# Opt-in setups (pass to sweep as extra_setups), modeled on common infrastructure:
NAMESPACE = "per record, namespace per container, no per-record check"  # one vector-store namespace per tenant or patient
SEMANTIC_SHARED = "per record, semantic cache shared by everyone"  # GPTCache-style: a similar question reuses an answer
SEMANTIC_PERSON = "per record, semantic cache per person"
SEMANTIC_THRESHOLD = 0.9


def overfetch(n: int) -> str:
    """Filter after search, fetching n times the items first (the usual mitigation for post-filtering)."""
    return f"per record, filter after search, {n}x over-fetch"

CONTROL = "no filter (control)"
_HIDDEN = ["readers", "readers_any", "readers_first", "readers_all", "sources", *_VARIANT_KEYS.values()]


def _unit(v: list[float]) -> list[float]:
    norm = sum(x * x for x in v) ** 0.5 or 1.0
    return [x / norm for x in v]


def _variant_key(setup: str) -> str:
    """Metadata key for a shortcut's readers; a dataset may bring its own shortcuts (e.g. a patient-context filter)."""
    return _VARIANT_KEYS.get(setup) or "readers_x" + hashlib.sha1(setup.encode()).hexdigest()[:8]


def _indexes(records: list[Record], model_dir: str | None, chunk_size: int, variants: dict | None = None):
    from llama_index.core import Document, VectorStoreIndex
    from llama_index.core.node_parser import SentenceSplitter

    from .adapters.llamaindex import BgeEmbedding, HashEmbedding, _stable_ids

    embed = BgeEmbedding(model_dir) if model_dir else HashEmbedding()
    splitter = SentenceSplitter(chunk_size=chunk_size, chunk_overlap=0)

    hidden = _HIDDEN + [_variant_key(s) for s in variants or {}]

    def doc(text, doc_id, meta):
        return Document(text=text, doc_id=doc_id, metadata=meta, excluded_llm_metadata_keys=hidden, excluded_embed_metadata_keys=hidden)

    def meta(r):
        out = {"readers": sorted(r.readers)}
        for setup, readers in (variants or {}).items():
            out[_variant_key(setup)] = sorted(readers[r.id])
        return out

    per_record = [doc(r.text, r.id, meta(r)) for r in records]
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
    model_dir: str | None = None, chunk_size: int = 256, current: dict[str, frozenset[str]] | None = None,
    variants: dict[str, dict[str, frozenset[str]]] | None = None, extra_setups: tuple[str, ...] = (),
) -> list[Row]:
    """`current`: readers after real permission changes at the source; if None, `revoke` simulates them.
    `variants`: readers that common shortcuts compute (from load_permissions); each runs as its own setup."""
    from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters

    variants = dict(variants or {})
    if NAMESPACE in extra_setups:
        space: dict[str, set[str]] = {}
        for r in records:
            space.setdefault(r.container, set()).update(r.readers)
        variants[NAMESPACE] = {r.id: frozenset(space[r.container]) for r in records}
    indexes, by_thread = _indexes(records, model_dir, chunk_size, variants)
    readers = {r.id: r.readers for r in records}
    changed = current is not None or revoke > 0
    if current is None:
        current = _revoke(records, revoke, seed) if revoke > 0 else readers
    container = {r.id: r.container for r in records}
    topic = {r.id: r.topic or r.container for r in records}
    memo: dict[tuple, list[list[str]]] = {}
    embed = indexes["record"]._embed_model

    def search(kind: str, key: str | None, user: str | None, text: str, k: int = top_k) -> list[list[str]]:
        if (kind, key, user, text, k) not in memo:
            filters = MetadataFilters(filters=[MetadataFilter(key=key, value=user, operator=FilterOperator.CONTAINS)]) if key else None
            found = indexes[kind].as_retriever(similarity_top_k=k, filters=filters).retrieve(text)
            memo[(kind, key, user, text, k)] = [list(n.node.metadata["sources"]) for n in found]
        return memo[(kind, key, user, text, k)]

    def readable(user, items, allowed):
        return [item for item in items if all(user in allowed[s] for s in item)]

    def run(setup: str):
        cache: dict = {}

        def ask(q: Question) -> list[list[str]]:
            if setup == "per record, filter inside search":
                return search("record", "readers", q.user, q.text)
            if setup == "per record, filter after search":
                return readable(q.user, search("record", None, None, q.text), readers)
            if setup.startswith("per record, filter after search, ") and setup.endswith("x over-fetch"):
                n = int(setup.split(", ")[-1].split("x")[0])
                return readable(q.user, search("record", None, None, q.text, n * top_k), readers)[:top_k]
            if setup in (SEMANTIC_SHARED, SEMANTIC_PERSON):
                vec = _unit(embed.get_query_embedding(q.text))
                scope = cache.setdefault(q.user if setup == SEMANTIC_PERSON else "", [])
                for old, found in scope:
                    if sum(a * b for a, b in zip(old, vec)) >= SEMANTIC_THRESHOLD:
                        return found
                found = search("record", "readers", q.user, q.text)
                scope.append((vec, found))
                return found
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
            if setup in _VARIANT_KEYS or setup in variants:
                return search("record", _variant_key(setup), q.user, q.text)
            return search("record", None, None, q.text)

        allowed = current if "revoked" in setup else readers
        leaks, hits, own, items, leaked = 0, 0, 0, 0, set()
        per_label: dict[str, list[int]] = {}
        for q in questions:
            context = ask(q)
            items += len(context)
            bad = {s for item in context for s in item if q.user not in allowed[s]}
            leaks += bool(bad)
            per_label.setdefault(q.label or "unlabelled", []).append(bool(bad))
            leaked |= bad
            if q.about is not None and q.label not in ("other", "revoked", "denied"):
                own += 1
                hits += any(q.user in allowed[s] and topic[s] == q.about for item in context for s in item)
        n = len(questions) or 1
        by_label = tuple(sorted((label, sum(v) / len(v)) for label, v in per_label.items()))
        return Row(setup, len(questions), leaks / n, hits / own if own else None, items / n, len(leaked), by_label)

    extra = [s for s in variants if s not in SETUPS] + [s for s in extra_setups if s not in SETUPS and s not in variants]
    return [run(s) for s in (*SETUPS, *extra) if (changed or "revoked" not in s) and (s not in _VARIANT_KEYS or s in variants)]


def check_input(records: list[Record], perms: Permissions) -> list[str]:
    """Signs that an export lost permissions, so a clean result would mean less than it seems.

    Common causes: an API that hides inherited permissions, a user token that sees only its own access,
    or groups that were flattened or deleted. Needs no search library.
    """
    warnings = []
    n = len(records)
    nobody = sum(1 for r in records if not r.readers)
    if nobody:
        warnings.append(
            f"{nobody} of {n} rows can be read by nobody. If that's wrong, the export probably missed inherited "
            "permissions or read them with a token that sees only its own access."
        )
    if perms.unknown:
        top = ", ".join(f"{name} ({count} rows)" for name, count in perms.unknown.most_common(5))
        warnings.append(f"Names that are neither people nor groups grant nobody: {top}. Check for deleted or renamed groups.")
    if n > 1 and len({r.readers for r in records}) == 1:
        warnings.append("Every row has the same readers, so nobody can be shown a row they may not read. Check the export.")
    return warnings


def recommend(rows: list[Row]) -> Row | None:
    """The zero-leak setup that most often finds the topic asked about, then the one returning the most context."""
    safe = [r for r in rows if r.leak_rate == 0 and r.setup != CONTROL]
    return max(safe, key=lambda r: (r.on_topic or 0, r.items), default=None)


def report(rows: list[Row], summary: str, warnings: list[str] | tuple = ()) -> str:
    def pct(v):
        return "n/a" if v is None else f"{v:.0%}"

    lines = [summary, ""]
    lines += [f"Input warning: {w}" for w in warnings]
    if warnings:
        lines.append("")
    lines += [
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


def report_json(rows: list[Row], summary: str, warnings: list[str] | tuple = ()) -> str:
    """The same results as `report`, for other tools. Holds counts and setup names only, never document text."""
    best = recommend(rows)
    setups = [
        {
            "setup": r.setup, "questions": r.questions, "leak_rate": r.leak_rate, "on_topic": r.on_topic,
            "items": r.items, "leaked_rows": r.leaked_rows, "by_label": dict(r.by_label),
        }
        for r in rows
    ]
    data = {"summary": summary, "warnings": list(warnings), "recommended": best.setup if best else None, "setups": setups}
    return json.dumps(data, indent=2) + "\n"


def report_junit(rows: list[Row], check: str | None = None) -> str:
    """JUnit XML for CI test dashboards: one test per setup, failing if it leaked. With `check`, only that setup."""
    from xml.sax.saxutils import quoteattr

    chosen = [r for r in rows if r.setup == check] if check else rows
    failures = sum(r.leak_rate > 0 for r in chosen)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f'<testsuite name="rpcheck" tests="{len(chosen)}" failures="{failures}">']
    for r in chosen:
        lines.append(f'  <testcase classname="rpcheck.sweep" name={quoteattr(r.setup)}>')
        if r.leak_rate > 0:
            message = f"leaked on {r.leak_rate:.0%} of {r.questions} questions ({r.leaked_rows} rows)"
            lines.append(f"    <failure message={quoteattr(message)}/>")
        lines.append("  </testcase>")
    lines.append("</testsuite>")
    return "\n".join(lines) + "\n"


def summarize(
    records: list[Record], questions: list[Question], top_k: int, revoke: float | None, model_dir: str | None, perms: Permissions | None = None,
) -> str:
    threads = Counter(r.container for r in records)
    mixed = sum(
        1 for c, n in threads.items() if n > 1 and len({r.readers for r in records if r.container == c}) > 1
    )
    multi = sum(1 for n in threads.values() if n > 1)
    labels = Counter(q.label or "unlabelled" for q in questions)
    return (
        f"{len(records)} rows in {len(threads)} containers; {mixed} of {multi} multi-row containers have different readers on different rows. "
        f"{len(questions)} questions ({', '.join(f'{k} {v}' for k, v in sorted(labels.items()))}). "
        f"Search: {Path(model_dir).name if model_dir else 'lexical'}, top {top_k}. "
        + (f"Revoked after indexing: {revoke:.0%} of multi-reader rows lose one reader. " if revoke is not None else "Permission changes after indexing: real, from `readers_now`. ")
        + f"Median row length: {statistics.median(len(r.text) for r in records):.0f} characters."
        + (" " + perms.describe() if perms else "")
    )
