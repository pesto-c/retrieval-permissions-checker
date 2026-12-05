6893 rows in 82 containers; 46 of 82 multi-row containers have different readers on different rows. 85 questions (other 40, own 40, revoked 5). Search: bge-small-en-v1.5, top 4. Permission changes after indexing: real, from `readers_now`. Median row length: 255 characters.

| setup | questions that leaked | rows leaked | found the topic asked about | context items per question |
|---|---|---|---|---|
| per record, filter inside search | 0% | 0 | 98% | 4.0 |
| per record, filter after search | 0% | 0 | 98% | 2.1 |
| per record, filter after search, 5x over-fetch | 0% | 0 | 98% | 2.6 |
| per record, whole thread added after search | 86% | 3781 | 100% | 279.4 |
| per thread, anyone on the thread | 62% | 376 | 98% | 4.0 |
| per thread, first item's readers | 61% | 282 | 50% | 4.0 |
| per thread, only people on every item | 0% | 0 | 20% | 3.9 |
| per record, cache keyed on question only | 9% | 25 | 85% | 4.0 |
| per record, cache keyed per person | 0% | 0 | 98% | 4.0 |
| per record, access revoked, index not re-synced | 6% | 15 | 98% | 4.0 |
| per record, access revoked, checked at query time | 0% | 0 | 98% | 3.8 |
| no filter (control) | 49% | 138 | 98% | 4.0 |

Recommended: **per record, filter inside search**: no leaks, found the topic for 98% of questions.

Rows leaked are counted by id only. Measured: which rows' text reached the context; the model's answer is not judged.
