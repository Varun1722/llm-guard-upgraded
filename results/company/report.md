
### Company names, test half: mentions caught / other uses wrongly flagged (%)

| Model | threshold | average F1 | finer_ord | wnut17 | conll2002 | mapa | multinerd | ambiguous | indian |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| word match, no model | 0.5 | 91.1 | 100 / 100 | 100 / 100 | 100 / 100 | 100 / - | 100 / 100 | 100 / 100 | 100 / 100 |
| nuner-shipped | 0.5 | 72.9 | 81 / 0 | 83 / 22 | 56 / 9 | 34 / - | 69 / 7 | 46 / 16 | 1 / 0 |
| gliner2-multi | 0.05 | 92.7 | 98 / 50 | 96 / 56 | 96 / 61 | 100 / - | 100 / 67 | 100 / 73 | 95 / 64 |
| gliner2-guardrails-pii | 0.05 | 94.4 | 98 / 0 | 100 / 56 | 96 / 39 | 98 / - | 100 / 45 | 95 / 39 | 94 / 31 |
| gliner2.5-multi | 0.05 | 91.6 | 95 / 0 | 92 / 56 | 96 / 72 | 96 / - | 99 / 67 | 98 / 71 | 94 / 60 |
| gliner2.5-small | 0.05 | 89.3 | 99 / 0 | 92 / 89 | 91 / 89 | 94 / - | 99 / 95 | 100 / 100 | 53 / 60 |
| horizon-pii-small | 0.05 | 20.4 | 34 / 0 | 17 / 0 | 2 / 0 | 19 / - | 3 / 0 | 0 / 0 | 0 / 0 |
| davlan-xlmr | 0.05 | 93.7 | 95 / 0 | 88 / 22 | 93 / 9 | 88 / - | 95 / 17 | 84 / 8 | 74 / 4 |
| wikineural | 0.05 | 88.3 | 89 / 0 | 54 / 11 | 76 / 15 | 76 / - | 100 / 7 | 96 / 6 | 55 / 7 |

Training overlap: davlan-xlmr: conll2002 is in its training data; wikineural: same authors and method as multinerd and ambiguous
