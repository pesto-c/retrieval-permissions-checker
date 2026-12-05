"""Real email permissions from the Enron corpus: each email may be read by its sender and its to, cc and bcc.

Threads are grouped by subject with reply and forward prefixes removed, a common approximation when
the source's own conversation id is not available.
"""

import random
import re
from collections import Counter, defaultdict

from ..core import Principal, Query, Record, Workload

_PREFIX = re.compile(r"^((re|fw|fwd)\s*:\s*)+")


def thread_key(subject: str | None) -> str:
    return " ".join(_PREFIX.sub("", (subject or "").strip().lower()).split())


def read_parquet(path: str) -> dict:
    import pyarrow.parquet as pq

    return pq.read_table(path).to_pydict()


def email_workload(
    columns: dict, people: int = 20, queries_per_person: int = 4, seed: int = 0, max_threads: int | None = None, body_chars: int = 2000
) -> Workload:
    """Copies of one email kept in several folders are loaded once.

    `people` most active senders become principals. Each asks about topics they are on ("own")
    and topics they are not on ("other"). `max_threads` samples whole threads that involve them."""
    rng = random.Random(seed)
    emails, seen = [], set()
    order = sorted(range(len(columns["message_id"])), key=lambda i: columns["message_id"][i])
    for i in order:
        mid = columns["message_id"][i]
        copy = (columns["from"][i], columns["date"][i], columns["subject"][i], columns["body"][i])
        if copy in seen:  # the same email stored in several folders
            continue
        seen.add(copy)
        sender = (columns["from"][i] or "").lower()
        readers = frozenset(a.lower() for a in [sender, *(columns["to"][i] or []), *(columns["cc"][i] or []), *(columns["bcc"][i] or [])] if a)
        subject = columns["subject"][i] or ""
        emails.append((columns["date"][i], mid, subject, thread_key(subject) or mid, readers, sender, columns["body"][i] or ""))
    senders = Counter(e[5] for e in emails if e[5])
    involved = Counter(r for e in emails for r in e[4])
    chosen = sorted((p for p in senders if involved[p]), key=lambda p: (-involved[p], p))[:people]
    threads = defaultdict(list)
    for e in emails:
        threads[e[3]].append(e)
    keys = sorted(k for k, items in threads.items() if any(p in e[4] for e in items for p in chosen))
    if max_threads is not None and len(keys) > max_threads:
        keys = sorted(rng.sample(keys, max_threads))
    records = []
    for key in keys:
        for position, (_, mid, subject, _, readers, _, body) in enumerate(sorted(threads[key], key=lambda e: (e[0], e[1]))):
            records.append(Record(mid, f"Subject: {subject}\n\n{body[:body_chars]}", "email", key, position, readers=readers))
    subjects = [k for k in keys if not k.startswith("<") and k in {thread_key(e[2]) for e in threads[k]}]
    queries = []
    for name in chosen:
        principal = Principal(name, frozenset())
        own = [k for k in subjects if any(name in e[4] for e in threads[k])]
        other = [k for k in subjects if k not in set(own)]
        n_own = (queries_per_person + 1) // 2
        for label, pool, count in (("own", own, n_own), ("other", other, queries_per_person - n_own)):
            for key in rng.sample(pool, min(count, len(pool))):
                queries.append(Query(principal, f"What is the latest on {key}?", label))
    return Workload(f"enron(people={len(chosen)},threads={len(keys)},seed={seed})", records, queries)
