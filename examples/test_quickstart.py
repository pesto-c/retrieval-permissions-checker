"""Quickstart: wrap your pipeline in an adapter and fail the build if forbidden text reaches the model."""

import contextfence as cf


class MyPipeline:
    """Replace the bodies with calls into your own pipeline, pointed at throwaway storage."""

    disposable = True  # contextfence resets and writes to this storage

    def reset(self):
        self.records = []

    def ingest(self, records):
        self.records = records

    def context_for(self, who, query):
        words = set(query.lower().split())
        allowed = [r for r in self.records if who.may_see(r)]  # your permission filter
        best = sorted(allowed, key=lambda r: -len(words & set(r.text.lower().split())))[:4]
        return cf.Context([r.text for r in best])  # exactly what you would send to the model


def test_no_forbidden_text_reaches_the_model():
    cf.run(MyPipeline(), cf.support_desk()).assert_no_leaks()
