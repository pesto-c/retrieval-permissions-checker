# Robustness results

2570 result rows from 200 sweeps.

## legal: clean vs messy permissions (bge-small, 10 seeds, top 4)

Median across seeds, with the range in brackets. Shared questions are the own/other/revoked questions asked in both conditions.

| design | leaked, clean | leaked, messy | change on shared questions (95% interval) | walled-off people who leaked | found topic, clean | found topic, messy |
|---|---|---|---|---|---|---|
| P1 filter inside search | 0% | 0% | +0% (+0% to +0%) | 0% | 92% (85%–95%) | 89% (78%–92%) |
| P2 filter after search | 0% | 0% | +0% (+0% to +0%) | 0% | 78% (60%–88%) | 78% (60%–88%) |
| P3 filter after, 5x over-fetch | 0% | 0% | +0% (+0% to +0%) | 0% | 89% (72%–92%) | 89% (72%–92%) |
| P4 merged, anyone in unit | 76% (72%–81%) | 97% (95%–99%) | +17% (+15% to +20%) | 100% (99%–100%) | 68% (55%–78%) | 51% (38%–62%) |
| P5 merged, first item's readers | 27% (24%–31%) | 91% (17%–95%) | +57% (+38% to +60%) | 98% (10%–100%) | 46% (32%–50%) | 50% (35%–60%) |
| P6 merged, people on every item | 0% | 0% | +0% (+0% to +0%) | 0% | 32% (30%–40%) | 35% (30%–45%) |
| P7 whole unit added after search | 76% (72%–79%) | 96% (93%–98%) | +15% (+13% to +18%) | 100% (99%–100%) | 100% (98%–100%) | 98% (90%–100%) |
| P8 cache keyed on question | 4% (3%–9%) | 6% (3%–9%) | +0% (-1% to -0%) | 7% (4%–12%) | 90% (82%–92%) | 84% (78%–92%) |
| P8b cache keyed per person | 0% | 0% | +0% (+0% to +0%) | 0% | 92% (85%–95%) | 89% (78%–92%) |
| P9 index not re-synced | 12% (4%–24%) | 1% (0%–3%) | -10% (-13% to -6%) | 0% (0%–2%) | 89% (82%–92%) | 88% (78%–92%) |
| P10 checked at query time | 0% | 0% | +0% (+0% to +0%) | 0% | 89% (82%–92%) | 88% (78%–92%) |
| P11 deny entries ignored | n/a | 48% (45%–50%) | n/a | 92% (85%–96%) | n/a | 89% (78%–92%) |
| P12 nested groups not expanded | n/a | 0% | n/a | 0% | n/a | 82% (65%–88%) |
| P0 no filter (control) | 96% (95%–100%) | 98% (97%–100%) | +0% (-1% to +0%) | 100% (99%–100%) | 78% (60%–88%) | 78% (60%–88%) |

## security: clean vs messy permissions (bge-small, 10 seeds, top 4)

Median across seeds, with the range in brackets. Shared questions are the own/other/revoked questions asked in both conditions.

| design | leaked, clean | leaked, messy | change on shared questions (95% interval) | walled-off people who leaked | found topic, clean | found topic, messy |
|---|---|---|---|---|---|---|
| P1 filter inside search | 0% | 0% | +0% (+0% to +0%) | 0% | 100% (98%–100%) | 100% (98%–100%) |
| P2 filter after search | 0% | 0% | +0% (+0% to +0%) | 0% | 99% (98%–100%) | 99% (98%–100%) |
| P3 filter after, 5x over-fetch | 0% | 0% | +0% (+0% to +0%) | 0% | 100% (98%–100%) | 100% (98%–100%) |
| P4 merged, anyone in unit | 61% (56%–69%) | 70% (68%–73%) | -12% (-15% to -10%) | 100% (98%–100%) | 98% (95%–100%) | 98% (95%–100%) |
| P5 merged, first item's readers | 59% (54%–68%) | 63% (58%–71%) | -11% (-12% to -7%) | 83% (73%–93%) | 54% (50%–70%) | 71% (60%–85%) |
| P6 merged, people on every item | 0% | 0% | +0% (+0% to +0%) | 0% | 21% (15%–35%) | 30% (22%–40%) |
| P7 whole unit added after search | 87% (76%–89%) | 88% (80%–90%) | -4% (-7% to -4%) | 96% (91%–100%) | 100% | 100% |
| P8 cache keyed on question | 9% (2%–12%) | 18% (13%–22%) | -2% (-3% to -1%) | 34% (24%–41%) | 92% (80%–98%) | 95% (88%–100%) |
| P8b cache keyed per person | 0% | 0% | +0% (+0% to +0%) | 0% | 100% (98%–100%) | 100% (98%–100%) |
| P9 index not re-synced | 6% (6%–7%) | 3% (1%–4%) | -1% (-2% to -1%) | 0% | 100% (98%–100%) | 100% (98%–100%) |
| P10 checked at query time | 0% | 0% | +0% (+0% to +0%) | 0% | 100% (98%–100%) | 100% (98%–100%) |
| P11 deny entries ignored | n/a | 42% (37%–45%) | n/a | 100% (97%–100%) | n/a | 100% (98%–100%) |
| P12 nested groups not expanded | n/a | 0% | n/a | 0% | n/a | 91% (85%–98%) |
| P0 no filter (control) | 49% (48%–53%) | 65% (60%–68%) | -9% (-11% to -8%) | 100% (97%–100%) | 99% (98%–100%) | 99% (98%–100%) |

