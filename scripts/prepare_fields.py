"""Write sweep inputs for the legal, security and consumer datasets (see DATA.md). Keep the outputs outside the project.

python scripts/prepare_fields.py <data dir> <out dir> [seed]

<data dir> holds coldcases/<parquet>, bugzilla/mozilla_sec_bugs.jsonl and twcs/twcs.csv, as DATA.md downloads them.
Prints counts only.
"""

import csv
import json
import sys
from pathlib import Path

from rpcheck.datasets.fields import consumer_rows, legal_rows, security_rows

COLD = "coldcases/part-00000-bd7b5d85-e1bd-440b-8817-95ec234884f3-c000.gz.parquet"


def write(out: Path, name: str, data: list, questions: list) -> None:
    (out / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in data), encoding="utf-8")
    (out / f"{name}_questions.jsonl").write_text("".join(json.dumps(q) + "\n" for q in questions), encoding="utf-8")
    print(f"{name}: {len(data)} rows, {len({r['topic'] for r in data})} topics, {len({r['container'] for r in data})} containers, {len(questions)} questions")


def main(data_dir: Path, out: Path, seed: int) -> None:
    import pyarrow.parquet as pq

    out.mkdir(parents=True, exist_ok=True)
    columns = ["id", "case_name_short", "case_name", "attorneys", "court_short_name", "opinions"]
    table = pq.ParquetFile(data_dir / COLD)
    cases = [c for g in range(3) for c in table.read_row_group(g, columns=columns).to_pylist()]  # about 90,000 cases
    write(out, "legal", *legal_rows(cases, seed=seed))
    write(out, "legal_titled", *legal_rows(cases, seed=seed, title_in_text=True))

    bugs = [json.loads(line) for line in (data_dir / "bugzilla/mozilla_sec_bugs.jsonl").read_text(encoding="utf-8").splitlines()]
    write(out, "security", *security_rows(bugs, seed=seed))

    with (data_dir / "twcs/twcs.csv").open(newline="", encoding="utf-8") as f:
        tweets = list(csv.DictReader(f))
    write(out, "consumer", *consumer_rows(tweets, agents_per_brand=1, seed=seed))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
