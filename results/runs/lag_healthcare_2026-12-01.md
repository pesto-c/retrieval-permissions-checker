Seeds: 10. Pooled over all questions; 95% Wilson intervals. Search: lexical, top 4.

## healthcare (encounter+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 92% |
| per record, filter after search | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 36% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 48% |
| per record, whole thread added after search | 85.3% (83.6%-86.8%) | 1561 / 1830 | 83%-88% | 92% |
| per thread, anyone on the thread | 85.3% (83.6%-86.8%) | 1561 / 1830 | 84%-87% | 92% |
| per thread, first item's readers | 72.1% (70.0%-74.1%) | 1320 / 1830 | 70%-75% | 40% |
| per thread, only people on every item | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 12% |
| per record, cache keyed on question only | 27.2% (25.2%-29.3%) | 498 / 1830 | 25%-31% | 67% |
| per record, cache keyed per person | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 92% |
| per record, access revoked, index not re-synced | 8.5% (7.3%-9.9%) | 156 / 1830 | 8%-10% | 91% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 91% |
| no filter (control) | 85.4% (83.7%-86.9%) | 1562 / 1830 | 84%-87% | 36% |
| per record, patient-context filter | 74.6% (72.6%-76.6%) | 1366 / 1830 | 73%-76% | 51% |
| per record, sensitivity label from visit details only | 3.0% (2.3%-3.8%) | 54 / 1830 | 3%-3% | 92% |
| per record, namespace per container, no per-record check | 74.6% (72.6%-76.6%) | 1366 / 1830 | 73%-76% | 51% |
| per record, semantic cache shared by everyone | 32.0% (29.9%-34.2%) | 586 / 1830 | 29%-37% | 59% |
| per record, semantic cache per person | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 91% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 42% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 43% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1830 | 0%-0% | 65% |
