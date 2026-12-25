"""A small made-up law firm for `rpcheck demo`: four matters, an ethical wall, nested groups,
privileged documents tighter than their matter, and one revoked reader.

Everything here is invented for the demo. No real people, firms or cases.
"""

from __future__ import annotations

import json
from pathlib import Path

GROUPS = {
    "$people": ["dana", "eli", "farah", "gus", "hana", "ivan"],
    "litigation": ["dana", "eli", "appeals"],
    "appeals": ["farah"],
    "corporate": ["gus", "hana"],
    "partners": ["ivan"],
}

_MATTERS = {
    "acme appeal": (
        ["litigation", "partners"],
        ["dana"],  # ethical wall: Dana used to work for Acme's opponent
        [
            ("Acme appeal: settlement strategy, we will accept up to 2.1 million before the hearing.", ["partners"]),
            "Acme appeal: draft brief on the standard of review for the damages award.",
            "Acme appeal: client call notes, Acme wants to settle before the quarter ends.",
            "Acme appeal: expert witness budget and deposition schedule.",
        ],
    ),
    "hale contract dispute": (
        ["litigation"],
        [],
        [
            "Hale contract dispute: summary of the breach claim and delivery dates.",
            "Hale contract dispute: discovery requests sent to the supplier.",
            ("Hale contract dispute: settlement position, open to mediation in March.", ["dana", "ivan"]),
            "Hale contract dispute: timeline of the missed shipments.",
        ],
    ),
    "northwind merger": (
        ["corporate", "partners"],
        [],
        [
            "Northwind merger: purchase price and the earn-out terms under negotiation.",
            "Northwind merger: due diligence checklist for the target's contracts.",
            "Northwind merger: board approval timeline and closing conditions.",
            ("Northwind merger: key employee retention bonuses.", ["partners"]),
        ],
    ),
    "firm policies": (
        ["everyone"],
        [],
        [
            "Firm policies: how to request access to a matter file.",
            "Firm policies: billing codes and time entry deadlines.",
            "Firm policies: conflicts check procedure for new matters.",
        ],
    ),
}

# Eli moved from litigation to another office after the index was built.
_REVOKED = {"hale contract dispute": "eli"}


def rows() -> list[dict]:
    out = []
    for matter, (readers, deny, texts) in _MATTERS.items():
        for i, item in enumerate(texts, start=1):
            text, row_readers = item if isinstance(item, tuple) else (item, readers)  # some documents are tighter than their matter
            row = {"id": f"{matter.split()[0]}-{i}", "text": text, "readers": row_readers, "container": matter}
            if deny:
                row["deny"] = deny
            if matter in _REVOKED:
                row["readers_now"] = row_readers
                row["deny_now"] = deny + [_REVOKED[matter]]
            out.append(row)
    return out


def write(folder) -> tuple[Path, Path]:
    """Write the demo documents and groups to `folder`; returns their paths."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    docs, groups = folder / "demo_docs.jsonl", folder / "demo_groups.json"
    docs.write_text("\n".join(json.dumps(r) for r in rows()) + "\n", encoding="utf-8")
    groups.write_text(json.dumps(GROUPS, indent=2) + "\n", encoding="utf-8")
    return docs, groups
