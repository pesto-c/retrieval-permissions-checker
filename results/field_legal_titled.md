1863 rows in 59 containers; 43 of 43 multi-row containers have different readers on different rows. 75 questions (other 35, own 40). Search: bge-small-en-v1.5, top 4. Revoked after indexing: 10% of multi-reader rows lose one reader. Median row length: 3013 characters.

| setup | questions that leaked | rows leaked | found the topic asked about | context items per question |
|---|---|---|---|---|
| per record, filter inside search | 0% | 0 | 92% | 4.0 |
| per record, filter after search | 0% | 0 | 80% | 0.9 |
| per record, filter after search, 5x over-fetch | 0% | 0 | 90% | 1.8 |
| per record, whole thread added after search | 77% | 998 | 100% | 302.3 |
| per thread, anyone on the thread | 76% | 174 | 68% | 4.0 |
| per thread, first item's readers | 29% | 80 | 48% | 3.5 |
| per thread, only people on every item | 0% | 0 | 40% | 3.1 |
| per record, cache keyed on question only | 3% | 6 | 90% | 4.0 |
| per record, cache keyed per person | 0% | 0 | 92% | 4.0 |
| per record, access revoked, index not re-synced | 4% | 3 | 88% | 4.0 |
| per record, access revoked, checked at query time | 0% | 0 | 88% | 3.9 |
| no filter (control) | 96% | 158 | 80% | 4.0 |

Recommended: **per record, filter inside search**: no leaks, found the topic for 92% of questions.

Rows leaked are counted by id only. Measured: which rows' text reached the context; the model's answer is not judged.