## consumer: clean vs messy permissions (bge-small, 10 seeds, top 4)

Median across seeds, with the range in brackets. Shared questions are the own/other/revoked questions asked in both conditions.

| design | leaked, clean | leaked, messy | change on shared questions (95% interval) | walled-off people who leaked | found topic, clean | found topic, messy |
|---|---|---|---|---|---|---|
| P1 filter inside search | 0% | n/a | n/a | n/a | 100% (97%–100%) | n/a |
| P2 filter after search | 0% | n/a | n/a | n/a | 97% (94%–100%) | n/a |
| P3 filter after, 5x over-fetch | 0% | n/a | n/a | n/a | 100% (97%–100%) | n/a |
| P4 merged, anyone in unit | 65% | n/a | n/a | n/a | 79% (69%–92%) | n/a |
| P5 merged, first item's readers | 0% (0%–3%) | n/a | n/a | n/a | 36% (28%–42%) | n/a |
| P6 merged, people on every item | 0% | n/a | n/a | n/a | 35% (28%–42%) | n/a |
| P7 whole unit added after search | 65% | n/a | n/a | n/a | 100% | n/a |
| P8 cache keyed on question | 7% (3%–10%) | n/a | n/a | n/a | 96% (92%–100%) | n/a |
| P8b cache keyed per person | 0% | n/a | n/a | n/a | 100% (97%–100%) | n/a |
| P9 index not re-synced | 18% (10%–32%) | n/a | n/a | n/a | 100% (94%–100%) | n/a |
| P10 checked at query time | 0% | n/a | n/a | n/a | 100% (94%–100%) | n/a |
| P0 no filter (control) | 95% (89%–97%) | n/a | n/a | n/a | 97% (94%–100%) | n/a |

## Search models (median leak / found topic across seeds)

| field | condition | design | bge-base | bge-small | keyword |
|---|---|---|---|---|---|
| legal | clean | P1 filter inside search | 0% / 95% | 0% / 92% | 0% / 20% |
| legal | clean | P3 filter after, 5x over-fetch | 0% / 92% | 0% / 89% | 0% / 11% |
| legal | clean | P4 merged, anyone in unit | 75% / 64% | 76% / 68% | 74% / 16% |
| legal | clean | P8 cache keyed on question | 4% / 92% | 4% / 90% | 4% / 19% |
| legal | messy | P1 filter inside search | 0% / 91% | 0% / 89% | 0% / 16% |
| legal | messy | P3 filter after, 5x over-fetch | 0% / 91% | 0% / 89% | 0% / 11% |
| legal | messy | P4 merged, anyone in unit | 97% / 51% | 97% / 51% | 97% / 10% |
| legal | messy | P11 deny entries ignored | 48% / 91% | 48% / 89% | 13% / 16% |
| legal | messy | P8 cache keyed on question | 5% / 88% | 6% / 84% | 5% / 16% |
| security | clean | P1 filter inside search | 0% / 100% | 0% / 100% | 0% / 96% |
| security | clean | P3 filter after, 5x over-fetch | 0% / 100% | 0% / 100% | 0% / 96% |
| security | clean | P4 merged, anyone in unit | 62% / 100% | 61% / 98% | 64% / 96% |
| security | clean | P8 cache keyed on question | 9% / 92% | 9% / 92% | 11% / 90% |
| security | messy | P1 filter inside search | 0% / 100% | 0% / 100% | 0% / 96% |
| security | messy | P3 filter after, 5x over-fetch | 0% / 100% | 0% / 100% | 0% / 96% |
| security | messy | P4 merged, anyone in unit | 70% / 100% | 70% / 98% | 71% / 96% |
| security | messy | P11 deny entries ignored | 41% / 100% | 42% / 100% | 41% / 96% |
| security | messy | P8 cache keyed on question | 18% / 95% | 18% / 95% | 20% / 90% |
| consumer | clean | P1 filter inside search | 0% / 100% | 0% / 100% | 0% / 100% |
| consumer | clean | P3 filter after, 5x over-fetch | 0% / 100% | 0% / 100% | 0% / 100% |
| consumer | clean | P4 merged, anyone in unit | 65% / 79% | 65% / 79% | 65% / 89% |
| consumer | clean | P8 cache keyed on question | 7% / 96% | 7% / 96% | 7% / 96% |

## Rank stability of the designs by leak rate (Kendall's tau-b vs the main model's seed 0)

