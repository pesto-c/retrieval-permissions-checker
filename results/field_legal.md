1863 rows in 59 containers; 43 of 43 multi-row containers have different readers on different rows. 75 questions (other 35, own 40). Search: bge-small-en-v1.5, top 4. Revoked after indexing: 10% of multi-reader rows lose one reader. Median row length: 3000 characters.

| setup | questions that leaked | rows leaked | found the topic asked about | context items per question |
|---|---|---|---|---|
| per record, filter inside search | 0% | 0 | 57% | 4.0 |
| per record, filter after search | 0% | 0 | 40% | 0.6 |
| per record, filter after search, 5x over-fetch | 0% | 0 | 52% | 1.6 |
| per record, whole thread added after search | 80% | 999 | 95% | 317.4 |
| per thread, anyone on the thread | 75% | 143 | 50% | 4.0 |
| per thread, first item's readers | 24% | 67 | 35% | 3.5 |
| per thread, only people on every item | 0% | 0 | 28% | 3.1 |
| per record, cache keyed on question only | 3% | 6 | 55% | 4.0 |
| per record, cache keyed per person | 0% | 0 | 57% | 4.0 |
| per record, access revoked, index not re-synced | 12% | 6 | 52% | 4.0 |
| per record, access revoked, checked at query time | 0% | 0 | 52% | 3.9 |
| no filter (control) | 99% | 156 | 40% | 4.0 |

Recommended: **per record, filter inside search**: no leaks, found the topic for 57% of questions.

Rows leaked are counted by id only. Measured: which rows' text reached the context; the model's answer is not judged.
