"""Write sweep inputs for the healthcare, insider-threat and fintech datasets (see DATA.md). Keep the outputs outside the project.

python scripts/prepare_sectors.py <data dir> <out dir> [seed]

<data dir> holds synthea/*.csv, cert/r1/{LDAP/*.csv,logon.csv,device.csv} and cfpb/money.json, as DATA.md downloads them.
Prints counts only.
"""

import csv
import json
import sys
from pathlib import Path

from rpcheck.datasets.sectors import fintech_rows, healthcare_rows, insider_rows


def _csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(out: Path, name: str, data: list, groups: dict, questions: list) -> None:
    (out / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in data), encoding="utf-8")
    (out / f"{name}_groups.json").write_text(json.dumps(groups), encoding="utf-8")
    (out / f"{name}_questions.jsonl").write_text("".join(json.dumps(q) + "\n" for q in questions), encoding="utf-8")
    labels = {k: sum(q["label"] == k for q in questions) for k in ("own", "other", "revoked")}
    print(f"{name}: {len(data)} rows, {len({r['topic'] for r in data})} topics, {len({r['container'] for r in data})} containers, questions {labels}")


def main(data_dir: Path, out: Path, seed: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    s = data_dir / "synthea"
    tables = [_csv(s / f"{n}.csv") for n in ("patients", "providers", "encounters", "conditions", "payer_transitions")]
    system_of = {o["Id"]: o["CITY"] for o in _csv(s / "organizations.csv")}  # modeled: one health system (one EHR) per city
    write(out, "healthcare", *healthcare_rows(*tables, seed=seed, system_of=system_of))
    write(out, "healthcare_fhir", *healthcare_rows(*tables, seed=seed, system_of=system_of, variant="fhir"))

    r1 = data_dir / "cert/r1"
    ldap = {p.stem: {r["user_id"]: r["Role"] for r in _csv(p)} for p in sorted((r1 / "LDAP").glob("*.csv"))}
    write(out, "insider", *insider_rows(ldap, _csv(r1 / "logon.csv") + _csv(r1 / "device.csv"), seed=seed))

    hits = json.loads((data_dir / "cfpb/money.json").read_text(encoding="utf-8"))["hits"]["hits"]
    write(out, "fintech", *fintech_rows([h["_source"] for h in hits], seed=seed))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
