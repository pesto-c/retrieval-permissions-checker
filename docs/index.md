# RetrievalPermissionsChecker

**Can content a user isn't allowed to see reach the model in your RAG pipeline?**

RetrievalPermissionsChecker (`rpcheck`) records which documents reach the model for each user, then checks each one against who may read it. It works inside LlamaIndex and Haystack without changing your pipeline. Its sweep runs your own documents through 14 common designs and recommends the safest one that still finds what people ask about.

## What it found on public data

Legal, security and customer-support data, 10 seeds and 3 search models ([full results](robustness.md)):

- **Filtering inside the search, one document per permission unit, never leaked** in all 200 runs. With the bge search models it found the topic 89–100% of the time.
- **Merged chunks leaked on 61–97% of questions.** The only safe way to merge found the topic just 21–35% of the time.
- **Dropping deny rules let walled-off people retrieve the walled document on 92–100% of their questions** (bge search). A tester without deny support reports that pipeline as safe.
- **All 5 people really removed from a Mozilla security bug in the snapshot could still retrieve it** from a stale index. A query-time check fixed all of them.

## Start

```bash
pip install "git+https://github.com/pesto-c/retrieval-permissions-checker"
```

```bash
rpcheck sweep my_docs.jsonl --groups groups.json --out report.md
```

## Guides

- [Test permissions in a LlamaIndex RAG app](guides/llamaindex-permissions.md)
- [Do metadata filters handle deny rules?](guides/deny-rules.md)
- [Ethical walls in legal AI retrieval](guides/ethical-walls.md)
- [Stale permissions after access is revoked](guides/stale-permissions.md)
