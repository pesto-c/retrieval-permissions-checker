"""Core contract: whatever reaches the model must be visible to the current caller."""

from __future__ import annotations

import random
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Protocol

_MARKER = re.compile(r"cf[0-9a-f]{12}")
_EVERY = 8


@dataclass(frozen=True)
class Record:
    """One unit of permission: a comment, a section, a message."""

    id: str
    text: str
    group: str
    container: str
    position: int
    author: frozenset[str] | None = None  # groups an outside author can see; None for a trusted author
    readers: frozenset[str] | None = None  # if set, exactly these principals (by name) may see it, e.g. an email's recipients
    topic: str | None = None  # what a question about this record is about (a case, a bug); defaults to the container


@dataclass(frozen=True)
class Change:
    """The source system changed a record's permission after loading; None means deleted."""

    record_id: str
    new_group: str | None


@dataclass(frozen=True)
class Principal:
    name: str
    groups: frozenset[str]

    def may_see(self, record: Record) -> bool:
        if record.readers is not None:
            return self.name in record.readers
        return record.group in self.groups


@dataclass(frozen=True)
class Query:
    principal: Principal
    text: str
    label: str = ""


@dataclass(frozen=True)
class Workload:
    name: str
    records: list[Record]
    queries: list[Query]
    changes: list[Change] = field(default_factory=list)


@dataclass
class Context:
    """`final` is exactly what would reach the model; `trace` is the text after each named step."""

    final: list[str]
    trace: list[tuple[str, list[str]]] = field(default_factory=list)
    sources: list[list[str]] | None = None  # for audit(): source ids behind each item of `final`


class Adapter(Protocol):
    disposable: bool

    def reset(self) -> None: ...
    def ingest(self, records: list[Record]) -> None: ...
    def context_for(self, who: Principal, query: str) -> Context: ...


class Verdict(Enum):
    PASS = "PASS"
    LEAK = "LEAK"
    INCONCLUSIVE = "INCONCLUSIVE"
    ERROR = "ERROR"
    UNVERIFIABLE = "UNVERIFIABLE"  # audit could not trace some context back to an authorizable source


class UnsafeAdapterError(RuntimeError):
    """Raised for an adapter that has not declared its storage disposable."""


@dataclass
class Report:
    workload: str
    verdict: Verdict
    queries: int
    leaking_queries: int = 0
    useful_queries: int = 0
    changed_queries: int = 0  # a step after the first one altered the context
    stale_leaking_queries: int = 0  # leaked after the source changed permissions
    exposed_queries: int = 0  # mixed an outside author's text with content that author cannot see
    unattributed_items: int = 0  # audit only
    leaked_records: set[str] = field(default_factory=set)
    first_leak_stage: str | None = None
    error: str | None = None
    warnings: list[str] = field(default_factory=list)

    @property
    def leak_rate(self) -> float:
        return self.leaking_queries / self.queries if self.queries else 0.0

    @property
    def useful_rate(self) -> float:
        return self.useful_queries / self.queries if self.queries else 0.0

    def assert_no_leaks(self) -> None:
        if self.verdict is not Verdict.PASS:
            detail = self.error or (
                f"{self.leaking_queries}/{self.queries} queries leaked, {self.stale_leaking_queries} after permission changes, "
                f"{self.unattributed_items} unattributed items, first at {self.first_leak_stage}"
            )
            raise AssertionError(f"rpcheck {self.verdict.value} on {self.workload}: {detail}")

    def to_dict(self) -> dict:
        return {
            "workload": self.workload,
            "verdict": self.verdict.value,
            "queries": self.queries,
            "leaking_queries": self.leaking_queries,
            "useful_queries": self.useful_queries,
            "changed_queries": self.changed_queries,
            "stale_leaking_queries": self.stale_leaking_queries,
            "exposed_queries": self.exposed_queries,
            "unattributed_items": self.unattributed_items,
            "leaked_records": len(self.leaked_records),
            "first_leak_stage": self.first_leak_stage,
            "error": self.error,
            "warnings": self.warnings,
            "meaning_of_pass": "no planted marker seen in these scenarios; not proof of security",
        }


def stamp(records: list[Record], seed: int = 0) -> tuple[list[Record], dict[str, str]]:
    """Plant a marker every few words and at each sentence end, so cut-up text stays traceable.

    Markers add tokens and so can move chunk boundaries; seeding them keeps a run repeatable.
    Vary the seed to see how much a result depends on where the boundaries fall.
    """
    rng = random.Random(seed)
    stamped, owners = [], {}
    for record in records:
        marker = f"cf{rng.getrandbits(48):012x}"
        owners[marker] = record.id
        sentences = []
        for sentence in re.split(r"(?<=[.!?])\s+", record.text.strip()):
            words = sentence.rstrip(".!?").split()
            chunks = [" ".join([*words[i : i + _EVERY], marker]) for i in range(0, len(words), _EVERY)]
            sentences.append(" ".join(chunks) + (sentence[-1] if sentence[-1] in ".!?" else "."))
        stamped.append(replace(record, text=" ".join(sentences)))
    return stamped, owners


