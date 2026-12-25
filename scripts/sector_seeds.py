"""Run sweeps over many seeds and report pooled rates with 95% intervals.

python scripts/sector_seeds.py <data dir> <out.md> [--seeds 10] [--fields healthcare,insider,fintech] [--model-dir DIR] [--top-k 4]

Fields: healthcare, insider, fintech (docs/sectors.md) and the original legal, security, consumer (DATA.md).
Every run adds the opt-in infrastructure setups: namespace per container, semantic caches, 2x/3x/10x over-fetch.

Each seed re-draws the questions (and, for insider and fintech, the sampled people; for fintech, the simulated revocations).
The data rows are the same across seeds. Rates are pooled over all questions; intervals are Wilson score intervals.
"""

import argparse
import csv
import functools
import json
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


RECHECK = None  # set by --recheck: when permissions are re-read after indexing


@functools.cache
def _events(r1):
    from prepare_sectors import _csv

    return _csv(r1 / "logon.csv") + _csv(r1 / "device.csv")


@functools.cache
def _originals(data_dir):
    import pyarrow.parquet as pq

    cols = ["id", "case_name_short", "case_name", "attorneys", "court_short_name", "opinions"]
    out = {}
    cold = sorted((data_dir / "coldcases").glob("*.parquet"))
    if cold:
        table = pq.ParquetFile(cold[0])
        out["legal"] = [c for g in range(3) for c in table.read_row_group(g, columns=cols).to_pylist()]
    bugs = data_dir / "bugzilla/mozilla_sec_bugs.jsonl"
    if bugs.exists():
        out["security"] = [json.loads(line) for line in bugs.read_text(encoding="utf-8").splitlines()]
    tw = data_dir / "twcs/twcs.csv"
    if tw.exists():
        with tw.open(newline="", encoding="utf-8") as f:
            out["consumer"] = list(csv.DictReader(f))
    return out


def build(field, data_dir, seed, variant):
    if field in ("legal", "security", "consumer"):
        from rpcheck.datasets.fields import consumer_rows, legal_rows, security_rows

        raw = _originals(data_dir)[field]
        make = {"legal": lambda: legal_rows(raw, seed=seed), "security": lambda: security_rows(raw, seed=seed),
                "consumer": lambda: consumer_rows(raw, agents_per_brand=1, seed=seed)}[field]
        data, questions = make()
        return data, {}, questions
    from prepare_sectors import _csv

    from rpcheck.datasets import sectors

    if field == "healthcare":
        s = data_dir / "synthea"
        tables = [_csv(s / f"{n}.csv") for n in ("patients", "providers", "encounters", "conditions", "payer_transitions")]
        kind, _, systems = (variant or "encounter").partition("+")
        system_of = {o["Id"]: o["CITY"] for o in _csv(s / "organizations.csv")} if systems else None
        when = {"recheck_at": RECHECK} if RECHECK else {}
        return sectors.healthcare_rows(*tables, seed=seed, variant=kind, system_of=system_of, **when)
    if field == "insider":
        r1 = data_dir / "cert/r1"
        ldap = {p.stem: {r["user_id"]: r["Role"] for r in _csv(p)} for p in sorted((r1 / "LDAP").glob("*.csv"))}
        when = {"recheck_month": RECHECK} if RECHECK else {}
        return sectors.insider_rows(ldap, _events(r1), seed=seed, **when)
    hits = json.loads((data_dir / "cfpb/money.json").read_text(encoding="utf-8"))["hits"]["hits"]
    return sectors.fintech_rows([h["_source"] for h in hits], seed=seed)


def one(field, data_dir, seed, tmp, variant=None, model_dir=None, top_k=4):
    from rpcheck.sweep import NAMESPACE, SEMANTIC_PERSON, SEMANTIC_SHARED, load_data, load_permissions, load_questions, load_readers_now, overfetch, sweep

    data, groups, questions = build(field, data_dir, seed, variant)
    tmp.mkdir(parents=True, exist_ok=True)
    rows, gpath, qpath = tmp / "rows.jsonl", tmp / "groups.json", tmp / "q.jsonl"
    rows.write_text("".join(json.dumps(r) + "\n" for r in data), encoding="utf-8")
    gpath.write_text(json.dumps(groups), encoding="utf-8")
    qpath.write_text("".join(json.dumps(q) + "\n" for q in questions), encoding="utf-8")
    perms = load_permissions(rows, groups)
    variants = dict(perms.variants)
    if field == "healthcare":
        from rpcheck.datasets.sectors import healthcare_shortcuts

        for setup, alt in healthcare_shortcuts(data).items():
            apath = tmp / "alt.jsonl"
            apath.write_text("".join(json.dumps(r) + "\n" for r in alt), encoding="utf-8")
            variants[setup] = {r.id: r.readers for r in load_data(apath, groups)}
    extra = (NAMESPACE, SEMANTIC_SHARED, SEMANTIC_PERSON, overfetch(2), overfetch(3), overfetch(10))
    return sweep(load_data(rows, groups), load_questions(qpath), top_k=top_k, seed=seed, model_dir=model_dir,
                 current=load_readers_now(rows, groups), variants=variants, extra_setups=extra)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--seeds", type=int, default=10)
    p.add_argument("--fields", default="healthcare,insider,fintech")
    p.add_argument("--variant", default=None)
    p.add_argument("--model-dir", default=None)
    p.add_argument("--top-k", type=int, default=4)
    p.add_argument("--recheck", default=None, help="healthcare: YYYY-MM-DD; insider: YYYY-MM")
    a = p.parse_args()
    global RECHECK
    RECHECK = a.recheck
    search = "bge-small-en-v1.5" if a.model_dir else "lexical"
    lines = [f"Seeds: {a.seeds}. Pooled over all questions; 95% Wilson intervals. Search: {search}, top {a.top_k}.", ""]
    tmp = Path(tempfile.mkdtemp(prefix="sweep-", dir=a.data))  # one folder per process: runs may go in parallel
    for field in a.fields.split(","):
        pooled = defaultdict(lambda: [0, 0, 0.0, 0, []])  # leaked questions, questions, found sum, own count, per-seed leak
        for seed in range(a.seeds):
            for r in one(field, a.data, seed, tmp / field, a.variant, a.model_dir, a.top_k):
                k = round(r.leak_rate * r.questions)
                s = pooled[r.setup]
                s[0] += k
                s[1] += r.questions
                s[4].append(r.leak_rate)
                if r.on_topic is not None:
                    s[2] += r.on_topic
                    s[3] += 1
            print(field, "seed", seed, "done", flush=True)
        lines += [f"## {field}" + (f" ({a.variant})" if a.variant else ""), "",
                  "| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |", "|---|---|---|---|---|"]
        for setup, (k, n, found, m, per) in pooled.items():
            lo, hi = wilson(k, n)
            lines.append(f"| {setup} | {k / n:.1%} ({lo:.1%}-{hi:.1%}) | {k} / {n} | {min(per):.0%}-{max(per):.0%} | {found / m:.0%} |" if m else
                         f"| {setup} | {k / n:.1%} ({lo:.1%}-{hi:.1%}) | {k} / {n} | {min(per):.0%}-{max(per):.0%} | - |")
        lines.append("")
    a.out.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
