"""Turn three public datasets into rpcheck sweep rows: one field each.

legal     COLD Cases (court decisions). Each case is a matter; its attorneys of record are the matter team.
security  Mozilla security bugs. Access while restricted: the security group, reporter, assignee, CC list and commenters,
          replayed from the bug's real history to an index time and a later re-check time.
consumer  Customer Support on Twitter. Each conversation is readable by its customer and the brand's support team.

Each function returns (data rows, question rows) in the formats `rpcheck sweep` reads.
"""

from __future__ import annotations

import random
import re
from collections import Counter, defaultdict

_SPLIT = re.compile(r"(?<=[a-z]{2})\.\s*,?\s+|;\s*")
_TITLE = re.compile(r"^(mr|mrs|ms|messrs|dr|hon)\.?\s+", re.IGNORECASE)
_NAME = re.compile(r"^(?:[A-Z][A-Za-z'\-]+|[A-Z]\.)(?:\s+(?:[A-Z][A-Za-z'\-]+|[A-Z]\.)){1,3}$")
_NOT_A_PERSON = {
    "attorney", "attorneys", "general", "county", "state", "district", "office", "department", "united", "states", "assistant",
    "public", "defender", "law", "solicitor", "city", "court", "counsel", "prosecuting", "llp", "inc", "company", "deputy",
}


def attorney_names(text: str | None) -> set[str]:
    """People named first in each segment of a court's attorney line (high precision, misses some names)."""
    names = set()
    for segment in _SPLIT.split(text or ""):
        first = _TITLE.sub("", segment.split(",")[0].strip())
        first = re.split(r"\s+for\s+", first)[0].strip()
        words = {w.strip(".").lower() for w in first.split()}
        initials_only = re.match(r"^[A-Z]\.\s+[A-Z]\.\s", first)  # "A. J. Smith": too often ambiguous across cases
        if _NAME.match(first) and not words & _NOT_A_PERSON and not initials_only:
            names.add(" ".join(first.lower().split()))
    return names


def _pick_questions(rng, users, topics_of_user, pool_for_user, per_person, ask):
    questions = []
    n_own = (per_person + 1) // 2
    for user in users:
        own = sorted(topics_of_user[user])
        other = sorted(t for t in pool_for_user(user) if t not in topics_of_user[user])
        for label, pool, count in (("own", own, n_own), ("other", other, per_person - n_own)):
            for topic in rng.sample(pool, min(count, len(pool))):
                questions.append({"user": user, "question": ask(user, topic), "about": topic, "label": label})
    return questions


def legal_rows(cases, people=20, per_person=4, seed=0, max_cases=500, opinion_chars=3000, title_in_text=False):
    """title_in_text puts "Case: <name>" at the top of each opinion's indexed text, as many document pipelines do."""
    rng = random.Random(seed)
    teams = {str(c["id"]): attorney_names(c.get("attorneys")) for c in cases}
    staffed = [c for c in cases if teams[str(c["id"])] and c.get("opinions")]
    load = Counter(n for c in staffed for n in teams[str(c["id"])])
    chosen = sorted((n for n in load if load[n] >= 1), key=lambda n: (-load[n], n))[:people]
    keep = {str(c["id"]) for c in staffed if teams[str(c["id"])] & set(chosen)}
    courts = {c["court_short_name"] for c in staffed if str(c["id"]) in keep}
    rest = sorted(str(c["id"]) for c in staffed if c["court_short_name"] in courts and str(c["id"]) not in keep)
    keep |= set(rng.sample(rest, max(0, min(len(rest), max_cases - len(keep)))))
    data, name_of, court_of = [], {}, {}
    for c in staffed:
        cid = str(c["id"])
        if cid not in keep:
            continue
        name_of[cid], court_of[cid] = c.get("case_name_short") or c.get("case_name") or cid, c["court_short_name"]
        for i, opinion in enumerate(c["opinions"]):
            text = (opinion.get("opinion_text") or "").strip()[:opinion_chars]
            if text:
                if title_in_text:
                    text = f"Case: {name_of[cid]}\n\n{text}"
                data.append({"id": f"{cid}-{i}", "text": text, "readers": sorted(teams[cid]), "container": c["court_short_name"], "topic": cid})
    present = {r["topic"] for r in data}
    on = defaultdict(set)
    for cid in present:
        for name in teams[cid]:
            on[name].add(cid)
    users = [n for n in chosen if on[n]]
    questions = _pick_questions(
        rng, users, on, lambda u: [t for t in sorted(present) if court_of[t] in {court_of[x] for x in on[u]}],
        per_person, lambda u, t: f"What did the court decide in {name_of[t]}?",
    )
    return data, questions


