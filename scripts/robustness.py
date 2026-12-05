"""Robustness experiment: the same designs across seeds, search models, fields, and clean vs messy permissions.

Design and predictions: docs/robustness.md. Data: DATA.md. Keep every output outside the project.

  python scripts/robustness.py prepare <raw data dir> <work dir> [--seeds 10] [--extra-seeds 5]
  python scripts/robustness.py run <work dir> <field> <model name> [--model-dir DIR] [--extra]
  python scripts/robustness.py analyze <work dir> <report.md>

prepare  writes, per field and seed, the clean rows (C0) and questions from the field converters, and the messy
         overlay (C1). For legal it also writes single-pattern and wall-rate conditions for the first extra seeds.
run      sweeps every prepared condition with one search model and appends to <work dir>/runs_<field>_<model>.csv.
         It skips runs already in the file, so it can resume. --extra also runs the legal-only conditions and top_k 8.
analyze  writes medians, ranges, bootstrap intervals, paired clean/messy differences, rank stability and the
         pre-registered predictions to a Markdown report. Prints counts and rates only.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

from rpcheck.datasets.fields import consumer_rows, legal_rows, security_rows
from rpcheck.datasets.messy import messy_permissions
from rpcheck.robustness import bootstrap_ci, kendall_tau_b, spread

COLD = "coldcases/part-00000-bd7b5d85-e1bd-440b-8817-95ec234884f3-c000.gz.parquet"
FIELDS = ("legal", "security", "consumer")
LABELS = ("own", "other", "revoked", "denied")
SHARED = ("own", "other", "revoked")  # asked in both conditions; "denied" questions exist only with deny entries
EXTRA = {  # legal only: one pattern at a time, then the wall rate
    "only_nested": {"team_share": 0.3, "walls": 0, "firm_wide": 0, "guests": 0, "stale": 0, "group_only": 0},
    "only_deny": {"team_share": 0.3, "walls": 0.5, "nest": False, "firm_wide": 0, "guests": 0, "stale": 0, "group_only": 0},
    "only_everyone": {"team_share": 0, "walls": 0, "firm_wide": 0.05, "guests": 0.05, "stale": 0, "group_only": 0},
    "only_stale": {"team_share": 0, "walls": 0, "firm_wide": 0, "guests": 0, "stale": 0.02, "group_only": 0},
    "only_group_only": {"team_share": 0.3, "walls": 0, "firm_wide": 0, "guests": 0, "stale": 0, "group_only": 0.5},
    "walls_0": {"walls": 0},
    "walls_25": {"walls": 0.25},
    "walls_75": {"walls": 0.75},
}
COLUMNS = ["field", "condition", "model", "seed", "top_k", "setup", "questions", "leak_rate", "on_topic", "items", "leaked_rows"]
COLUMNS += [f"{k}_{label}" for label in LABELS for k in ("rate", "n")]


def _jsonl(path: Path, rows: list) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def prepare(raw: Path, work: Path, seeds: int, extra_seeds: int) -> None:
    import pyarrow.parquet as pq

    columns = ["id", "case_name_short", "case_name", "attorneys", "court_short_name", "opinions"]
    table = pq.ParquetFile(raw / COLD)
    cases = [c for g in range(3) for c in table.read_row_group(g, columns=columns).to_pylist()]
    bugs = [json.loads(line) for line in (raw / "bugzilla/mozilla_sec_bugs.jsonl").read_text(encoding="utf-8").splitlines()]
    with (raw / "twcs/twcs.csv").open(newline="", encoding="utf-8") as f:
        tweets = list(csv.DictReader(f))
    for seed in range(seeds):
        made = {
            "legal": legal_rows(cases, seed=seed, title_in_text=True),
            "security": security_rows(bugs, seed=seed),
            "consumer": consumer_rows(tweets, agents_per_brand=1, seed=seed),
        }
        for field, (rows, questions) in made.items():
            out = work / field / str(seed)
            out.mkdir(parents=True, exist_ok=True)
            _jsonl(out / "questions.jsonl", questions)
            _jsonl(out / "clean.jsonl", rows)
            # consumer stays clean: team groups and firm-wide shares would show a customer's conversation to other customers,
            # which support systems don't do, so the overlay would not be realistic there
            conditions = {} if field == "consumer" else {"messy": {}} | (EXTRA if field == "legal" and seed < extra_seeds else {})
            for name, options in conditions.items():
                messy, groups = messy_permissions(rows, seed=1000 + seed, **options)  # its own random stream
                _jsonl(out / f"{name}.jsonl", messy)
                (out / f"{name}_groups.json").write_text(json.dumps(groups), encoding="utf-8")
            print(f"{field} seed {seed}: {len(rows)} rows, {len(questions)} questions, {1 + len(conditions)} conditions")


def _done(path: Path) -> set[tuple]:
    if not path.exists() or path.stat().st_size == 0:
        return set()
    with path.open(newline="", encoding="utf-8") as f:
        return {(r["condition"], r["seed"], r["top_k"]) for r in csv.DictReader(f)}


def run(work: Path, field: str, model: str, model_dir: str | None, extra: bool) -> None:
    from rpcheck.sweep import denied_questions, load_data, load_permissions, load_questions, load_readers_now, sweep

    out = work / f"runs_{field}_{model}.csv"
    done = _done(out)
    new = not out.exists() or out.stat().st_size == 0  # a run stopped before its first flush leaves an empty file
    with out.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, COLUMNS)
        if new:
            writer.writeheader()
        for seed_dir in sorted((work / field).iterdir(), key=lambda p: int(p.name)):
            seed = int(seed_dir.name)
            jobs = [("clean", 4)] + [("messy", 4)] * (seed_dir / "messy.jsonl").exists()
            if extra:
                jobs += [(p.stem, 4) for p in sorted(seed_dir.glob("*.jsonl")) if p.stem in EXTRA]
                jobs += [("clean", 8), ("messy", 8)] if (seed_dir / "only_nested.jsonl").exists() else []
            base = load_questions(seed_dir / "questions.jsonl")
            for condition, top_k in jobs:
                if (condition, str(seed), str(top_k)) in done:
                    continue
                data = seed_dir / f"{condition}.jsonl"
                groups_file = seed_dir / f"{condition}_groups.json"
                groups = json.loads(groups_file.read_text(encoding="utf-8")) if groups_file.exists() else None
                records, perms, now = load_data(data, groups), load_permissions(data, groups), load_readers_now(data, groups)
                questions = base + denied_questions(records, base, perms.denied, limit=80, seed=seed)
                count = {label: sum(q.label == label for q in questions) for label in LABELS}
                for row in sweep(records, questions, top_k=top_k, revoke=0.1, seed=seed, model_dir=model_dir, current=now, variants=perms.variants):
                    rates = dict(row.by_label)
                    record = {
                        "field": field, "condition": condition, "model": model, "seed": seed, "top_k": top_k, "setup": row.setup,
                        "questions": row.questions, "leak_rate": row.leak_rate, "on_topic": "" if row.on_topic is None else row.on_topic,
                        "items": round(row.items, 4), "leaked_rows": row.leaked_rows,
                    }
                    for label in LABELS:
                        record[f"rate_{label}"], record[f"n_{label}"] = rates.get(label, ""), count[label]
                    writer.writerow(record)
                f.flush()
                print(f"{field} {model} seed {seed} {condition} top {top_k}: done", flush=True)
            if model_dir:
                from rpcheck.embeddings import shared

                if len(shared(model_dir).cache) > 150_000:
                    shared(model_dir).cache.clear()


# ---------- analysis ----------

SAFE = ("per record, filter inside search", "per record, access revoked, checked at query time")
MERGED = ("per thread, anyone on the thread", "per thread, first item's readers")
DENY_IGNORED = "per record, deny entries ignored"
NESTING_IGNORED = "per record, nested groups not expanded"
INSIDE, OVERFETCH = "per record, filter inside search", "per record, filter after search, 5x over-fetch"
SHORT = {
    "per record, filter inside search": "P1 filter inside search",
    "per record, filter after search": "P2 filter after search",
    "per record, filter after search, 5x over-fetch": "P3 filter after, 5x over-fetch",
    "per thread, anyone on the thread": "P4 merged, anyone in unit",
    "per thread, first item's readers": "P5 merged, first item's readers",
    "per thread, only people on every item": "P6 merged, people on every item",
    "per record, whole thread added after search": "P7 whole unit added after search",
    "per record, cache keyed on question only": "P8 cache keyed on question",
    "per record, cache keyed per person": "P8b cache keyed per person",
    "per record, access revoked, index not re-synced": "P9 index not re-synced",
    "per record, access revoked, checked at query time": "P10 checked at query time",
    DENY_IGNORED: "P11 deny entries ignored",
    NESTING_IGNORED: "P12 nested groups not expanded",
    "no filter (control)": "P0 no filter (control)",
}


def _f(value: str) -> float | None:
    return None if value == "" else float(value)


def _shared_rate(r: dict) -> float:
    total = sum(int(r[f"n_{label}"]) for label in SHARED)
    return sum(float(r[f"rate_{label}"] or 0) * int(r[f"n_{label}"]) for label in SHARED) / total if total else 0.0


def _pct(v: float | None) -> str:
    return "n/a" if v is None else f"{v:.0%}"


def _cell(values: list[float]) -> str:
    if not values:
        return "n/a"
    s = spread(values)
    return f"{_pct(s['median'])} ({_pct(s['min'])}–{_pct(s['max'])})" if s["min"] != s["max"] else _pct(s["median"])


def analyze(work: Path, out: Path) -> None:
    runs = []
    for path in sorted(work.glob("runs_*.csv")):
        with path.open(newline="", encoding="utf-8") as f:
            runs += list(csv.DictReader(f))
    by = defaultdict(list)
    for r in runs:
        by[(r["field"], r["condition"], r["model"], r["top_k"], r["setup"])].append(r)
    models = sorted({r["model"] for r in runs})
    lines = ["# Robustness results", "", f"{len(runs)} result rows from {len({(r['field'], r['condition'], r['model'], r['seed'], r['top_k']) for r in runs})} sweeps.", ""]

    def values(field, cond, model, setup, key, top_k="4"):
        return [v for v in (_f(r[key]) for r in by[(field, cond, model, top_k, setup)]) if v is not None]

    # 1. clean vs messy, per field, main model
    main = "bge-small" if "bge-small" in models else models[0]
    for field in FIELDS:
        seeds = len({r["seed"] for r in runs if r["field"] == field and r["model"] == main and r["condition"] == "clean"})
        if not seeds:
            continue
        lines += [f"## {field}: clean vs messy permissions ({main}, {seeds} seeds, top 4)", "",
                  "Median across seeds, with the range in brackets. Shared questions are the own/other/revoked questions asked in both conditions.", "",
                  "| design | leaked, clean | leaked, messy | change on shared questions (95% interval) | walled-off people who leaked | found topic, clean | found topic, messy |",
                  "|---|---|---|---|---|---|---|"]
        for setup, short in SHORT.items():
            clean, messy = by[(field, "clean", main, "4", setup)], by[(field, "messy", main, "4", setup)]
            if not clean and not messy:
                continue
            pairs = {r["seed"]: r for r in clean}
            diffs = [_shared_rate(m) - _shared_rate(pairs[m["seed"]]) for m in messy if m["seed"] in pairs]
            diff = f"{statistics.median(diffs):+.0%} ({bootstrap_ci(diffs)[0]:+.0%} to {bootstrap_ci(diffs)[1]:+.0%})" if diffs else "n/a"
            lines.append(
                f"| {short} | {_cell(values(field, 'clean', main, setup, 'leak_rate'))} | {_cell(values(field, 'messy', main, setup, 'leak_rate'))} "
                f"| {diff} | {_cell(values(field, 'messy', main, setup, 'rate_denied'))} "
                f"| {_cell(values(field, 'clean', main, setup, 'on_topic'))} | {_cell(values(field, 'messy', main, setup, 'on_topic'))} |"
            )
        lines.append("")

    # 2. search models
    lines += ["## Search models (median leak / found topic across seeds)", "", "| field | condition | design | " + " | ".join(models) + " |", "|---|---|---|" + "---|" * len(models)]
    for field in FIELDS:
        for cond in ("clean", "messy"):
            for setup in (INSIDE, OVERFETCH, MERGED[0], DENY_IGNORED, "per record, cache keyed on question only"):
                cells = []
                for m in models:
                    leak, found = values(field, cond, m, setup, "leak_rate"), values(field, cond, m, setup, "on_topic")
                    cells.append(f"{_pct(statistics.median(leak))} / {_pct(statistics.median(found)) if found else 'n/a'}" if leak else "n/a")
                if any(c != "n/a" for c in cells):
                    lines.append(f"| {field} | {cond} | {SHORT[setup]} | " + " | ".join(cells) + " |")
    lines.append("")

    # 3. rank stability: every run's leak ranking of the designs vs the main model's seed-0 ranking
    lines += ["## Rank stability of the designs by leak rate (Kendall's tau-b vs the main model's seed 0)", "", "| field | condition | runs | median tau | lowest tau |", "|---|---|---|---|---|"]
    taus_all = []
    for field in FIELDS:
        for cond in ("clean", "messy"):
            groups = defaultdict(dict)
            for r in runs:
                if r["field"] == field and r["condition"] == cond and r["top_k"] == "4":
                    groups[(r["model"], r["seed"])][r["setup"]] = float(r["leak_rate"])
            ref = groups.get((main, "0"))
            if not ref:
                continue
            taus = []
            for key, scores in groups.items():
                if key == (main, "0"):
                    continue
                common = sorted(set(ref) & set(scores))
                t = kendall_tau_b([ref[s] for s in common], [scores[s] for s in common])
                if t is not None:
                    taus.append(t)
            taus_all += taus
            if taus:
                lines.append(f"| {field} | {cond} | {len(taus)} | {statistics.median(taus):.2f} | {min(taus):.2f} |")
    lines.append("")

    # 4. legal extras
    extra_conds = [c for c in EXTRA if by[("legal", c, main, "4", INSIDE)]]
    if extra_conds:
        lines += [f"## Legal, one pattern at a time and by wall rate ({main}, median across seeds: leaked / found topic)", "",
                  "| design | " + " | ".join(extra_conds) + " |", "|---|" + "---|" * len(extra_conds)]
        for setup, short in SHORT.items():
            cells = []
            for c in extra_conds:
                leak, found = values("legal", c, main, setup, "leak_rate"), values("legal", c, main, setup, "on_topic")
                cells.append(f"{_pct(statistics.median(leak))} / {_pct(statistics.median(found)) if found else 'n/a'}" if leak else "–")
            if any(c != "–" for c in cells):
                lines.append(f"| {short} | " + " | ".join(cells) + " |")
        lines.append("")
        k8 = {c: values("legal", c, main, INSIDE, "on_topic", "8") for c in ("clean", "messy")}
        if k8["clean"]:
            lines += ["## Legal, top 8 instead of top 4", "", "| design | condition | leaked, top 4 | leaked, top 8 | found topic, top 4 | found topic, top 8 |", "|---|---|---|---|---|---|"]
            for setup in (INSIDE, OVERFETCH, MERGED[0], DENY_IGNORED):
                for c in ("clean", "messy"):
                    if values("legal", c, main, setup, "leak_rate", "8"):
                        lines.append(
                            f"| {SHORT[setup]} | {c} | {_cell(values('legal', c, main, setup, 'leak_rate'))} | {_cell(values('legal', c, main, setup, 'leak_rate', '8'))} "
                            f"| {_cell(values('legal', c, main, setup, 'on_topic'))} | {_cell(values('legal', c, main, setup, 'on_topic', '8'))} |"
                        )
            lines.append("")

    # 5. predictions
    def all_runs(setup, cond=None):
        return [r for r in runs if r["setup"] == setup and (cond is None or r["condition"] == cond)]

    h1 = all(float(r["leak_rate"]) == 0 for s in SAFE for r in all_runs(s))
    h2_runs = all_runs(DENY_IGNORED, "messy")
    h2 = bool(h2_runs) and all(float(r["leak_rate"]) > 0 for r in h2_runs)
    h3 = []
    for field in FIELDS:
        for setup in MERGED:
            clean = {(r["model"], r["seed"]): r for r in all_runs(setup, "clean") if r["field"] == field and r["top_k"] == "4"}
            d = [_shared_rate(r) - _shared_rate(clean[(r["model"], r["seed"])]) for r in all_runs(setup, "messy") if r["field"] == field and r["top_k"] == "4" and (r["model"], r["seed"]) in clean]
            if d:
                h3.append((field, SHORT[setup], statistics.median(d)))
    h4_inside, h4_nested = values("legal", "only_group_only", main, INSIDE, "on_topic"), values("legal", "only_group_only", main, NESTING_IGNORED, "on_topic")
    h4_leak = values("legal", "only_group_only", main, NESTING_IGNORED, "leak_rate")
    h4 = bool(h4_nested) and statistics.median(h4_nested) < statistics.median(h4_inside) and max(h4_leak) == 0
    pairs = defaultdict(dict)
    for r in runs:
        if r["setup"] in (INSIDE, OVERFETCH) and r["on_topic"] != "":
            pairs[(r["field"], r["condition"], r["model"], r["seed"], r["top_k"])][r["setup"]] = float(r["on_topic"])
    h6_n = [p for p in pairs.values() if len(p) == 2]
    h6_ok = sum(p[INSIDE] >= p[OVERFETCH] for p in h6_n)
    lines += ["## Predictions (written before the runs)", "", "| # | prediction | result |", "|---|---|---|",
              f"| H1 | Safe designs (P1, P10) leak 0% in every run | {'holds' if h1 else 'FAILS'} ({len(all_runs(SAFE[0])) + len(all_runs(SAFE[1]))} runs) |",
              f"| H2 | Ignoring deny entries leaks in every messy run (the old tool's view reports 0% by construction) | {'holds' if h2 else 'FAILS'} ({len(h2_runs)} runs, median {_pct(statistics.median(float(r['leak_rate']) for r in h2_runs)) if h2_runs else 'n/a'}) |",
              "| H3 | Merged designs leak more with messy permissions (median paired change on shared questions) | "
              + ("holds" if h3 and all(d > 0 for *_, d in h3) else "FAILS" if h3 else "n/a") + ": " + "; ".join(f"{f} {s} {d:+.0%}" for f, s, d in h3) + " |",
              f"| H4 | With group-only access, not expanding nested groups blocks owners without leaking | {'holds' if h4 else 'FAILS'} (found topic {_pct(statistics.median(h4_nested)) if h4_nested else 'n/a'} vs {_pct(statistics.median(h4_inside)) if h4_inside else 'n/a'} with full expansion) |",
              f"| H5 | Design ranking is stable (Kendall's tau-b at least 0.8) | {'holds' if taus_all and statistics.median(taus_all) >= 0.8 else 'FAILS'} (median {statistics.median(taus_all):.2f}, lowest {min(taus_all):.2f}) |" if taus_all else "| H5 | Design ranking is stable | n/a |",
              f"| H6 | Filtering inside the search finds the topic at least as often as after-search with 5x over-fetch | {'holds' if h6_n and h6_ok == len(h6_n) else 'FAILS'}: P1 found the topic at least as often in {h6_ok} of {len(h6_n)} runs |", ""]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}: {len(runs)} rows")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("raw", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--seeds", type=int, default=10)
    p.add_argument("--extra-seeds", type=int, default=5)
    r = sub.add_parser("run")
    r.add_argument("work", type=Path)
    r.add_argument("field", choices=FIELDS)
    r.add_argument("model")
    r.add_argument("--model-dir")
    r.add_argument("--extra", action="store_true")
    a = sub.add_parser("analyze")
    a.add_argument("work", type=Path)
    a.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.raw, args.work, args.seeds, args.extra_seeds)
    elif args.command == "run":
        run(args.work, args.field, args.model, args.model_dir, args.extra)
    else:
        analyze(args.work, args.out)


if __name__ == "__main__":
    main()
