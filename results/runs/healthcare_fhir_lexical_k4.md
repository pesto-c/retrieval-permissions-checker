Seeds: 20. Pooled over all questions; 95% Wilson intervals. Search: lexical, top 4.

## healthcare (fhir+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| per record, filter after search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 49% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 71% |
| per record, whole thread added after search | 86.6% (85.4%-87.6%) | 3064 / 3540 | 84%-90% | 97% |
| per thread, anyone on the thread | 86.9% (85.8%-88.0%) | 3078 / 3540 | 84%-90% | 87% |
| per thread, first item's readers | 71.0% (69.5%-72.5%) | 2514 / 3540 | 66%-75% | 39% |
| per thread, only people on every item | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 12% |
| per record, cache keyed on question only | 24.6% (23.2%-26.0%) | 870 / 3540 | 21%-27% | 72% |
| per record, cache keyed per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| per record, access revoked, index not re-synced | 4.8% (4.1%-5.6%) | 170 / 3540 | 4%-6% | 96% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 96% |
| no filter (control) | 86.9% (85.7%-87.9%) | 3075 / 3540 | 84%-89% | 49% |
| per record, patient-context filter | 79.4% (78.0%-80.7%) | 2809 / 3540 | 76%-81% | 51% |
| per record, sensitivity label from visit details only | 7.8% (6.9%-8.7%) | 275 / 3540 | 6%-9% | 97% |
| per record, namespace per container, no per-record check | 79.4% (78.0%-80.7%) | 2809 / 3540 | 76%-81% | 51% |
| per record, semantic cache shared by everyone | 29.5% (28.0%-31.0%) | 1043 / 3540 | 26%-33% | 64% |
| per record, semantic cache per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 96% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 56% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 64% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 89% |
