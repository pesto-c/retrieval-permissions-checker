Seeds: 20. Pooled over all questions; 95% Wilson intervals. Search: bge-small-en-v1.5, top 4.

## security

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
| per record, filter after search | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
| per record, whole thread added after search | 87.5% (85.9%-89.0%) | 1488 / 1700 | 78%-93% | 100% |
| per thread, anyone on the thread | 61.4% (59.0%-63.6%) | 1043 / 1700 | 56%-67% | 99% |
| per thread, first item's readers | 61.1% (58.8%-63.4%) | 1039 / 1700 | 54%-71% | 56% |
| per thread, only people on every item | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 20% |
| per record, cache keyed on question only | 7.7% (6.5%-9.1%) | 131 / 1700 | 2%-11% | 93% |
| per record, cache keyed per person | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
| per record, access revoked, index not re-synced | 6.1% (5.0%-7.3%) | 103 / 1700 | 6%-7% | 99% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
| no filter (control) | 49.7% (47.3%-52.1%) | 845 / 1700 | 48%-53% | 99% |
| per record, namespace per container, no per-record check | 45.6% (43.3%-48.0%) | 776 / 1700 | 41%-49% | 99% |
| per record, semantic cache shared by everyone | 9.4% (8.1%-10.9%) | 160 / 1700 | 2%-12% | 91% |
| per record, semantic cache per person | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 99% |
