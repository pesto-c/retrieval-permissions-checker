# How to test document-level permissions in a LlamaIndex RAG app

**Short answer:** record which nodes reach response synthesis for each user, then check every one against your real permission system. Do it for questions about the user's own documents *and* about documents they may not read. RetrievalPermissionsChecker does this through LlamaIndex's own instrumentation, without changing your pipeline.

## Why checking the answer isn't enough

A restricted document can reach the model while the answer still looks fine. The model may paraphrase it, summarize around it, or cite it. Output checks miss this. The reliable signal is the context: which nodes were handed to the synthesizer.

## Audit your pipeline as it is

```python
import rpcheck
from rpcheck.capture import LlamaIndexCapture

alice = rpcheck.Principal("alice", frozenset({"litigation"}))
queries = [
    rpcheck.Query(alice, "What did the court decide in the Acme appeal?", label="own"),
    rpcheck.Query(alice, "What is the settlement amount in the Northwind matter?", label="other"),
]

def authorize(who, source_id):
    return my_acl.can_read(who.name, source_id)  # your real permission check

with LlamaIndexCapture() as capture:
    report = rpcheck.audit_pipeline(lambda who, q: engine_for(who).query(q), queries, authorize, capture)

report.assert_no_leaks()  # fails CI if any restricted node reached the model
```

`LlamaIndexCapture` records the nodes after retrieval and every post-processor, so re-rankers, window expansion and auto-merging are all covered. Point the pipeline at throwaway storage.

## Choose a design before you build

```bash
rpcheck sweep my_docs.jsonl --groups groups.json --out report.md
```

The sweep runs your documents through 14 common designs and recommends the safest one that still finds what people ask about. Measured on public legal, security and support data, over 10 seeds and 3 search models ([results](../robustness.md)):

| Design | Questions that leaked |
|---|---|
| One node per permission unit, metadata filter inside the search | **0%** in every run |
| Filter after the search, 5× over-fetch | 0%, finding the topic as often as filtering inside the search, or within about 3 points |
| Merged chunks (thread, folder, court) readable by anyone in the unit | 61–97% |
| Cache keyed on the question only | 4–18% |
| Index not re-synced after access changes | up to 18% |

## Checklist

- One node per permission unit, with the readers in metadata, filtered **inside** the search (`MetadataFilters`).
- No merging across permission units: no parent documents, digests or window expansion that crosses units.
- Cache keys include the user.
- Check permissions again at query time, so revocations take effect before the next re-index.
- Resolve deny rules and nested groups before indexing (see [deny rules](deny-rules.md)).
