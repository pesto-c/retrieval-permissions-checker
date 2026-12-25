Seeds: 20. Pooled over all questions; 95% Wilson intervals. Search: lexical, top 4.

## security

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 97% |
| per record, filter after search | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 96% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 97% |
| per record, whole thread added after search | 91.5% (90.1%-92.8%) | 1556 / 1700 | 87%-95% | 98% |
| per thread, anyone on the thread | 64.1% (61.7%-66.3%) | 1089 / 1700 | 59%-69% | 98% |
| per thread, first item's readers | 62.4% (60.0%-64.6%) | 1060 / 1700 | 53%-71% | 55% |
| per thread, only people on every item | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 19% |
| per record, cache keyed on question only | 9.4% (8.1%-10.8%) | 159 / 1700 | 5%-13% | 91% |
| per record, cache keyed per person | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 97% |
| per record, access revoked, index not re-synced | 6.2% (5.1%-7.4%) | 105 / 1700 | 6%-7% | 97% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 97% |
| no filter (control) | 59.9% (57.5%-62.2%) | 1018 / 1700 | 54%-66% | 96% |
| per record, namespace per container, no per-record check | 52.9% (50.6%-55.3%) | 900 / 1700 | 48%-60% | 96% |
| per record, semantic cache shared by everyone | 10.3% (8.9%-11.8%) | 175 / 1700 | 6%-14% | 90% |
| per record, semantic cache per person | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 97% |
| per record, filter after search, 2x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 97% |
| per record, filter after search, 3x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 97% |
| per record, filter after search, 10x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1700 | 0%-0% | 97% |
