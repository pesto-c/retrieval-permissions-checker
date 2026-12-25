Seeds: 20. Pooled over all questions; 95% Wilson intervals. Search: bge-small-en-v1.5, top 4.

## consumer

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 100% |
| per record, filter after search | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 96% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 99% |
| per record, whole thread added after search | 65.2% (63.0%-67.4%) | 1200 / 1840 | 65%-65% | 100% |
| per thread, anyone on the thread | 65.2% (63.0%-67.4%) | 1200 / 1840 | 65%-65% | 77% |
| per thread, first item's readers | 1.1% (0.7%-1.7%) | 21 / 1840 | 0%-7% | 36% |
| per thread, only people on every item | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 35% |
| per record, cache keyed on question only | 7.0% (5.9%-8.3%) | 129 / 1840 | 3%-14% | 94% |
| per record, cache keyed per person | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 100% |
| per record, access revoked, index not re-synced | 17.2% (15.5%-19.0%) | 316 / 1840 | 10%-32% | 99% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 99% |
| no filter (control) | 93.6% (92.4%-94.6%) | 1722 / 1840 | 89%-97% | 96% |
| per record, namespace per container, no per-record check | 64.3% (62.1%-66.5%) | 1184 / 1840 | 63%-65% | 99% |
| per record, semantic cache shared by everyone | 7.4% (6.3%-8.7%) | 136 / 1840 | 3%-15% | 93% |
| per record, semantic cache per person | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 100% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 98% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 98% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1840 | 0%-0% | 99% |
