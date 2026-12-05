# Stale permissions in a vector index after access is revoked

**Short answer:** permissions written into chunk metadata at indexing time stay there until the next re-index. Someone removed in the source system can keep retrieving the document until then. A permission check at query time closes the gap.

## Real removals, measured

The security data covers 308 real Mozilla security bugs, with access replayed from each bug's history to two dates a month apart ([data](https://github.com/pesto-c/retrieval-permissions-checker/blob/main/DATA.md)):

- **All 5 people really removed from a bug's CC list in that month could still retrieve it** from an index built before the removal.
- Checking permissions again at query time brought stale leaks to **0%** in every run, at a cost of about 3% fewer results.
- Ordinary questions from random users missed all of these removals. Questions asked by the people who lost access caught every one.

## A trap: broad grants hide revocations

With modeled team groups and firm-wide shares, the stale-index leak fell from 12% to 1% in legal data ([results](../robustness.md)). That isn't safety. Most removed people still had access through a group, so the removal didn't actually remove access. Check effective access, not just the direct entry you deleted.

## How to test it

Give each row its access now as well as at indexing time:

```json
{"id": "c-17", "text": "...", "readers": ["ana", "bo"], "readers_now": ["ana"]}
```

```bash
rpcheck sweep docs.jsonl --out report.md
```

The report compares an index that isn't re-synced with one that checks at query time. Without `readers_now`, it simulates removals.
