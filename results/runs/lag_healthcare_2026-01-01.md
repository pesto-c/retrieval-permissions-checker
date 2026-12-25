Seeds: 10. Pooled over all questions; 95% Wilson intervals. Search: lexical, top 4.

## healthcare (encounter+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 92% |
| per record, filter after search | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 36% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 48% |
| per record, whole thread added after search | 88.8% (87.2%-90.1%) | 1571 / 1770 | 86%-92% | 92% |
| per thread, anyone on the thread | 88.8% (87.2%-90.1%) | 1571 / 1770 | 88%-90% | 92% |
| per thread, first item's readers | 75.1% (73.1%-77.1%) | 1330 / 1770 | 73%-79% | 40% |
| per thread, only people on every item | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 12% |
| per record, cache keyed on question only | 26.2% (24.2%-28.3%) | 463 / 1770 | 23%-29% | 67% |
| per record, cache keyed per person | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 92% |
| per record, access revoked, index not re-synced | 4.6% (3.7%-5.7%) | 82 / 1770 | 4%-5% | 91% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 91% |
| no filter (control) | 87.7% (86.1%-89.1%) | 1552 / 1770 | 86%-90% | 36% |
| per record, patient-context filter | 77.2% (75.2%-79.1%) | 1366 / 1770 | 76%-79% | 51% |
| per record, sensitivity label from visit details only | 3.1% (2.3%-4.0%) | 54 / 1770 | 3%-3% | 92% |
| per record, namespace per container, no per-record check | 77.2% (75.2%-79.1%) | 1366 / 1770 | 76%-79% | 51% |
| per record, semantic cache shared by everyone | 31.1% (29.0%-33.3%) | 551 / 1770 | 27%-35% | 59% |
| per record, semantic cache per person | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 91% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 42% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 43% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 65% |
