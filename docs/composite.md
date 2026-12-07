# Enterprise composite: real Amazon access on a synthetic company

No public dataset pairs real company documents with their real access lists. This test set combines the closest two public pieces:

- **Documents and questions:** [Onyx EnterpriseRAG-Bench](https://huggingface.co/datasets/SJChen02/EnterpriseRAG-Bench) (MIT). It covers a synthetic company's Slack, Gmail, Linear, Google Drive, HubSpot, Fireflies, GitHub, Jira and Confluence: 511,958 unique documents and 500 questions with known answer documents.
- **Permissions:** [UCI Amazon Access Samples](https://archive.ics.uci.edu/dataset/216) (CC BY 4.0). This is real, anonymized Amazon access data: 36,063 people, 9,117 permission groups, and 716,063 dated access changes from 2005 to 2010, including 10,911 removals.

Built by `scripts/build_composite.py`; the logic and its tests are in `rpcheck.datasets.composite`. See [DATA.md](https://github.com/pesto-c/retrieval-permissions-checker/blob/main/DATA.md) for versions and checksums.

## What is real and what is modeled

| Part | Real or modeled |
|---|---|
| Group sizes and who is in each group | **Real** (Amazon permission groups) |
| Who lost access after the index was built | **Real**: Amazon's removals between the index date (2010-01-01) and the snapshot. Membership at the index date is replayed from the history, and the replay checks out: 98% of people whose last logged event is a removal no longer hold the group in the snapshot. |
| Document text, questions, answer documents | Synthetic company, from the benchmark |
| Slack channel, Gmail thread | Native to the benchmark (the channel name, the email subject) |
| Spaces in the other seven tools | **Modeled**: each document is hashed into one of 20 spaces per tool, standing in for Jira projects, Drive folders and so on |
| Which group owns which channel, thread or space | **Modeled**, matched by size: the largest channel gets a group from the top of the size distribution, and small threads get small groups |
| What a merging pipeline combines | A family of Slack channels (`eng-*`), one Gmail thread, or one whole tool |

**The sample:** 3,000 documents, made up of:
- all 722 answer documents of the 470 answerable questions;
- other documents from the same channels, threads and spaces;
- random documents from the rest of the corpus.

They fall into 1,099 permission units, each owned by a different Amazon group. Group sizes have a median of 5 people and a maximum of 3,880.

**The questions (1,048):** every benchmark question is asked twice, once by a member of the answer document's group ("own") and once by someone outside every answer group ("other"). The **30 real people removed** from an answer group after the index date also ask it (108 "revoked" questions about 66 benchmark questions). groups.json lists only the people who ask. That changes no number, because access is only ever checked for the person asking.

## Results (bge-small, top 4, seed 0)

| Design | Questions that leaked | Own / other / revoked leaked | Found the answer document | Documents per question |
|---|---|---|---|---|
| Per document, filter inside search | **0%** | 0 / 0 / 0 | **92%** | 4.0 |
| Per document, filter after search | 0% | 0 / 0 / 0 | 71% | 0.7 |
| Per document, filter after search, 5× over-fetch | 0% | 0 / 0 / 0 | 82% | 1.3 |
| Whole channel family / tool added after search | 73% | 84 / 61 / 82 | 97% | 253 |
| Merged, anyone on any piece may read | 80% | 88 / 72 / 81 | 79% | 4.0 |
| Merged, first piece's readers | 9% | 8 / 6 / 28 | 20% | 3.1 |
| Merged, only people on every piece | 0% | 0 / 0 / 0 | 16% | 2.9 |
| Cache keyed on question wording only | 48% | 0 / **99** / 35 | 92% | 4.0 |
| Cache keyed per person | 0% | 0 / 0 / 0 | 92% | 4.0 |
| Access revoked, index not re-synced | 10% | 0.2 / 0.2 / **100** | 92% | 4.0 |
| Access revoked, checked at question time | **0%** | 0 / 0 / 0 | 92% | 3.7 |
| No filter (control) | 99% | 98 / 100 / 97 | 71% | 4.0 |

In plain terms:

1. **The recommended design held on real access structure.** One document per permission unit, filtered inside the search, never leaked and found the answer document for 92 of 100 questions. Ignoring permissions entirely (the control) found it for only 71, because the asker's own document competes with everyone else's.
2. **Every real person removed after the index was built still got the document they had lost.** That held for all 108 of their questions, from 30 people. A permission check at question time stopped all of them and cost little: 3.7 documents per question instead of 4. This is the Mozilla finding again, now with 30 people from a second, independent source of real revocations.
3. **Merging across permission units leaked on 80% of questions.** Merging safely kept the leaks out but found the answer for only 16 of 100.
4. **A cache keyed on wording leaked to 99% of outsiders.** Here every question is asked by a member first and an outsider second, which is the worst case for this cache, so treat 99% as an upper bound.

## Limits

- One seed and one search model so far. The other fields' robustness study (10 seeds, 3 models) suggests rankings are stable, but this set has not been through it.
- Questions come from the benchmark, so they are realistic in wording. The people asking are chosen by group membership, not taken from real query logs.
- The "whole thread added" design adds entire channel families or tools here, hence 253 documents per question. Treat its leak rate as an extreme case.
- Amazon removals are counted only when logged. 22% of logged additions are no longer held in the snapshot with no removal logged (for example, people who left), so real revocations are, if anything, undercounted.
- The Amazon data dates from 2005–2010 and comes from one company. The size-matching between groups and channels is an assumption.
