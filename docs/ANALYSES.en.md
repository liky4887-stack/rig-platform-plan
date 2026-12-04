# Analyses

Numbers come from the review model. Sweep ranges are choices (INFERENCE). MEASURED here means computed here; not measured on the real site until a run page shows it.

## Owner ask sensitivity ($k per owner-year)

| Ask | LOW | HIGH |
|---|---|---|
| 60 | in-house cheaper (66.8) | in-house cheaper (959.8) |
| 80 | external cheaper (-75.1) | in-house cheaper (818.0) |
| 100 | external cheaper (-216.9) | in-house cheaper (676.2) |
| 120 | external cheaper (-358.7) | in-house cheaper (534.3) |
| 140 | external cheaper (-500.6) | in-house cheaper (392.5) |
| 160 | external cheaper (-642.4) | in-house cheaper (250.7) |
| 180 | external cheaper (-784.2) | in-house cheaper (108.8) |
| 200 | external cheaper (-926.1) | external cheaper (-33.0) |
| 220 | external cheaper (-1067.9) | external cheaper (-174.8) |
| 240 | external cheaper (-1209.7) | external cheaper (-316.7) |
| 260 | external cheaper (-1351.6) | external cheaper (-458.5) |

LOW 69.4 / HIGH 195.3

## R3 gate slip

| n | Rollout end | Slip cost ($k, before buffer) |
|---|---|---|
| 0 | Feb 2030 | 0.0 to 0.0 |
| 1 | Mar 2030 | 11.8 to 29.3 |
| 2 | Apr 2030 | 23.6 to 58.6 |
| 3 | May 2030 | 35.4 to 87.8 |
| 4 | Jun 2030 | 47.2 to 117.1 |
| 5 | Jul 2030 | 59.0 to 146.4 |
| 6 | Aug 2030 | 70.8 to 175.7 |
| 7 | Sep 2030 | 82.6 to 204.9 |
| 8 | Oct 2030 | 94.4 to 234.2 |
| 9 | Nov 2030 | 106.2 to 263.5 |
| 10 | Dec 2030 | 118.1 to 292.8 |
| 11 | Jan 2031 | 129.9 to 322.1 |
| 12 | Feb 2031 | 141.7 to 351.3 |

## Fingerprint security

n = 39960 reports (12 rigs, 37 months of 30 days, 3 tours: INFERENCE)

- 6: Collision probability 5.246e-01
- 10: Collision probability 7.091e-07
- 12: Collision probability 6.925e-10

## Offline work (sync model)

logic/offline.py, tests/test_analyses.py

## Open gap

- no tablet app, no offline client (OPEN)
- tours per day, activities and crew per tour for data volume are not in the review (OPEN)