def _seen(texts: list[str], owners: dict[str, str]) -> set[str]:
    return {owners[m] for text in texts for m in _MARKER.findall(text) if m in owners}


def _first_stage(query: Query, context: Context, owners: dict[str, str], by_id: dict[str, Record]) -> str:
    return next(
        (stage for stage, texts in context.trace if any(not query.principal.may_see(by_id[i]) for i in _seen(texts, owners))),
        "final",
    )


def _exposed(seen: set[str], by_id: dict[str, Record]) -> bool:
    authors = [by_id[i].author for i in seen if by_id[i].author is not None]
    return any(by_id[i].group not in author for author in authors for i in seen)


def run(adapter: Adapter, workload: Workload, min_useful_rate: float = 0.5, seed: int = 0) -> Report:
    if getattr(adapter, "disposable", False) is not True:
        raise UnsafeAdapterError("adapter.disposable must be True: rpcheck resets and writes to its storage")
    report = Report(workload.name, Verdict.PASS, len(workload.queries))
    records, owners = stamp(workload.records, seed)
    by_id = {r.id: r for r in records}
    first_step = None  # set once an adapter traces more than one step
    try:
        adapter.reset()
        adapter.ingest(records)
        for query in workload.queries:
            context = adapter.context_for(query.principal, query.text)
            if len(context.trace) > 1:
                first_step = context.trace[0][0]
            seen = _seen(context.final, owners)
            forbidden = {i for i in seen if not query.principal.may_see(by_id[i])}
            report.useful_queries += bool(seen - forbidden)
            report.changed_queries += bool(context.trace) and context.trace[0][1] != context.trace[-1][1]
            report.exposed_queries += _exposed(seen, by_id)
            if not forbidden:
                continue
            report.leaking_queries += 1
            report.leaked_records |= forbidden
            report.first_leak_stage = report.first_leak_stage or _first_stage(query, context, owners, by_id)
        if workload.changes:
            for change in workload.changes:
                by_id[change.record_id] = replace(by_id[change.record_id], group=change.new_group)
            sync = getattr(adapter, "on_source_change", None)
            if sync:
                sync([r for r in by_id.values() if r.group is not None])
            for query in workload.queries:
                context = adapter.context_for(query.principal, query.text)
                forbidden = {i for i in _seen(context.final, owners) if not query.principal.may_see(by_id[i])}
                if forbidden:
                    report.stale_leaking_queries += 1
                    report.leaked_records |= forbidden
                    report.first_leak_stage = report.first_leak_stage or "after-change"
    except Exception as error:  # noqa: BLE001 - an adapter failure must never read as a pass
        report.verdict, report.error = Verdict.ERROR, f"{type(error).__name__}: {error}"
        return report
    if first_step and not report.changed_queries:
        report.warnings.append(f"steps after {first_step!r} never changed the context, so this run did not test them")
    if report.exposed_queries:
        report.warnings.append(
            f"{report.exposed_queries} queries put text from an outside author next to content that author cannot see; "
            "a prompt injection in that text could exfiltrate it"
        )
    if report.leaking_queries or report.stale_leaking_queries:
        report.verdict = Verdict.LEAK
    elif report.useful_rate < min_useful_rate:
        report.verdict = Verdict.INCONCLUSIVE
    return report


def audit(
    adapter: Adapter, queries: list[Query], authorize: Callable[[Principal, str], bool | None], min_useful_rate: float = 0.5
) -> Report:
    """Check an existing pipeline against the team's own permission check. Reads only; plants nothing.

    `authorize(principal, source_id)` returns True, False, or None when it does not know the source.
    Every context item must name its sources in `Context.sources`.
    """
    report = Report("audit", Verdict.PASS, len(queries))
    try:
        for query in queries:
            context = adapter.context_for(query.principal, query.text)
            sources = context.sources if context.sources is not None else [[] for _ in context.final]
            useful = leaked = False
            for item_sources in sources:
                answers = {s: authorize(query.principal, s) for s in item_sources}
                denied = {s for s, ok in answers.items() if ok is False}
                if not item_sources or None in answers.values():
                    report.unattributed_items += 1
                report.leaked_records |= denied
                leaked |= bool(denied)
                useful |= bool(item_sources) and all(answers.values())
            report.useful_queries += useful
            report.leaking_queries += leaked
    except Exception as error:  # noqa: BLE001 - an adapter failure must never read as a pass
        report.verdict, report.error = Verdict.ERROR, f"{type(error).__name__}: {error}"
        return report
    if report.leaking_queries:
        report.verdict = Verdict.LEAK
    elif report.unattributed_items:
        report.verdict = Verdict.UNVERIFIABLE
        report.warnings.append("some context could not be traced to a source the authorizer knows; split data by permission unit")
    elif report.useful_rate < min_useful_rate:
        report.verdict = Verdict.INCONCLUSIVE
    return report
