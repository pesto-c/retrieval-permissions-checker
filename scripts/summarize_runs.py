"""Collect results/runs/*.md (from sector_seeds.py) into one table: leaked / found the topic, per setup and run.

python scripts/summarize_runs.py results/runs results/summary.md
"""

import re
import sys
from pathlib import Path

ROW = re.compile(r"^\| (.+?) \| ([\d.]+)% \(([\d.]+)%-([\d.]+)%\) \| (\d+) / (\d+) \| [^|]+ \| (\d+%|-) \|$")


def read(path: Path) -> dict[str, tuple[str, str, str]]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            out[m[1]] = (m[2], f"{m[3]}-{m[4]}", m[7])
    return out


def main(runs: Path, out: Path) -> None:
    files = sorted(p for p in runs.glob("*.md") if not p.name.startswith("lag_"))
    tables = {p.stem: read(p) for p in files}
    setups = list(dict.fromkeys(s for t in tables.values() for s in t))
    lines = ["Leaked % / found the topic %, pooled over 20 seeds. Run names: field_search_top-k.", ""]
    lines += ["| setup | " + " | ".join(tables) + " |", "|---|" + "---|" * len(tables)]
    for s in setups:
        cells = [f"{t[s][0]} / {t[s][2]}" if s in t else "" for t in tables.values()]
        lines.append(f"| {s} | " + " | ".join(cells) + " |")
    lag = sorted(runs.glob("lag_*.md"))
    if lag:
        lines += ["", "Re-sync lag: leaked % for 'access revoked, index not re-synced' (95% interval), 10 seeds, lexical.", "",
                  "| field | re-checked at | leaked |", "|---|---|---|"]
        for p in lag:
            _, field, when = p.stem.split("_", 2)
            r = read(p).get("per record, access revoked, index not re-synced")
            if r:
                lines.append(f"| {field} | {when} | {r[0]}% ({r[1]}%) |")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
