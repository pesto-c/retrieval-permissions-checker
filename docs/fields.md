# Legal, security and consumer: results on real data

The data and the assumptions behind each field are in [DATA.md](../DATA.md); full tables are in `results/field_*.md`. Every run below used bge-small-en-v1.5 search with top 4, and two full runs per field gave byte-identical reports. "Thread" in the setup names means the field's merge unit: the court (legal), the product component (security), or the brand (consumer).

## 1. Validation: is the permission problem real in each field?

| Field | Data | Merge units mixing people with different access | Real permission changes |
|---|---|---|---|
| Legal | 1,863 opinions from 1,550 cases in 59 courts; 20 attorneys ask 75 questions | 43 of 43 (100%) | None in the data (10% simulated) |
| Security | 6,893 comments on 308 Mozilla security bugs in 82 components; 20 people ask 80 questions, plus 5 asked by people who lost access | 46 of 82 (56%) | Yes: 50 rows lost a reader between 2024-07-01 and 2024-08-01 (CC removals) |
| Consumer | 2,810 tweets in 480 conversations from 8 brands; 20 customers and 8 brand agents ask 92 questions | 8 of 8 (100%) | None in the data (10% simulated) |

In all three fields, any design that merges documents beyond the unit of permission merges people with different access. That is the same pattern as Enron (72% of threads).

## 2. Performance: leak rate and usefulness

Each cell shows the share of questions that leaked, then the share that found the topic asked about.

| Design | Legal | Security | Consumer |
|---|---|---|---|
| **Per record, filter inside search** | **0% / 57%** | **0% / 98%** | **0% / 100%** |
| Per record, filter after search | 0% / 40% (0.6 items) | 0% / 98% (2.1 items) | 0% / 97% (0.7 items) |
| Merged, anyone in the unit may read | 75% / 50% | 62% / 98% | 65% / 75% |
| Merged, first item's readers | 24% / 35% | 61% / 50% | 0% / 36% |
| Merged, only people on every item | 0% / 28% | 0% / 20% | 0% / 36% |
| Whole unit added after search | 80% / 95% | 86% / 100% | 65% / 100% |
| Cache keyed on question only | 3% / 55% | 9% / 85% | 5% / 92% |
| Access changed, index not re-synced | 12% (simulated) | **6%: all 5 people who really lost access still got the bug** | 17% (simulated) |
| Access changed, checked at query time | 0% | 0% | 0% |
| No filter (control) | 99% | 49% | 95% |

**What holds in every field:**
- One document per permission unit, filtered inside the search, is the only design that is always safe and never the least useful. The sweep recommended it in all three fields.
- Merged documents force a bad choice. Readable by anyone in the unit leaks on 62–75% of questions. Readable only by people on every item is safe but useless, finding the topic for just 20–36% of questions.
- Caches keyed on the question alone leaked on 3–9% of questions in every field.
- **Security, real data:** everyone removed from a bug's CC list in July 2024 could still retrieve it from an index built on July 1. A query-time permission check closed that gap completely.

**Field-specific:**
- **Legal:** a shared precedent folder per court with matter-level access mixes every matter. Ethical walls have to be enforced per document, not per folder.
- **Security:** the control leaked on "only" 49% of questions because security bugs are widely shared (median 15 people with access). Even so, a component-level digest leaked on 62%.
- **Consumer:** a brand-level knowledge base built from tickets leaked other customers' conversations on 65% of questions.

## 3. Opportunities to do better, measured

| Change | Where | Effect |
|---|---|---|
| **Put the document title in the indexed text** ("Case: Smith v. Jones") | Legal | Found the right case for **92%** of questions instead of 57%, with still 0% leaks. Search quality, not access control, was the main weakness of the legal pipeline. |
| **Over-fetch 5× before an after-search filter** | All | Recovers most usefulness when a vector store can't filter inside the search. Legal 40% → 52% (92% with titles); consumer 97% → 100%. It still returns fewer items than filtering inside the search (1.3–2.6 vs 4). |
| **Check permissions at query time**, in addition to the index | All | Turned every stale-permission leak to 0% for about 3% fewer items returned. |
| **Key caches per person**, or don't cache across users | All | 0% leaks, with the same usefulness as the shared cache or better. |
| **Ask from the people whose access changed** (new test feature) | Security | Turns real permission history into targeted tests. Generic questions from random users missed the 5 real revocations entirely in the first run (0%); targeted questions caught all 5. |

## Limits

- **Legal permissions are modeled, not observed.** The text is real public opinions, and matter teams come from the attorneys of record. There is no real firm data and there are no real walls.
- **Security assumes the bugs stayed restricted** through August 2024, because the anonymous API hides when each bug went public. It is one snapshot.
- **Consumer readers are an assumption:** the customer plus the brand's agents.
- **Questions are generated or reused from real text,** not written by real users.
- **Scope:** one seed per field, a single search model, a mock language model, and one framework (LlamaIndex).
