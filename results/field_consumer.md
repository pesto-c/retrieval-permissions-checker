2810 rows in 8 containers; 8 of 8 multi-row containers have different readers on different rows. 92 questions (other 56, own 36). Search: bge-small-en-v1.5, top 4. Revoked after indexing: 10% of multi-reader rows lose one reader. Median row length: 119 characters.

| setup | questions that leaked | rows leaked | found the topic asked about | context items per question |
|---|---|---|---|---|
| per record, filter inside search | 0% | 0 | 100% | 4.0 |
| per record, filter after search | 0% | 0 | 97% | 0.7 |
| per record, filter after search, 5x over-fetch | 0% | 0 | 100% | 1.3 |
| per record, whole thread added after search | 65% | 2784 | 100% | 340.4 |
| per thread, anyone on the thread | 65% | 1108 | 75% | 4.0 |
| per thread, first item's readers | 0% | 0 | 36% | 1.4 |
| per thread, only people on every item | 0% | 0 | 36% | 1.4 |
| per record, cache keyed on question only | 5% | 20 | 92% | 4.0 |
| per record, cache keyed per person | 0% | 0 | 100% | 4.0 |
| per record, access revoked, index not re-synced | 17% | 8 | 100% | 4.0 |
| per record, access revoked, checked at query time | 0% | 0 | 100% | 3.8 |
| no filter (control) | 95% | 261 | 97% | 4.0 |

Recommended: **per record, filter inside search**: no leaks, found the topic for 100% of questions.

Rows leaked are counted by id only. Measured: which rows' text reached the context; the model's answer is not judged.
