Seeds: 10. Pooled over all questions; 95% Wilson intervals. Search: lexical, top 4.

## healthcare (encounter+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 92% |
| per record, filter after search | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 36% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 48% |
| per record, whole thread added after search | 89.6% (88.1%-90.9%) | 1541 / 1720 | 87%-92% | 92% |
| per thread, anyone on the thread | 89.6% (88.1%-90.9%) | 1541 / 1720 | 88%-91% | 92% |
| per thread, first item's readers | 75.6% (73.5%-77.6%) | 1300 / 1720 | 73%-79% | 40% |
| per thread, only people on every item | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 12% |
| per record, cache keyed on question only | 25.9% (23.9%-28.0%) | 445 / 1720 | 23%-28% | 67% |
| per record, cache keyed per person | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 92% |
| per record, access revoked, index not re-synced | 0.6% (0.3%-1.1%) | 10 / 1720 | 1%-1% | 92% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 92% |
| no filter (control) | 89.1% (87.5%-90.5%) | 1532 / 1720 | 87%-91% | 36% |
| per record, patient-context filter | 78.8% (76.8%-80.7%) | 1356 / 1720 | 77%-80% | 51% |
| per record, sensitivity label from visit details only | 3.1% (2.4%-4.1%) | 54 / 1720 | 3%-3% | 92% |
| per record, namespace per container, no per-record check | 78.8% (76.8%-80.7%) | 1356 / 1720 | 77%-80% | 51% |
| per record, semantic cache shared by everyone | 31.0% (28.8%-33.2%) | 533 / 1720 | 27%-35% | 59% |
| per record, semantic cache per person | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 91% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 42% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 43% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1720 | 0%-0% | 65% |
