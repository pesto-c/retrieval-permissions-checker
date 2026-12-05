"""Add the permission patterns real tenants have to sweep rows whose readers are people.

Modeled on documented patterns (see docs/permissions.md): folders shared with a team group that nests smaller groups,
ethical walls written as deny entries on those shares, firm-wide items shared with everyone except guests,
guest accounts, and grants to groups that no longer exist. The text and the original readers stay as they are.
"""

from __future__ import annotations

import random
from collections import defaultdict


def messy_permissions(
    rows: list[dict], team_share=0.3, walls=0.5, firm_wide=0.05, guests=0.05, stale=0.02, group_only=0.3, nest=True, pods=3, seed=0,
):
    """Return (rows, groups). `team_share` of topics are also shared with their container's team group (a group of
    `pods` smaller groups if `nest`, else of people); `group_only` of those keep only the team grant, with no direct readers;
    `walls` of the shared topics deny one or two team members who are not on the topic; `firm_wide` of the other topics
    go to everyone except guests; `stale` of all topics also name a group that no longer exists. Set any share to 0 to
    leave that pattern out."""
    rng = random.Random(seed)
    people = sorted({p for r in rows for p in r["readers"]})
    on_topic, in_container = defaultdict(set), defaultdict(set)
    for r in rows:
        on_topic[r["topic"]] |= set(r["readers"])
        in_container[r["container"]] |= set(r["readers"])
    groups: dict[str, list[str]] = {"$people": people, "$guests": sorted(rng.sample(people, round(guests * len(people))))}
    for c in sorted(in_container):
        members = sorted(in_container[c])
        if not nest:
            groups[f"team:{c}"] = members
            continue
        rng.shuffle(members)
        pod_names = [f"pod:{c}:{i}" for i in range(pods)]
        for i, name in enumerate(pod_names):
            groups[name] = sorted(members[i::pods])
        groups[f"team:{c}"] = pod_names  # a group of groups
    container_of = {r["topic"]: r["container"] for r in rows}
    topics = sorted(on_topic)
    shared = set(rng.sample(topics, round(team_share * len(topics))))
    walled = {}
    for t in sorted(shared):
        outsiders = sorted(in_container[container_of[t]] - on_topic[t])
        if outsiders and rng.random() < walls:
            walled[t] = sorted(rng.sample(outsiders, min(len(outsiders), rng.choice((1, 2)))))
    only = set(rng.sample(sorted(shared), round(group_only * len(shared))))
    wide = set(rng.sample(sorted(set(topics) - shared), round(firm_wide * len(topics))))
    gone = set(rng.sample(topics, round(stale * len(topics))))
    out = []
    for r in rows:
        r, t = dict(r), r["topic"]
        added = [f"team:{r['container']}"] * (t in shared) + ["everyone_except_guests"] * (t in wide) + ["group:deleted-2023-reorg"] * (t in gone)
        for key in ("readers", "readers_now"):  # a later snapshot gets the same grants, so only real removals differ
            if key in r:
                r[key] = ([] if t in only else list(r[key])) + added
        if t in walled:
            r["deny"] = walled[t]
        out.append(r)
    return out, groups
