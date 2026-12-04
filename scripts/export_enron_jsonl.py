"""Write one seed's Enron sample as contextfence JSONL (keep the output outside the project: it holds email text).

python scripts/export_enron_jsonl.py <parquet> <out.jsonl> [seed]
"""

import json
import sys

from contextfence.datasets.enron import email_workload, read_parquet

parquet, out = sys.argv[1], sys.argv[2]
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
load = email_workload(read_parquet(parquet), people=20, queries_per_person=4, seed=seed, max_threads=500)
with open(out, "w", encoding="utf-8") as f:
    f.writelines(json.dumps({"id": r.id, "text": r.text, "readers": sorted(r.readers), "container": r.container}) + "\n" for r in load.records)
print(f"{len(load.records)} rows")
