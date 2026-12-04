"""Shared ingestion shapes.

per_record          each permission unit is its own source document (recommended by the findings)
container_tagged    one source document per container; every chunk is tagged with the strictest
                    group of the records it holds text from
container_inherited one source document per container; chunks inherit the container's opening tag
"""

import re

from ..core import Record

INGESTION = ("per_record", "container_tagged", "container_inherited")
_MARKER = re.compile(r"cf[0-9a-f]{12}")


SEARCH = ("lexical", "bge")


def check_search(search: str, model_dir: str | None) -> None:
    check_option("search", search, SEARCH)
    if search == "bge" and not model_dir:
        raise ValueError("search='bge' needs model_dir: a folder with onnx/model.onnx and tokenizer.json")


def check_option(name: str, value: str, allowed: tuple) -> None:
    if value not in allowed:
        raise ValueError(f"{name} must be one of {allowed}, got {value!r}")


def containers(records: list[Record]) -> dict[str, list[Record]]:
    grouped: dict[str, list[Record]] = {}
    for record in sorted(records, key=lambda r: (r.container, r.position)):
        grouped.setdefault(record.container, []).append(record)
    return grouped


class Tagger:
    """Stands in for a pipeline that knows which section each chunk came from."""

    def __init__(self, records: list[Record]):
        self.group_of = {m: r.group for r in records for m in _MARKER.findall(r.text)}

    def strictest(self, text: str) -> str:
        groups = [self.group_of[m] for m in _MARKER.findall(text)]
        if not groups:
            raise ValueError("chunk holds no marker, cannot tell which record it came from")
        return next((g for g in groups if g.startswith("internal:")), groups[0])