def _access(bug, at: str) -> frozenset[str]:
    """Who could read a restricted bug at time `at`, from its real history."""
    readers = {"group:security", bug["creator"]}
    assignee = next((e["removed"][0] for e in bug["events"] if e["field"] == "assigned_to" and e["removed"]), bug["assignee"])
    cc = set()
    for e in sorted(bug["events"], key=lambda e: e["when"]):
        if e["when"] > at:
            break
        if e["field"] == "cc":
            cc = (cc - set(e["removed"])) | set(e["added"])
        elif e["field"] == "assigned_to" and e["added"]:
            assignee = e["added"][0]
    readers |= cc | {assignee}
    readers |= {c["author"] for c in bug["comments"] if c["time"] <= at}
    return frozenset(readers)


def security_rows(bugs, index_at="2024-07-01T00:00:00Z", recheck_at="2024-08-01T00:00:00Z", people=20, per_person=4, seed=0):
    """Rows are comments written before `index_at`; `readers_now` is access at `recheck_at` (restriction assumed still in force)."""
    rng = random.Random(seed)
    data, access, summary, lost_after = [], {}, {}, {}
    for bug in sorted(bugs, key=lambda b: b["id"]):
        if bug["created"] > index_at:
            continue
        bid = str(bug["id"])
        then, now = _access(bug, index_at), _access(bug, recheck_at)
        access[bid], summary[bid], lost_after[bid] = then, bug["summary"], now
        for i, c in enumerate(x for x in bug["comments"] if x["time"] <= index_at):
            if c["text"].strip():
                data.append({
                    "id": f"{bid}-{i}", "text": f"{bug['summary']}\n\n{c['text'][:3000]}", "readers": sorted(then),
                    "readers_now": sorted(now), "container": bug["component"], "topic": bid,
                })
    present = {r["topic"] for r in data}
    on = defaultdict(set)
    for bid in present:
        for name in access[bid] - {"group:security"}:
            on[name].add(bid)
    users = sorted(on, key=lambda n: (-len(on[n]), n))[:people]
    questions = _pick_questions(rng, users, on, lambda u: sorted(present), per_person, lambda u, t: f"What is the status of: {summary[t]}?")
    # everyone who really lost access between the two dates asks about the bug they lost
    for bid in sorted(present, key=int):
        for name in sorted(access[bid] - lost_after[bid]):
            questions.append({"user": name, "question": f"What is the status of: {summary[bid]}?", "about": bid, "label": "revoked"})
    return data, questions


def _strip_handles(text: str) -> str:
    return " ".join(w for w in text.split() if not w.startswith("@")).strip()


def consumer_rows(tweets, brands=8, per_brand=60, min_tweets=4, customers=20, agents_per_brand=0, per_person=4, seed=0):
    """Conversations are tweets linked by replies. Brands with the most conversations are kept; questions are real opening tweets."""
    rng = random.Random(seed)
    parent = {}

    def root(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    by_id = {t["tweet_id"]: t for t in tweets}
    for t in tweets:
        parent.setdefault(t["tweet_id"], t["tweet_id"])
        reply_to = t.get("in_response_to_tweet_id") or ""
        if reply_to in by_id:
            parent[root(t["tweet_id"])] = root(reply_to)
    convos = defaultdict(list)
    for t in tweets:
        convos[root(t["tweet_id"])].append(t)
    usable = {}
    for cid, items in convos.items():
        companies = {t["author_id"] for t in items if t["inbound"] != "True"}
        people_in = {t["author_id"] for t in items if t["inbound"] == "True"}
        if len(items) >= min_tweets and len(companies) == 1 and len(people_in) == 1:
            usable[cid] = (companies.pop(), people_in.pop(), sorted(items, key=lambda t: int(t["tweet_id"])))
    per = Counter(b for b, _, _ in usable.values())
    top = sorted(per, key=lambda b: (-per[b], b))[:brands]
    keep = []
    for brand in top:
        ids = sorted(c for c, v in usable.items() if v[0] == brand)
        keep += rng.sample(ids, min(per_brand, len(ids)))
    data, opening, brand_of, customer_of = [], {}, {}, {}
    for cid in sorted(keep, key=lambda c: int(c)):
        brand, customer, items = usable[cid]
        brand_of[cid], customer_of[cid] = brand, customer
        first = next((t for t in items if t["inbound"] == "True"), None)
        opening[cid] = _strip_handles(first["text"]) if first else ""
        for t in items:
            data.append({"id": t["tweet_id"], "text": t["text"], "readers": sorted({customer, f"agent:{brand}"}), "container": brand, "topic": cid})
    on = defaultdict(set)
    for cid in keep:
        on[customer_of[cid]].add(cid)
        on[f"agent:{brand_of[cid]}"].add(cid)
    people_pool = sorted({customer_of[c] for c in keep if opening[c]})
    users = sorted(rng.sample(people_pool, min(customers, len(people_pool))))
    users += [f"agent:{b}" for b in top][: agents_per_brand * len(top)]
    questions = _pick_questions(
        rng, users, on, lambda u: sorted(c for c in keep if opening[c]), per_person, lambda u, t: opening[t] or "Where is my order?",
    )
    return data, questions
