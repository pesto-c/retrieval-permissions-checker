# Robustness: seeds, search models, fields, and clean vs messy permissions

The method and predictions below were written before the runs. Results follow in the second half. Data and downloads: [DATA.md](../DATA.md). Code: `scripts/robustness.py`.

## Question

Do the findings hold across random seeds, search models and fields, before and after realistic permission mess is added? The findings are which common RAG designs leak, and what the safe design costs.

## Designs (normal RAG practice)

| # | Design | Practice it stands for |
|---|---|---|
| P1 | Filter inside the search on resolved readers | Vector database metadata filter, or allowed IDs from an authorization service before the search |
| P2 | Filter after the search | An authorization check on results after retrieval |
| P3 | Filter after the search, 5× over-fetch | The same, fetching extra results to make up for filtering |
| P4 | Merged unit, anyone in the unit | Parent-document or hierarchical retrievers, digests, folder summaries |
| P5 | Merged unit, first item's readers | Permissions copied from the first document when merging |
| P6 | Merged unit, people on every item | The safe way to merge |
| P7 | Whole unit added after the search | Context expansion |
| P8 | Cache keyed on the question only (P8b: per person) | Semantic caching |
| P9 | Index not re-synced after access changes | Scheduled connector syncs |
| P10 | Checked again at query time | Index filter plus a live check |
| P11 | Deny entries ignored | Allow-list-only metadata filters |
| P12 | Nested groups not expanded | Group IDs stored without resolving nesting |
| P0 | No filter (control) | Shows that the questions reach restricted content |

## Conditions

- **C0, clean:** the real readers from each field (DATA.md).
- **C1, messy:** C0 plus the modeled overlay in [permissions.md](permissions.md). It runs on **legal and security only**. In consumer support, team groups and firm-wide shares would show one customer's conversation to other customers, which support systems don't do.
- **Legal, one pattern at a time:** nested groups only; deny only (flat team groups, so nesting is absent); everyone and guests only; deleted group only; group-only access only.
- **Legal, wall rate:** 0%, 25%, 50% (the C1 default) and 75% of shared topics walled.
- **Legal, top 8** instead of top 4, for C0 and C1.

**Fair comparison:** C1 reuses C0's questions unchanged and only adds "denied" questions from walled-off people. The before/after change is measured on the shared questions (own, other, revoked), so only the permissions differ. Questions, overlay and simulated removals use separate random streams.

## Factors

| Factor | Levels |
|---|---|
| Field | legal (case titles in the indexed text), security, consumer |
| Seed | 0–9 for clean/messy; 0–4 for the legal-only conditions |
| Search model | bge-small-en-v1.5, bge-base-en-v1.5, keyword (hashed bag of words, not BM25) |
| top_k | 4; 8 for the legal sensitivity check |

The keyword model is hashed bag-of-words vectors with cosine similarity, not BM25. It stands in for lexical search without adding a dependency.

**What a seed varies:** the converters pick the same legal cases and the same security bugs every time, so for those fields a seed changes the questions, the overlay and the simulated removals. For consumer, a seed also changes which conversations are sampled.

## Metrics

- **Leak rate:** questions whose context held any row the asker may not read, overall and by question type.
- **Walled-off leak rate:** leaks among "denied" questions.
- **Found the topic:** "own" questions whose context held a readable row from the topic asked about. Comparing P12 with P1 on this measures wrongful blocking.
- **Items per question** and **rows leaked**.

## Statistics

- The median and range across seeds.
- A 95% bootstrap interval for the paired clean-to-messy change, resampling seeds. It is an interval over seeds, not over questions.
- Rank stability: Kendall's tau-b between each run's leak ranking of the designs and the bge-small seed-0 ranking for the same field and condition.

## Predictions

| # | Prediction |
|---|---|
| H1 | P1 and P10 leak 0% in every run. This is a correctness check: true by construction once permissions resolve correctly. |
| H2 | P11 leaks in every messy run. The old tool's view, which flattens grants without deny, reports 0% by construction. |
| H3 | Merged designs (P4, P5) leak more with messy permissions, measured as the paired change on shared questions. |
| H4 | With group-only access, P12 finds the topic less often than P1, without leaking. |
| H5 | The design ranking is stable: median Kendall's tau-b of at least 0.8. |
| H6 | P1 finds the topic at least as often as P3 in every run. |

