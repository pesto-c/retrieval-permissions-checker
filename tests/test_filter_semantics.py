"""Characterization tests: what real in-process vector stores did on the pinned versions.

A failure here means a store changed its filter behaviour, which is worth knowing.
"""

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("filter_semantics", Path(__file__).parents[1] / "scripts" / "filter_semantics.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

SIMPLE, CHROMA, QDRANT = probe.STORES


@pytest.mark.parametrize("store", [SIMPLE, CHROMA, QDRANT])
@pytest.mark.parametrize("name", ["allow: == public", "allow: in [public]"])
def test_allow_lists_return_only_the_allowed_tag(store, name):
    assert probe.returned(probe.STORES[store], probe.FILTERS[name]) == ["public"]


@pytest.mark.parametrize(
    ("store", "name", "expected"),
    [
        (SIMPLE, "deny: != internal", ["Internal", "public", "untagged"]),
        (CHROMA, "deny: != internal", ["Internal", "public", "untagged"]),
        (QDRANT, "deny: != internal", ["Internal", "public"]),
        (QDRANT, "deny: NOT(== internal)", ["Internal", "public", "untagged"]),
    ],
)
def test_deny_lists_let_through_unexpected_chunks(store, name, expected):
    assert probe.returned(probe.STORES[store], probe.FILTERS[name]) == expected
