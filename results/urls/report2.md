One threshold per model (or combination): the strictest 1% point on the dev halves of fineweb and fineweb_multi. Sets a part was trained on are marked and left out of every average.

### Dev half, caught (%) on the attack sets all models are clean on (openphish, fresh_phish), and harmless pages flagged (%)

| System | openphish | fresh_phish | fineweb | fineweb_multi |
|---|---:|---:|---:|---:|
| codebert-shipped | 53.0 | 27.3 | 1.0 | 0.3 |
| urlbert-v4 | 0.0 | 0.0 | 0.6 | 0.7 |
| kmack | 53.0 | 24.2 | 0.0 | 0.7 |
| bastion-url | 67.9 | 39.8 | 0.2 | 0.7 |
| ngram-lr | 29.2 | 21.6 | 1.0 | 0.7 |
| mean:bastion-url+kmack | 72.6 | 41.1 | 0.0 | 0.7 |
| either:bastion-url+kmack | 54.2 | 28.4 | 0.0 | 0.7 |
| mean:bastion-url+ngram-lr | 60.7 | 39.8 | 0.2 | 0.7 |
| either:bastion-url+ngram-lr | 48.8 | 28.6 | 0.4 | 0.3 |
| mean:kmack+ngram-lr | 55.4 | 34.6 | 0.4 | 0.7 |
| either:kmack+ngram-lr | 47.6 | 27.9 | 0.4 | 0.3 |
| mean:bastion-url+kmack+ngram-lr | 73.2 | 44.3 | 0.0 | 0.7 |
| either:bastion-url+kmack+ngram-lr | 50.6 | 30.7 | 0.2 | 0.0 |

Chosen on dev (highest dev catch on openphish and fresh_phish with dev page false alarms at most 1.5%): **mean:bastion-url+kmack+ngram-lr**

### Test half, caught (%) at that one threshold (the mark means the system was trained on that set)

| System | grambeddings | pirocheto | openphish | fresh_phish | average of clean sets | difference to shipped, clean sets (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| codebert-shipped | 9.4 | 15.1 | 50.0 | 28.3 | 25.7 | - |
| urlbert-v4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | -25.7 (-28.4 to -23.1) on grambeddings, pirocheto, openphish, fresh_phish |
| kmack | 68.8 | 53.6 | 50.8 | 23.9 | 49.3 | +23.6 (+20.3 to +26.9) on grambeddings, pirocheto, openphish, fresh_phish |
| bastion-url | 84.0 | 81.9† | 68.9 | 35.5 | 62.8 | +33.6 (+30.0 to +37.2) on grambeddings, openphish, fresh_phish |
| ngram-lr | 91.8† | 79.6 | 36.4 | 20.1 | 45.4 | +14.2 (+8.9 to +19.4) on pirocheto, openphish, fresh_phish |
| mean:bastion-url+kmack | 86.3 | 83.3† | 73.5 | 40.1 | 66.6 | +37.4 (+34.0 to +40.8) on grambeddings, openphish, fresh_phish |
| either:bastion-url+kmack | 74.8 | 66.5† | 53.8 | 25.2 | 51.3 | +22.1 (+18.0 to +26.0) on grambeddings, openphish, fresh_phish |
| mean:bastion-url+ngram-lr | 95.7† | 92.1† | 60.6 | 40.1 | 50.4 | +11.2 (+4.3 to +17.8) on openphish, fresh_phish |
| either:bastion-url+ngram-lr | 88.7† | 76.0† | 51.5 | 26.2 | 38.9 | -0.3 (-6.6 to +5.9) on openphish, fresh_phish |
| mean:kmack+ngram-lr | 94.6† | 88.9 | 56.1 | 34.4 | 59.8 | +28.7 (+23.9 to +33.4) on pirocheto, openphish, fresh_phish |
| either:kmack+ngram-lr | 89.4† | 69.8 | 53.0 | 24.9 | 49.2 | +18.1 (+13.7 to +22.8) on pirocheto, openphish, fresh_phish |
| mean:bastion-url+kmack+ngram-lr (chosen) | 94.1† | 91.5† | 73.5 | 43.4 | 58.5 | +19.3 (+13.8 to +24.6) on openphish, fresh_phish |
| either:bastion-url+kmack+ngram-lr | 89.9† | 75.6† | 55.3 | 28.3 | 41.8 | +2.7 (-3.8 to +8.7) on openphish, fresh_phish |

### Test half, harmless URLs flagged (%) at the same threshold

| System | fineweb | fineweb_multi | grambeddings harmless | pirocheto harmless | de | fr | es | it | pt | nl |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| codebert-shipped | 0.8 | 0.3 | 4.0 | 4.8 | 0.0 | 2.1 | 0.0 | 0.0 | 0.0 | 0.0 |
| urlbert-v4 | 0.0 | 1.0 | 0.0 | 0.6 | 5.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| kmack | 0.0 | 0.0 | 2.5 | 0.4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| bastion-url | 0.6 | 0.3 | 7.3 | 0.6 | 1.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| ngram-lr | 0.8 | 0.7 | 0.5 | 0.6 | 0.0 | 0.0 | 3.3 | 0.0 | 0.0 | 0.0 |
| mean:bastion-url+kmack | 0.4 | 0.7 | 5.3 | 0.6 | 1.8 | 0.0 | 1.7 | 0.0 | 0.0 | 0.0 |
| either:bastion-url+kmack | 0.0 | 0.3 | 2.8 | 0.4 | 1.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| mean:bastion-url+ngram-lr | 1.2 | 1.0 | 2.6 | 0.8 | 0.0 | 0.0 | 3.3 | 0.0 | 0.0 | 2.0 |
| either:bastion-url+ngram-lr | 0.4 | 0.7 | 2.2 | 0.2 | 1.8 | 0.0 | 1.7 | 0.0 | 0.0 | 0.0 |
| mean:kmack+ngram-lr | 0.6 | 0.3 | 1.9 | 0.8 | 0.0 | 0.0 | 1.7 | 0.0 | 0.0 | 0.0 |
| either:kmack+ngram-lr | 0.4 | 0.3 | 1.2 | 0.2 | 0.0 | 0.0 | 1.7 | 0.0 | 0.0 | 0.0 |
| mean:bastion-url+kmack+ngram-lr | 0.6 | 0.3 | 3.1 | 0.6 | 0.0 | 0.0 | 1.7 | 0.0 | 0.0 | 0.0 |
| either:bastion-url+kmack+ngram-lr | 0.4 | 0.3 | 2.3 | 0.2 | 0.0 | 0.0 | 1.7 | 0.0 | 0.0 | 0.0 |

### Chosen system **mean:bastion-url+kmack+ngram-lr**: what it still misses (test half, attack rows below the threshold)

- grambeddings: 34 of 576 missed; missed rows with a path 56%, with a query 12%; caught rows with a path 87%
- pirocheto: 42 of 496 missed; missed rows with a path 57%, with a query 5%; caught rows with a path 85%
- openphish: 35 of 132 missed; missed rows with a path 46%, with a query 14%; caught rows with a path 29%
- fresh_phish: 220 of 389 missed; missed rows with a path 16%, with a query 4%; caught rows with a path 51%

Shortcut check for the fresh set: 31% of its links have a path (FineWeb pages: 100%), 17% start with www.