## Results

There were 200 sweeps and 2,570 result rows. Full tables are in [results/robustness.md](../results/robustness.md). Unless noted, figures are bge-small, top 4, as the median across 10 seeds, with the range in brackets.

### Predictions

| # | Result |
|---|---|
| H1 | **Holds.** P1 and P10 leaked 0% in all 400 runs. This is a correctness check, not a discovery. |
| H2 | **Holds.** P11 leaked in all 65 messy runs. The old tool's view would have reported 0%. |
| H3 | **Fails in security.** On shared questions, legal merged designs leaked more with messy permissions (P4 +20%, P5 +60%), but security leaked less (P4 −12%, P5 −9%). Messy permissions also widen legitimate access: 12–29% of "other" questions became questions about readable content. In security that outweighed the extra mixing. |
| H4 | **Holds.** With group-only access, P12 found the topic for 75% of questions, against 88% with full expansion, and leaked 0%. |
| H5 | **Holds.** Kendall's tau-b had a median of 0.97, lowest 0.88, over 145 comparisons. |
| H6 | **Holds after a fix:** 200 of 200 runs. The first pass failed in 8 runs, all with keyword search. Texts with no words gave zero vectors and undefined (NaN) scores, which broke the ranking. With a fallback vector, a rerun of all 60 keyword sweeps removed every exception. The pre-fix keyword results are kept for comparison. |

### Before and after messy permissions

| Design | Legal, clean → messy | Security, clean → messy |
|---|---|---|
| P1 filter inside search (leaked / found topic) | 0% / 92% → 0% / 89% | 0% / 100% → 0% / 100% |
| P3 filter after, 5× over-fetch | 0% / 89% → 0% / 89% | 0% / 100% → 0% / 100% |
| P4 merged, anyone in unit (leaked) | 76% → 97% | 61% → 70% |
| P8 cache keyed on question (leaked) | 4% → 6% | 9% → 18% |
| P9 index not re-synced (leaked) | 12% → 1% | 6% → 3% |
| **P11 deny ignored: walled-off people who got the walled matter** | → **92%** (85–96%) | → **100%** (97–100%) |
| P11 deny ignored: all questions that leaked | → 48% (45–50%) | → 42% (37–45%) |
| P12 nested groups not expanded (found topic) | → 82% | → 91% |

### What this shows

- **Dropping deny rules is the largest new risk, and it's invisible without deny support.** When a pipeline filters on grants alone, the walled-off person gets the walled matter on 92–100% of their questions. A tester that flattens permissions without deny reports the same pipeline as 0%.
- **Broad grants hide revocations.** The stale-index leak fell from 12% to 1% in legal. That isn't safety: most people removed from a matter still had access through a team group or a firm-wide share. In messy tenants, "we removed their access" often isn't true.
- **Merging is unsafe in every condition.** Merged units readable by anyone in the unit leaked on 61–97% of questions. The safe merge (P6) found the topic only 21–35% of the time.
- **Skipping nested groups costs usefulness, not safety.** With group-only access, found-the-topic dropped from 88% to 75%.
- **The findings don't depend on the search model.** bge-small and bge-base agree within a few points everywhere. Keyword search finds legal cases poorly (20% found the topic), so it also retrieves walled documents less: P11 leaked 13% with keyword search against 48% with bge. The design ranking stays the same.
- **More results per search help both sides.** In legal at top 8, P1 found the topic 95% of the time instead of 92%, and P4 leaked 83% instead of 76%.

### Limits

- The messy permissions are modeled on documented patterns, not taken from a real tenant.
- Questions are generated. A seed varies questions and overlays, but the legal cases and security bugs stay the same across seeds.
- The intervals resample seeds, not questions.
- The language model is a stand-in: this measures what reaches the model, not what it says.
