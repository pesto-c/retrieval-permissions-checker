Seeds: 10. Pooled over all questions; 95% Wilson intervals. Search: lexical, top 4.

## healthcare (fhir+systems)

| setup | questions that leaked (95% interval) | leaked questions / asked | per-seed range | found the topic (mean) |
|---|---|---|---|---|
| per record, filter inside search | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 97% |
| per record, filter after search | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 50% |
| per record, filter after search, 5x over-fetch | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 71% |
| per record, whole thread added after search | 86.6% (84.9%-88.1%) | 1532 / 1770 | 84%-89% | 97% |
| per thread, anyone on the thread | 87.3% (85.7%-88.8%) | 1545 / 1770 | 85%-90% | 87% |
| per thread, first item's readers | 71.6% (69.4%-73.6%) | 1267 / 1770 | 67%-75% | 40% |
| per thread, only people on every item | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 12% |
| per record, cache keyed on question only | 24.4% (22.4%-26.4%) | 431 / 1770 | 22%-27% | 72% |
| per record, cache keyed per person | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 97% |
| per record, access revoked, index not re-synced | 4.8% (3.9%-5.9%) | 85 / 1770 | 5%-5% | 96% |
| per record, access revoked, checked at query time | 0.0% (0.0%-0.2%) | 0 / 1770 | 0%-0% | 96% |
| no filter (control) | 86.7% (85.1%-88.2%) | 1535 / 1770 | 84%-89% | 50% |
| per record, patient-context filter | 79.7% (77.7%-81.5%) | 1410 / 1770 | 76%-81% | 51% |
| per record, sensitivity label from visit details only | 8.0% (6.8%-9.3%) | 141 / 1770 | 6%-9% | 97% |
