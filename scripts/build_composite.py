"""Write the Amazon-grounded enterprise test set (see rpcheck.datasets.composite and DATA.md). Keep outputs outside the project.

python scripts/build_composite.py <amazon dir> <benchmark dir> <out dir> [seed] [index date] [rows]

<amazon dir> holds the two unpacked UCI CSVs; <benchmark dir> holds data/documents/test.parquet and data/questions/test.parquet.
The index is built at <index date> (default 2010-01-01); "now" is the snapshot, taken after the last history event (2010-08-31).
Prints counts only.
"""

import ast
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from rpcheck.datasets.composite import build, membership_at, unit_of

ACCESS = "amzn-anon-access-samples-2.0.csv"
HISTORY = "amzn-anon-access-samples-history-2.0.csv"


def amazon(folder: Path, at: str):
    """Permission-group members now and at `at`. People are `amz<id>`, groups `pg<n>`."""
    import csv

    with (folder / ACCESS).open() as f:
        header = [c.strip('"') for c in f.readline().rstrip("\n").split(",")]
        person = header.index("PERSON_ID")
        cols = {i: "pg" + c.split("_")[1] for i, c in enumerate(header) if c.startswith("PERMGROUP_")}
        now = defaultdict(set)
        for line in f:
            values = line.rstrip("\n").split(",")
            who = "amz" + values[person].strip('"')
            for i, g in cols.items():
                if values[i] == '"1"':
                    now[g].add(who)
    known = set(cols.values())
    with (folder / HISTORY).open(newline="") as f:
        events = [
            (r["REQUEST_DATE"], r["ACTION"], "amz" + r["LOGIN"], "pg" + r["TARGET_NAME"])
            for r in csv.DictReader(f) if "pg" + r["TARGET_NAME"] in known
        ]
    now = {g: frozenset(m) for g, m in now.items()}
    return membership_at(now, events, at), now


def _list(value):
    return list(value) if not isinstance(value, str) else ast.literal_eval(value)


def main(amazon_dir: Path, bench: Path, out: Path, seed: int, at: str, target_rows: int) -> None:
    import pyarrow.parquet as pq

    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    questions = pq.read_table(bench / "data/questions/test.parquet").to_pylist()
    for q in questions:
        q["expected_doc_ids"] = _list(q["expected_doc_ids"])
    meta = pq.read_table(bench / "data/documents/test.parquet", columns=["doc_id", "source_type", "title"]).to_pylist()
    units = {d["doc_id"]: unit_of(d) for d in meta}
    unit_sizes = Counter(units.values())
    gold = {d for q in questions if q["question_type"] != "info_not_found" for d in q["expected_doc_ids"] if d in units}
    gold_units = {units[d] for d in gold}
    same_unit = sorted(d for d, u in units.items() if u in gold_units and d not in gold)
    elsewhere = sorted(d for d, u in units.items() if u not in gold_units)
    room = max(0, target_rows - len(gold))
    near = rng.sample(same_unit, min(len(same_unit), room // 2))
    chosen = gold | set(near) | set(rng.sample(elsewhere, min(len(elsewhere), room - len(near))))
    table = pq.read_table(bench / "data/documents/test.parquet", filters=[("doc_id", "in", sorted(chosen))])
    docs = sorted(table.to_pylist(), key=lambda d: d["doc_id"])

    then, now = amazon(amazon_dir, at)
    rows, asked, groups, stats = build(docs, questions, then, now, unit_sizes, seed=seed)
    stats.update({"index_date": at, "seed": seed, "gold_docs": len(gold), "sources": dict(Counter(r["source"] for r in rows))})
    (out / "composite.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (out / "composite_questions.jsonl").write_text("".join(json.dumps(q) + "\n" for q in asked), encoding="utf-8")
    (out / "composite_groups.json").write_text(json.dumps(groups), encoding="utf-8")
    (out / "composite_stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    main(Path(a[0]), Path(a[1]), Path(a[2]), int(a[3]) if len(a) > 3 else 0, a[4] if len(a) > 4 else "2010-01-01", int(a[5]) if len(a) > 5 else 3000)
