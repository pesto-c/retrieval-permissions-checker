Seeds: 10. Pooled over all questions; 95% Wilson intervals. Search: lexical, top 4.

## healthcare (encounter+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 92% |
| per record, filter after search | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 36% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 48% |
| per record, whole thread added after search | 89.5% (88.0%-90.9%) | 1531 / 1710 | 87%-92% | 92% |
| per thread, anyone on the thread | 89.5% (88.0%-90.9%) | 1531 / 1710 | 88%-91% | 92% |
| per thread, first item's readers | 75.4% (73.3%-77.4%) | 1290 / 1710 | 73%-79% | 40% |
| per thread, only people on every item | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 12% |
| per record, cache keyed on question only | 26.0% (23.9%-28.1%) | 444 / 1710 | 23%-29% | 67% |
| per record, cache keyed per person | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 92% |
| per record, access revoked, index not re-synced | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 92% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 92% |
| no filter (control) | 89.6% (88.1%-91.0%) | 1532 / 1710 | 88%-92% | 36% |
| per record, patient-context filter | 79.3% (77.3%-81.2%) | 1356 / 1710 | 78%-81% | 51% |
| per record, sensitivity label from visit details only | 3.2% (2.4%-4.1%) | 54 / 1710 | 3%-4% | 92% |
| per record, namespace per container, no per-record check | 79.3% (77.3%-81.2%) | 1356 / 1710 | 78%-81% | 51% |
| per record, semantic cache shared by everyone | 31.1% (29.0%-33.3%) | 532 / 1710 | 27%-35% | 59% |
| per record, semantic cache per person | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 91% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 42% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 43% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1710 | 0%-0% | 65% |
