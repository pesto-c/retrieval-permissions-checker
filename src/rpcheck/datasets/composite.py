"""An enterprise test set with real access structure.

Documents and questions come from Onyx EnterpriseRAG-Bench (a synthetic company, MIT). Permissions come from the UCI
Amazon Access Samples (real, anonymized, CC BY 4.0): each permission unit is owned by one real Amazon permission group,
and the group's real removals between index time and the snapshot become access revoked after indexing.

Real: group sizes, who is in each group, and who was removed after the index was built.
Modeled: which group owns which unit (matched by size rank), and outside Slack and Gmail the units themselves
(each document is hashed into one of `spaces` spaces per tool, standing in for Jira projects, Drive folders and so on).
"""

from __future__ import annotations

import hashlib
import random
import re

_PREFIX = re.compile(r"^\s*((re|fwd?|fw)\s*:\s*)+", re.IGNORECASE)
NOW = "@now"


def membership_at(now: dict, events: list[tuple[str, str, str, str]], at: str) -> dict[str, frozenset[str]]:
    """Members of each group at time `at`, from the members now and (when, action, person, group) events.

    A person whose first event after `at` is a removal was a member at `at`; one whose first later event is an addition
    was not. Everyone else is as now."""
    first_after: dict[tuple[str, str], str] = {}
    for when, action, person, group in sorted(events):
        if when > at:
            first_after.setdefault((person, group), action)
    then = {g: set(m) for g, m in now.items()}
    for (person, group), action in first_after.items():
        members = then.setdefault(group, set())
        if action == "remove_access":
            members.add(person)
        else:
            members.discard(person)
    return {g: frozenset(m) for g, m in then.items()}


def match_by_size(units: dict[str, int], groups: dict[str, int], seed: int = 0) -> dict[str, str]:
    """The unit at each size rank gets the group at the same size quantile (ties broken at random). Groups are reused
    when units outnumber them."""
    rng = random.Random(seed)

    def by_size(sizes: dict) -> list:
        keys = sorted(sizes)
        rng.shuffle(keys)
        return sorted(keys, key=lambda k: -sizes[k])

    u, g = by_size(units), by_size(groups)
    if len(u) == 1:
        return {u[0]: g[0]}
    return {unit: g[round(i * (len(g) - 1) / (len(u) - 1))] for i, unit in enumerate(u)}


def unit_of(doc: dict, spaces: int = 20) -> str:
    """The permission unit: a Slack channel, a Gmail thread (by subject), or a modeled space for other tools."""
    source = doc["source_type"]
    if source == "slack":
        return f"slack:{doc['title']}"
    if source == "gmail":
        return f"gmail:{_PREFIX.sub('', doc['title']).strip().lower()}"
    return f"{source}:space-{int(hashlib.sha256(doc['doc_id'].encode()).hexdigest(), 16) % spaces}"


def container_of(doc: dict, unit: str) -> str:
    """What a merging pipeline combines: a family of Slack channels (eng-*, sales-*), a Gmail thread, or a whole tool."""
    source = doc["source_type"]
    if source == "slack":
        return f"slack:{doc['title'].split('-')[0]}"
    return unit if source == "gmail" else source


def build(docs, questions, then, now, unit_sizes, seed=0, text_chars=3000, revoked_per_question=2, spaces=20):
    """Return (rows, questions, groups, stats) in the formats `rpcheck sweep` reads.

    `then`/`now`: group members at index time and at the snapshot. `unit_sizes`: documents per unit in the whole corpus,
    so size matching reflects the real corpus, not the sample. Every benchmark question with a gold document in `docs` is
    asked by a member of the gold document's group ("own") and by someone outside every gold group ("other"); people
    removed from a gold group after indexing ask it too ("revoked"). groups.json lists only people who ask questions,
    which changes no measured number: access is only ever checked for the person asking."""
    rng = random.Random(seed)
    seen: set[str] = set()
    unique = [d for d in docs if d["doc_id"] not in seen and not seen.add(d["doc_id"])]  # the benchmark repeats a few ids
    dropped, docs = len(docs) - len(unique), unique
    unit = {d["doc_id"]: unit_of(d, spaces) for d in docs}
    eligible = {g: len(m) for g, m in then.items() if len(m) >= 2}
    owner = match_by_size({u: unit_sizes.get(u, 1) for u in set(unit.values())}, eligible, seed)
    group = {d: owner[u] for d, u in unit.items()}
    rows = [
        {
            "id": d["doc_id"], "text": f"{d['title']}\n\n{(d.get('content') or '')[:text_chars]}", "readers": [group[d["doc_id"]]],
            "readers_now": [group[d["doc_id"]] + NOW], "container": container_of(d, unit[d["doc_id"]]), "topic": d["doc_id"],
            "source": d["source_type"],
        }
        for d in docs
    ]
    used = sorted(set(group.values()))
    asked, skipped = [], 0
    for q in questions:
        gold = [d for d in q.get("expected_doc_ids") or [] if d in group]
        if q.get("question_type") == "info_not_found" or not gold:
            skipped += 1
            continue
        g0 = group[gold[0]]
        gold_groups = {group[d] for d in gold}
        still = sorted(then[g0] & now.get(g0, frozenset()))
        if still:
            asked.append({"user": rng.choice(still), "question": q["question"], "about": gold[0], "label": "own", "qid": q["question_id"]})
        outside = [p for g in used if g not in gold_groups for p in sorted(then[g])]
        outside = [p for p in outside if not any(p in then[g] or p in now.get(g, ()) for g in gold_groups)]
        if outside:
            asked.append({"user": rng.choice(outside), "question": q["question"], "about": gold[0], "label": "other", "qid": q["question_id"]})
        for d in gold:
            removed = sorted(then[group[d]] - now.get(group[d], frozenset()))
            for person in rng.sample(removed, min(revoked_per_question, len(removed))):
                asked.append({"user": person, "question": q["question"], "about": d, "label": "revoked", "qid": q["question_id"]})
            if removed:
                break
    audience = {q["user"] for q in asked}
    groups = {}
    for g in used:
        groups[g] = sorted(then[g] & audience)
        groups[g + NOW] = sorted(now.get(g, frozenset()) & audience)
    sizes = sorted(len(then[g]) for g in used)
    stats = {
        "rows": len(rows), "duplicate_ids_dropped": dropped, "units": len(set(unit.values())), "containers": len({r["container"] for r in rows}),
        "groups_used": len(used), "group_size_median": sizes[len(sizes) // 2] if sizes else 0, "group_size_max": sizes[-1] if sizes else 0,
        "people_removed_after_index": sum(len(then[g] - now.get(g, frozenset())) for g in used),
        "questions_used": len(questions) - skipped, "questions_skipped": skipped, "askers": len(audience),
        "asked": {label: sum(q["label"] == label for q in asked) for label in ("own", "other", "revoked")},
    }
    return rows, asked, groups, stats
