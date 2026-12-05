"""Snapshot Mozilla security bugs that were restricted and are now public, with their access history.

python scripts/fetch_bugzilla.py <out.jsonl> [salt]

Query (public Bugzilla REST API, no login): keywords sec-high or sec-critical, resolution FIXED,
created 2023-01-01 to 2024-12-31. Only bugs an anonymous user can now read are returned.
People are stored as salted hashes, never as names or emails. Comment text is stored as published.
"""

import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request

API = "https://bugzilla.mozilla.org/rest"
QUERY = {
    "keywords": "sec-high,sec-critical", "keywords_type": "anywords", "resolution": "FIXED",
    "f1": "creation_ts", "o1": "greaterthaneq", "v1": "2023-01-01",
    "f2": "creation_ts", "o2": "lessthan", "v2": "2025-01-01",
    "include_fields": "id,product,component,summary,creation_time,creator,assigned_to,groups",
}


def get(path: str, params: dict | list) -> dict:
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": "rpcheck-research/0.1", "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except OSError:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed: {url}")


def main(out: str, salt: str) -> None:
    def who(value: str) -> str:
        return hashlib.sha256((salt + value.lower()).encode()).hexdigest()[:12]

    bugs = sorted(get("bug", QUERY)["bugs"], key=lambda b: b["id"])
    with open(out, "w", encoding="utf-8") as f:
        for i in range(0, len(bugs), 20):
            batch = bugs[i : i + 20]
            ids = [("ids", b["id"]) for b in batch]
            comments = get(f"bug/{batch[0]['id']}/comment", ids)["bugs"]
            history = {h["id"]: h["history"] for h in get(f"bug/{batch[0]['id']}/history", ids)["bugs"]}
            for b in batch:
                events = []
                for h in history.get(b["id"], []):
                    for c in h["changes"]:
                        if c["field_name"] in ("cc", "bug_group", "assigned_to"):
                            split = (lambda s: [x.strip() for x in s.split(",") if x.strip()])
                            names = c["field_name"] != "bug_group"
                            events.append({
                                "when": h["when"], "field": c["field_name"],
                                "removed": [who(x) if names else x for x in split(c["removed"])],
                                "added": [who(x) if names else x for x in split(c["added"])],
                            })
                row = {
                    "id": b["id"], "product": b["product"], "component": b["component"], "summary": b["summary"],
                    "created": b["creation_time"], "creator": who(b["creator"]), "assignee": who(b["assigned_to"]),
                    "groups_now": b["groups"], "events": events,
                    "comments": [
                        {"author": who(c["creator"]), "time": c["time"], "text": c["text"]}
                        for c in comments[str(b["id"])]["comments"] if not c.get("is_private")
                    ],
                }
                f.write(json.dumps(row) + "\n")
            time.sleep(1)
    print(f"{len(bugs)} bugs")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "rpcheck")
