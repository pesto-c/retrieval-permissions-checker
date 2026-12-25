Seeds: 20. Pooled over all questions; 95% Wilson intervals. Search: bge-small-en-v1.5, top 4.

## healthcare (fhir+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| per record, filter after search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 45% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 82% |
| per record, whole thread added after search | 82.6% (81.3%-83.8%) | 2923 / 3540 | 79%-89% | 97% |
| per thread, anyone on the thread | 85.8% (84.7%-87.0%) | 3039 / 3540 | 84%-90% | 85% |
| per thread, first item's readers | 63.8% (62.2%-65.4%) | 2258 / 3540 | 59%-68% | 39% |
| per thread, only people on every item | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 12% |
| per record, cache keyed on question only | 24.9% (23.5%-26.4%) | 882 / 3540 | 21%-27% | 72% |
| per record, cache keyed per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| per record, access revoked, index not re-synced | 4.5% (3.9%-5.3%) | 160 / 3540 | 4%-6% | 97% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| no filter (control) | 83.8% (82.5%-85.0%) | 2966 / 3540 | 81%-86% | 45% |
| per record, patient-context filter | 69.0% (67.4%-70.5%) | 2442 / 3540 | 65%-72% | 45% |
| per record, sensitivity label from visit details only | 8.0% (7.2%-9.0%) | 284 / 3540 | 6%-10% | 97% |
| per record, namespace per container, no per-record check | 69.0% (67.4%-70.5%) | 2442 / 3540 | 65%-72% | 45% |
| per record, semantic cache shared by everyone | 24.9% (23.5%-26.4%) | 882 / 3540 | 21%-27% | 72% |
| per record, semantic cache per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 58% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 76% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 89% |
