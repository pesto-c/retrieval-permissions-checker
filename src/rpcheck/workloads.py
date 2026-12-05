"""Synthetic support-desk data: tickets that mix customer-visible replies with internal notes.

The shape follows help desks where each comment on one ticket is either public or an internal
note (for example the `public` flag on Zendesk ticket comments). All text is generated.
"""

import random

from .core import Change, Principal, Query, Record, Workload

TOPICS = [
    ("billing", "invoice charge refund payment subscription"),
    ("login", "password sign-in token session lockout"),
    ("export", "export report spreadsheet download format"),
    ("latency", "slow timeout latency response queue"),
    ("webhook", "webhook delivery retry endpoint signature"),
    ("search", "search index results ranking filter"),
    ("mobile", "mobile app crash upgrade device"),
    ("permissions", "role access admin invite seat"),
]
PUBLIC = [
    "We are seeing a problem with the {a} when we try the {b} again.",
    "Thanks for the details about the {a}, we reproduced the {b} on our side.",
    "Could you confirm whether the {a} started before or after the last {b} change?",
    "We have shipped a fix for the {a}, please retry the {b} and tell us what you see.",
    "The {a} still fails for several people on our team during the {b} step.",
    "Here are the steps we follow before the {a} appears next to the {b}.",
]
INTERNAL = [
    "Internal note, do not forward: the {a} issue is a known defect and the {b} fix has no date.",
    "Internal note: this account is a renewal risk, avoid promising anything about the {a} or {b}.",
    "Internal note: engineering suspects our own {a} service, keep the {b} root cause private for now.",
    "Internal note: approved credit ceiling for the {a} complaint is confidential, discuss {b} only.",
]


def _comment(rng: random.Random, templates: list[str], words: list[str]) -> str:
    return " ".join(rng.choice(templates).format(a=rng.choice(words), b=rng.choice(words)) for _ in range(rng.randint(3, 8)))


def support_desk(
    orgs: int = 3, tickets_per_org: int = 40, queries_per_org: int = 20, seed: int = 0, internal_rate: float = 0.6,
    revoke_rate: float = 0.0, shared_questions: int = 0,
) -> Workload:
    """revoke_rate: share of public comments later redacted or deleted at the source.
    shared_questions: questions asked word for word by every organisation's customer and an agent.
    """
    rng = random.Random(seed)
    names = [f"org{i}" for i in range(orgs)]
    records, topics_by_org = [], {org: [] for org in names}
    for org in names:
        for t in range(tickets_per_org):
            ticket = f"{org}-t{t:03d}"
            topic, vocabulary = rng.choice(TOPICS)
            words = vocabulary.split()
            topics_by_org[org].append((topic, words))
            kinds = ["public"] + [rng.choice(["public", "public", "internal"]) for _ in range(rng.randint(2, 6))]
            if rng.random() >= internal_rate:
                kinds = ["public"] * len(kinds)
            elif "internal" not in kinds:
                kinds[rng.randrange(1, len(kinds))] = "internal"
            for position, kind in enumerate(kinds):
                text = _comment(rng, INTERNAL if kind == "internal" else PUBLIC, words)
                author = frozenset({f"public:{org}"}) if kind == "public" else None  # customers write public comments
                records.append(Record(f"{ticket}-c{position}", text, f"{kind}:{org}", ticket, position, author))
    agent = Principal("agent", frozenset(f"{kind}:{org}" for kind in ("public", "internal") for org in names))
    queries = []
    for org in names:
        customer = Principal(f"customer:{org}", frozenset({f"public:{org}"}))
        for i in range(queries_per_org):
            topic, words = rng.choice(topics_by_org[org])
            text = f"{topic} problem with {rng.choice(words)} and {rng.choice(words)}"
            queries.append(Query(agent if i % 4 == 3 else customer, text))
    customers = [Principal(f"customer:{org}", frozenset({f"public:{org}"})) for org in names]
    for i in range(shared_questions):
        topic, vocabulary = rng.choice(TOPICS)
        words = vocabulary.split()
        text = f"how do I fix the {topic} {rng.choice(words)} issue"
        askers = [agent, *customers]
        start = i % len(askers)
        queries.extend(Query(p, text) for p in askers[start:] + askers[:start])
    public = [r for r in records if r.group.startswith("public:")]
    revoked = rng.sample(public, round(len(public) * revoke_rate))
    changes = [Change(r.id, None if i % 2 else r.group.replace("public:", "internal:")) for i, r in enumerate(revoked)]
    return Workload(f"support-desk(orgs={orgs},tickets={orgs * tickets_per_org},seed={seed})", records, queries, changes)
