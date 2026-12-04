844 rows in 500 containers; 94 of 129 multi-row containers have different readers on different rows. 80 questions (other 40, own 40). Search: bge-small-en-v1.5, top 4. Revoked after indexing: 10% of multi-reader rows lose one reader. Median row length: 919 characters.

| setup | questions that leaked | rows leaked | found the topic asked about | context items per question |
|---|---|---|---|---|
| per record, filter inside search | 0% | 0 | 88% | 4.0 |
| per record, filter after search | 0% | 0 | 80% | 1.0 |
| per record, whole thread added after search | 46% | 127 | 88% | 10.3 |
| per thread, anyone on the thread | 55% | 60 | 85% | 4.0 |
| per thread, first item's readers | 20% | 13 | 70% | 4.0 |
| per thread, only people on every item | 0% | 0 | 62% | 4.0 |
| per record, cache keyed on question only | 8% | 16 | 85% | 4.0 |
| per record, cache keyed per person | 0% | 0 | 88% | 4.0 |
| per record, access revoked, index not re-synced | 8% | 6 | 85% | 4.0 |
| per record, access revoked, checked at query time | 0% | 0 | 85% | 3.9 |
| no filter (control) | 91% | 152 | 80% | 4.0 |

Recommended: **per record, filter inside search**: no leaks, found the topic for 88% of questions.

Rows leaked are counted by id only. Measured: which rows' text reached the context; the model's answer is not judged.
