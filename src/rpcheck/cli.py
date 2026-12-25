"""rpcheck sweep DATA [options]   or   rpcheck sweep --config rpcheck.toml
rpcheck validate DATA [--groups G]   check an export before a sweep (no search library needed)
rpcheck demo [--write DIR]            run on a small made-up law firm

Exit codes: 0 ok, 1 the --check setup leaked, 2 bad input or missing install.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import tomllib
from pathlib import Path

INSTALL_HINT = (
    'rpcheck: the sweep needs LlamaIndex, which the plain install leaves out. Install it with:\n'
    '  pip install "retrieval-permissions-checker[llamaindex] @ git+https://github.com/pesto-c/retrieval-permissions-checker"'
)
OFFLINE_HINT = (
    "rpcheck: the first sweep downloads a public tokenizer file (about 1.7 MB, no data of yours is sent) and could not reach it.\n"
    "On a machine without internet, copy the file from a connected machine and set TIKTOKEN_CACHE_DIR. See docs/privacy.md."
)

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
    s.add_argument("--json", help="also write the results as JSON (counts and setup names only, no document text)")
    s.add_argument("--junit", help="also write JUnit XML for CI test dashboards (one test per setup; with --check, only that setup)")
    s.add_argument("--check", help="exit 1 if this setup leaks (for CI): name it as in the report")
    v = sub.add_parser("validate", help="check an export for lost permissions before a sweep")
    v.add_argument("data", help="JSONL or CSV, as for sweep")
    v.add_argument("--groups", help="JSON file mapping a group name to its members")
    d = sub.add_parser("demo", help="run a sweep on a small made-up law firm")
    d.add_argument("--write", metavar="DIR", help="write the demo files here instead of running the sweep")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = vars(_parser().parse_args(argv))
    if args["command"] == "validate":
        return _validate(args["data"], args.get("groups"))
    if args["command"] == "demo":
        return _demo(args.get("write"))
    return _sweep(args)


def _validate(data: str, groups_path: str | None) -> int:
    from .sweep import check_input, load_data, load_permissions

    try:
        groups = json.loads(Path(groups_path).read_text(encoding="utf-8")) if groups_path else None
        records = load_data(data, groups)
        perms = load_permissions(data, groups)
    except (OSError, ValueError, KeyError) as error:
        print(f"rpcheck: {error}", file=sys.stderr)
        return 2
    containers = len({r.container for r in records})
    print(f"{len(records)} rows in {containers} containers. {perms.describe()}")
    warnings = check_input(records, perms)
    for w in warnings:
        print(f"Warning: {w}")
    if not warnings:
        print("No signs of lost permissions. Next: rpcheck sweep " + data + (f" --groups {groups_path}" if groups_path else ""))
    return 0


def _demo(folder: str | None) -> int:
    from . import demo

    if folder:
        docs, groups = demo.write(folder)
        print(f"Wrote {docs} and {groups}.\nRun: rpcheck sweep {docs} --groups {groups}")
        return 0
    with tempfile.TemporaryDirectory(prefix="rpcheck-demo-") as tmp:
        docs, groups = demo.write(tmp)
        print("A made-up law firm: 4 matters, an ethical wall that blocks Dana from the Acme appeal, nested groups,")
        print("and Eli, who lost access to the Hale dispute after the search index was built.\n")
        code = _sweep({"command": "sweep", "data": str(docs), "groups": str(groups), "people": 6, "per_person": 4})
    if code == 0:
        print("Try it on your own data: export one row per document with its readers, then run")
        print("  rpcheck validate docs.jsonl --groups groups.json")
        print("  rpcheck sweep docs.jsonl --groups groups.json --out report.md")
    return code


def _sweep(args: dict) -> int:
    from .sweep import (
        SETUPS,
        check_input,
        denied_questions,
        load_data,
        load_permissions,
        load_questions,
        load_readers_now,
        make_questions,
        report,
        report_json,
        report_junit,
        summarize,
        sweep,
    )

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
    try:
        rows = sweep(
            records, questions, settings["top_k"], settings["revoke"], settings["seed"], settings.get("model_dir"), settings["chunk_size"], now,
            perms.variants,
        )
    except ModuleNotFoundError as error:
        if (error.name or "").startswith("llama_index"):
            print(INSTALL_HINT, file=sys.stderr)
            return 2
        raise
    except Exception as error:
        if "openaipublic" in str(error) or "tiktoken" in str(error):
            print(OFFLINE_HINT, file=sys.stderr)
            return 2
        raise
    messy = groups or perms.deny_rows or perms.everyone_rows
    summary = summarize(records, questions, settings["top_k"], None if now else settings["revoke"], settings.get("model_dir"), perms if messy else None)
    warnings = check_input(records, perms)
    text = report(rows, summary, warnings)
    outputs = {"out": text, "json": report_json(rows, summary, warnings), "junit": report_junit(rows, check)}
    for key, content in outputs.items():
        if settings.get(key):
            Path(settings[key]).write_text(content, encoding="utf-8")
    print(text)
    if check:
        row = next(r for r in rows if r.setup == check)
        if row.leak_rate > 0:
            print(f"FAIL: {check} leaked on {row.leak_rate:.0%} of questions", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