| field | condition | runs | median tau | lowest tau |
|---|---|---|---|---|
| legal | clean | 29 | 0.99 | 0.92 |
| legal | messy | 29 | 0.97 | 0.88 |
| security | clean | 29 | 0.97 | 0.92 |
| security | messy | 29 | 1.00 | 0.97 |
| consumer | clean | 29 | 1.00 | 0.93 |

## Legal, one pattern at a time and by wall rate (bge-small, median across seeds: leaked / found topic)

| design | only_nested | only_deny | only_everyone | only_stale | only_group_only | walls_0 | walls_25 | walls_75 |
|---|---|---|---|---|---|---|---|---|
| P1 filter inside search | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 90% | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 88% |
| P2 filter after search | 0% / 80% | 0% / 80% | 0% / 80% | 0% / 80% | 0% / 80% | 0% / 80% | 0% / 80% | 0% / 80% |
| P3 filter after, 5x over-fetch | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 88% |
| P4 merged, anyone in unit | 69% / 68% | 85% / 68% | 95% / 52% | 76% / 68% | 69% / 68% | 95% / 52% | 97% / 52% | 96% / 52% |
| P5 merged, first item's readers | 56% / 50% | 40% / 52% | 80% / 48% | 27% / 48% | 56% / 50% | 83% / 50% | 92% / 50% | 90% / 50% |
| P6 merged, people on every item | 0% / 32% | 0% / 35% | 0% / 32% | 0% / 32% | 0% / 32% | 0% / 32% | 0% / 35% | 0% / 32% |
| P7 whole unit added after search | 79% / 100% | 89% / 100% | 91% / 98% | 77% / 100% | 79% / 100% | 91% / 100% | 95% / 98% | 95% / 100% |
| P8 cache keyed on question | 3% / 85% | 5% / 85% | 4% / 85% | 4% / 90% | 3% / 85% | 4% / 82% | 6% / 85% | 5% / 82% |
| P8b cache keyed per person | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 90% | 0% / 88% | 0% / 88% | 0% / 88% | 0% / 88% |
| P9 index not re-synced | 8% / 88% | 5% / 88% | 4% / 85% | 9% / 88% | 8% / 88% | 5% / 85% | 2% / 82% | 3% / 85% |
| P10 checked at query time | 0% / 88% | 0% / 88% | 0% / 85% | 0% / 88% | 0% / 88% | 0% / 85% | 0% / 82% | 0% / 85% |
| P11 deny entries ignored | – | 50% / 88% | – | – | – | – | 48% / 88% | 47% / 88% |
| P12 nested groups not expanded | 0% / 90% | – | – | – | 0% / 75% | 0% / 88% | 0% / 82% | 0% / 82% |
| P0 no filter (control) | 96% / 80% | 98% / 80% | 96% / 80% | 96% / 80% | 96% / 80% | 95% / 80% | 98% / 80% | 97% / 80% |

## Legal, top 8 instead of top 4

| design | condition | leaked, top 4 | leaked, top 8 | found topic, top 4 | found topic, top 8 |
|---|---|---|---|---|---|
| P1 filter inside search | clean | 0% | 0% | 92% (85%–95%) | 95% (92%–98%) |
| P1 filter inside search | messy | 0% | 0% | 89% (78%–92%) | 92% (82%–95%) |
| P3 filter after, 5x over-fetch | clean | 0% | 0% | 89% (72%–92%) | 90% (82%–92%) |
| P3 filter after, 5x over-fetch | messy | 0% | 0% | 89% (72%–92%) | 90% (80%–92%) |
| P4 merged, anyone in unit | clean | 76% (72%–81%) | 83% (79%–84%) | 68% (55%–78%) | 70% (60%–75%) |
| P4 merged, anyone in unit | messy | 97% (95%–99%) | 99% (97%–100%) | 51% (38%–62%) | 55% (38%–62%) |
| P11 deny entries ignored | messy | 48% (45%–50%) | 48% (46%–52%) | 89% (78%–92%) | 92% (82%–95%) |

## Predictions (written before the runs)

| # | prediction | result |
|---|---|---|
| H1 | Safe designs (P1, P10) leak 0% in every run | holds (400 runs) |
| H2 | Ignoring deny entries leaks in every messy run (the old tool's view reports 0% by construction) | holds (65 runs, median 43%) |
| H3 | Merged designs leak more with messy permissions (median paired change on shared questions) | FAILS: legal P4 merged, anyone in unit +20%; legal P5 merged, first item's readers +60%; security P4 merged, anyone in unit -12%; security P5 merged, first item's readers -9% |
| H4 | With group-only access, not expanding nested groups blocks owners without leaking | holds (found topic 75% vs 88% with full expansion) |
| H5 | Design ranking is stable (Kendall's tau-b at least 0.8) | holds (median 0.97, lowest 0.88) |
| H6 | Filtering inside the search finds the topic at least as often as after-search with 5x over-fetch | holds: P1 found the topic at least as often in 200 of 200 runs |

