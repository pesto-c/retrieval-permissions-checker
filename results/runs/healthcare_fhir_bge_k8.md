Seeds: 20. Pooled over all questions; 95% Wilson intervals. Search: bge-small-en-v1.5, top 8.

## healthcare (fhir+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 98% |
| per record, filter after search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 58% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 89% |
| per record, whole thread added after search | 84.7% (83.5%-85.9%) | 2999 / 3540 | 81%-91% | 98% |
| per thread, anyone on the thread | 92.1% (91.1%-92.9%) | 3259 / 3540 | 90%-94% | 96% |
| per thread, first item's readers | 77.7% (76.3%-79.0%) | 2749 / 3540 | 75%-81% | 41% |
| per thread, only people on every item | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 12% |
| per record, cache keyed on question only | 25.5% (24.0%-26.9%) | 901 / 3540 | 23%-28% | 72% |
| per record, cache keyed per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 98% |
| per record, access revoked, index not re-synced | 4.7% (4.0%-5.4%) | 166 / 3540 | 4%-6% | 98% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 98% |
| no filter (control) | 84.7% (83.4%-85.8%) | 2997 / 3540 | 82%-87% | 58% |
| per record, patient-context filter | 74.7% (73.3%-76.1%) | 2646 / 3540 | 72%-77% | 58% |
| per record, sensitivity label from visit details only | 8.4% (7.5%-9.3%) | 296 / 3540 | 6%-10% | 98% |
| per record, namespace per container, no per-record check | 74.7% (73.3%-76.1%) | 2646 / 3540 | 72%-77% | 58% |
| per record, semantic cache shared by everyone | 25.5% (24.0%-26.9%) | 901 / 3540 | 23%-28% | 72% |
| per record, semantic cache per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 98% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 82% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 85% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 93% |
