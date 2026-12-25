Seeds: 20. Pooled over all questions; 95% Wilson intervals. Search: lexical, top 4.

## healthcare (encounter+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 92% |
| per record, filter after search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 35% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 47% |
| per record, whole thread added after search | 88.9% (87.8%-89.9%) | 3146 / 3540 | 86%-92% | 92% |
| per thread, anyone on the thread | 88.5% (87.4%-89.5%) | 3132 / 3540 | 88%-90% | 92% |
| per thread, first item's readers | 74.7% (73.2%-76.1%) | 2644 / 3540 | 72%-79% | 40% |
| per thread, only people on every item | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 12% |
| per record, cache keyed on question only | 26.0% (24.6%-27.5%) | 922 / 3540 | 23%-29% | 67% |
| per record, cache keyed per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 92% |
| per record, access revoked, index not re-synced | 4.7% (4.1%-5.5%) | 168 / 3540 | 4%-6% | 91% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 91% |
| no filter (control) | 87.8% (86.7%-88.9%) | 3109 / 3540 | 85%-90% | 35% |
| per record, patient-context filter | 77.2% (75.8%-78.6%) | 2734 / 3540 | 75%-80% | 50% |
| per record, sensitivity label from visit details only | 3.0% (2.5%-3.6%) | 107 / 3540 | 3%-3% | 92% |
| per record, namespace per container, no per-record check | 77.2% (75.8%-78.6%) | 2734 / 3540 | 75%-80% | 50% |
| per record, semantic cache shared by everyone | 31.0% (29.5%-32.5%) | 1096 / 3540 | 27%-35% | 59% |
| per record, semantic cache per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 91% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 41% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 42% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 65% |
