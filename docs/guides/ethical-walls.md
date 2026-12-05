# Testing ethical walls in legal AI retrieval

**Short answer:** an ethical wall holds in a RAG system only if every design choice between the document store and the model respects it: indexing, merging, filtering, caching and re-syncing. Test it with questions from the walled-off lawyers themselves, against data that has the wall as a deny rule.

## What fails, measured

On 1,863 public court opinions with matter teams taken from the attorneys of record, plus modeled walls, team folders and firm-wide shares, over 10 seeds ([results](../robustness.md), [data](https://github.com/pesto-c/retrieval-permissions-checker/blob/main/DATA.md)):

| Design | Questions that leaked |
|---|---|
| One document per matter, filtered inside the search | **0%** |
| Shared precedent folder per court, readable by anyone on any matter in it | 76% (clean) to 97% (with walls and shares) |
| Allow-list filter that ignores the wall | walled-off lawyers got the walled matter on **92%** of their questions |
| Cache keyed on the question only | 4–6% |

## What helps

- **Per-matter documents, never per-folder digests.** Merging across matters mixed people with different access in 43 of 43 courts.
- **Put the case title in the indexed text.** It raised found-the-right-case from 57% to 92%, still with no leaks ([field results](../fields.md)).
- **Make the wall a deny rule** and resolve it before indexing.
- **Check again at query time,** so staffing changes take effect before the next re-index.
- **Watch broad shares:** in the messy condition, most lawyers removed from a matter still had access through a team or firm-wide share.

## Run it on your own matters

```bash
rpcheck sweep matters.jsonl --groups groups.json --out walls.md
```

Each row is one document: `id`, `text`, `readers` (the matter team), `deny` (the wall) and `container` (the folder). The report recommends the safest design that still finds the matter, and `--check` fails CI if your design leaks. Results are evidence for the questions asked, not a proof of compliance.
