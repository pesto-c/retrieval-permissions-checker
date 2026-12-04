"""A response/context cache in front of any adapter, keyed the way many app caches are."""

import re

from ..core import Context, Principal, Record

SCOPES = ("global", "principal")


class CachedAdapter:
    """scope="global" keys on the question only; scope="principal" adds who is asking.

    invalidate_on_change=False models a cache that outlives a permission change at the source.
    """

    def __init__(self, inner, scope: str = "global", invalidate_on_change: bool = True):
        if scope not in SCOPES:
            raise ValueError(f"scope must be one of {SCOPES}, got {scope!r}")
        self.inner, self.scope, self.invalidate_on_change = inner, scope, invalidate_on_change
        self.cache: dict[tuple, Context] = {}

    @property
    def disposable(self) -> bool:
        return getattr(self.inner, "disposable", False)

    @property
    def chunks(self) -> int:
        return getattr(self.inner, "chunks", 0)

    def reset(self) -> None:
        self.inner.reset()
        self.cache.clear()

    def ingest(self, records: list[Record]) -> None:
        self.inner.ingest(records)
        self.cache.clear()

    def on_source_change(self, records: list[Record]) -> None:
        sync = getattr(self.inner, "on_source_change", None)
        if sync:
            sync(records)
        if self.invalidate_on_change:
            self.cache.clear()

    def context_for(self, who: Principal, query: str) -> Context:
        key = (" ".join(re.findall(r"[a-z0-9]+", query.lower())),) + ((who.name,) if self.scope == "principal" else ())
        if key in self.cache:
            hit = self.cache[key]
            return Context(hit.final, trace=[("cache", hit.final)], sources=hit.sources)
        context = self.inner.context_for(who, query)
        self.cache[key] = context
        return context
