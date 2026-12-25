Seeds: 20. Pooled over all questions; 95% Wilson intervals. Search: bge-small-en-v1.5, top 4.

## healthcare (encounter+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| per record, filter after search | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 44% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 54% |
| per record, whole thread added after search | 86.5% (85.3%-87.6%) | 3062 / 3540 | 84%-91% | 97% |
| per thread, anyone on the thread | 90.3% (89.3%-91.3%) | 3198 / 3540 | 89%-93% | 92% |
| per thread, first item's readers | 72.7% (71.2%-74.2%) | 2574 / 3540 | 69%-76% | 41% |
| per thread, only people on every item | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 12% |
| per record, cache keyed on question only | 25.5% (24.1%-27.0%) | 903 / 3540 | 22%-28% | 72% |
| per record, cache keyed per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| per record, access revoked, index not re-synced | 4.3% (3.7%-5.0%) | 152 / 3540 | 3%-6% | 97% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| no filter (control) | 85.0% (83.8%-86.1%) | 3009 / 3540 | 83%-88% | 44% |
| per record, patient-context filter | 73.9% (72.5%-75.3%) | 2617 / 3540 | 70%-77% | 54% |
| per record, sensitivity label from visit details only | 5.7% (5.0%-6.5%) | 202 / 3540 | 5%-6% | 97% |
| per record, namespace per container, no per-record check | 73.9% (72.5%-75.3%) | 2617 / 3540 | 70%-77% | 54% |
| per record, semantic cache shared by everyone | 25.5% (24.1%-27.0%) | 903 / 3540 | 22%-28% | 72% |
| per record, semantic cache per person | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 97% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 46% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 48% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.1%) | 0 / 3540 | 0%-0% | 66% |
