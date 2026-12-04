"""Compare two matrix result files run by run, matched by settings rather than by row order."""

import json
import sys
from pathlib import Path

KEY = ("search", "framework", "ingestion", "retrieval", "recheck", "size", "top_k", "seed")
FIELDS = ("verdict", "leaking_queries", "useful_queries", "changed_queries", "chunks")


def load(path):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))["rows"]
    return {tuple(r.get(k, "lexical") if k == "search" else r[k] for k in KEY): r for r in rows}


if __name__ == "__main__":
    a, b = load(sys.argv[1]), load(sys.argv[2])
    if a.keys() != b.keys():
        raise SystemExit(f"different run sets: {len(a.keys() ^ b.keys())} runs in only one file")
    differ = [k for k in a if any(a[k][f] != b[k][f] for f in FIELDS)]
    print(f"{sys.argv[3] if len(sys.argv) > 3 else 'compare'}: {len(a)} runs matched by settings, {len(differ)} differ")
