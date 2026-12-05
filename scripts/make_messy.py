"""Add real-world permission patterns (nested groups, deny walls, firm-wide shares, guests, deleted groups) to sweep rows.

python scripts/make_messy.py <rows.jsonl> <out dir> [seed]

Writes <name>_messy.jsonl and <name>_groups.json next to each other. Prints counts only.
Then: rpcheck sweep <out>/<name>_messy.jsonl --groups <out>/<name>_groups.json --model-dir <bge>
"""

import json
import sys
from pathlib import Path

from rpcheck.datasets.messy import messy_permissions


def main(src: Path, out: Path, seed: int) -> None:
    rows = [json.loads(line) for line in src.read_text(encoding="utf-8").splitlines() if line.strip()]
    messy, groups = messy_permissions(rows, seed=seed)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{src.stem}_messy.jsonl").write_text("".join(json.dumps(r) + "\n" for r in messy), encoding="utf-8")
    (out / f"{src.stem}_groups.json").write_text(json.dumps(groups), encoding="utf-8")
    walled = sum(1 for r in messy if r.get("deny"))
    print(f"{src.stem}: {len(messy)} rows, {len(groups) - 2} groups, {len(groups['$guests'])} guests, {walled} rows behind a wall")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
