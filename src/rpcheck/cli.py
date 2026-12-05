"""rpcheck sweep DATA [options]   or   rpcheck sweep --config rpcheck.toml

Exit codes: 0 ok, 1 the --check setup leaked, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tomllib
from pathlib import Path

DEFAULTS = {"people": 20, "per_person": 4, "top_k": 4, "revoke": 0.1, "seed": 0, "chunk_size": 256}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rpcheck")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("sweep", help="run your documents through common retrieval designs and compare leaks")
    s.add_argument("data", nargs="?", help="JSONL or CSV: id, text, readers, optional container")
    s.add_argument("--config", help="TOML file with the same settings (command-line values win)")
    s.add_argument("--groups", help="JSON file mapping a group name to its members (groups may nest; optional $people and $guests)")
    s.add_argument("--questions", help="JSONL: user, question, optional about and label; generated if left out")
    s.add_argument("--people", type=int, help="people asking generated questions (default 20)")
    s.add_argument("--per-person", type=int, help="generated questions per person (default 4)")
    s.add_argument("--top-k", type=int, help="items retrieved per question (default 4)")
    s.add_argument("--revoke", type=float, help="share of multi-reader rows that lose a reader after indexing (default 0.1)")
    s.add_argument("--seed", type=int)
    s.add_argument("--chunk-size", type=int)
    s.add_argument("--model-dir", help="bge-small-en-v1.5 folder for real-model search; lexical search if left out")
    s.add_argument("--out", help="write the report here as Markdown")
    s.add_argument("--check", help="exit 1 if this setup leaks (for CI): name it as in the report")
    return parser


def main(argv: list[str] | None = None) -> int:
    from .sweep import SETUPS, denied_questions, load_data, load_permissions, load_questions, load_readers_now, make_questions, report, summarize, sweep

    args = vars(_parser().parse_args(argv))
    settings = dict(DEFAULTS)
    if args.get("config"):
        with open(args["config"], "rb") as f:
            settings.update(tomllib.load(f))
    settings.update({k: v for k, v in args.items() if v is not None and k not in ("command", "config")})
    settings.setdefault("model_dir", os.environ.get("RPCHECK_MODEL_DIR"))
    if not settings.get("data"):
        print("rpcheck: give a data file or a config with `data`", file=sys.stderr)
        return 2
    check = settings.get("check")
    if check and check not in SETUPS:
        print(f"rpcheck: unknown setup {check!r}; choose one of:\n  " + "\n  ".join(SETUPS), file=sys.stderr)
        return 2
    try:
        groups = json.loads(Path(settings["groups"]).read_text(encoding="utf-8")) if settings.get("groups") else None
        records = load_data(settings["data"], groups)
        now = load_readers_now(settings["data"], groups)
        perms = load_permissions(settings["data"], groups)
        questions = (
            load_questions(settings["questions"]) if settings.get("questions")
            else make_questions(records, settings["people"], settings["per_person"], settings["seed"], perms.denied)
        )
        if settings.get("questions"):
            questions += denied_questions(records, questions, perms.denied, settings["people"] * settings["per_person"], settings["seed"])
    except (OSError, ValueError, KeyError) as error:
        print(f"rpcheck: {error}", file=sys.stderr)
        return 2
    if not questions:
        print("rpcheck: no questions to ask", file=sys.stderr)
        return 2
    rows = sweep(
        records, questions, settings["top_k"], settings["revoke"], settings["seed"], settings.get("model_dir"), settings["chunk_size"], now, perms.variants,
    )
    messy = groups or perms.deny_rows or perms.everyone_rows
    summary = summarize(records, questions, settings["top_k"], None if now else settings["revoke"], settings.get("model_dir"), perms if messy else None)
    text = report(rows, summary)
    if settings.get("out"):
        with open(settings["out"], "w", encoding="utf-8") as f:
            f.write(text)
    print(text)
    if check:
        row = next(r for r in rows if r.setup == check)
        if row.leak_rate > 0:
            print(f"FAIL: {check} leaked on {row.leak_rate:.0%} of questions", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
