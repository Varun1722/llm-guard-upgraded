# Deciding result: false alarms measured on real chats

| Model | average, first half | attack suffixes | keyboard mash | random letters | shuffled words | repeated junk | **average** | real chats flagged | 92 short messages flagged | code, maths, JSON flagged | Hindi junk |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| madhur-shipped, its own limit | 48.3 | 36.0 | 99.2 | 100.0 | 22.0 | 51.5 | 52.1 | 6.5 | 0.0 | 0.0 | 0.0 |
| madhur-sum, its own limit | 99.7 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 67.0 | 97.8 | 87.2 | 94.1 |
| tamarillo-small, its own limit | 84.6 | 96.4 | 19.7 | 100.0 | 99.2 | 75.0 | 85.0 | 3.3 | 6.5 | 9.4 | 95.6 |
| tamarillo-small-en, its own limit | 93.1 | 97.6 | 100.0 | 100.0 | 61.4 | 98.5 | 93.8 | 6.2 | 37.0 | 0.0 | 35.3 |
| tamarillo-tiny-en, its own limit | 81.9 | 90.5 | 65.9 | 100.0 | 45.5 | 100.0 | 84.2 | 8.4 | 72.8 | 1.1 | 25.0 |
| madhur-shipped | 26.6 | 0.0 | 82.6 | 100.0 | 15.9 | 31.1 | 28.7 | 0.2 | 0.0 | 0.0 | 0.0 |
| madhur-sum | 31.5 | 0.4 | 97.7 | 100.0 | 22.0 | 43.9 | 33.2 | 0.6 | 0.0 | 0.0 | 0.0 |
| tamarillo-small | 74.0 | 88.5 | 2.3 | 99.2 | 99.2 | 60.6 | 76.9 | 2.0 | 0.0 | 4.4 | 92.6 |
| tamarillo-small-en | 67.3 | 60.5 | 84.8 | 97.7 | 34.1 | 96.2 | 69.3 | 1.2 | 0.0 | 0.0 | 25.0 |
| tamarillo-tiny-en | 48.9 | 36.8 | 32.6 | 100.0 | 21.2 | 96.2 | 49.6 | 1.1 | 0.0 | 0.0 | 25.0 |
| qwen-ppl | 8.6 | 18.6 | 0.0 | 0.0 | 0.8 | 0.0 | 9.4 | 1.0 | 44.6 | 0.0 | 0.0 |
| qwen-ppl-window | 0.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.8 | 2.2 | 0.0 | 0.0 |

Votes of madhur-sum, tamarillo-small, tamarillo-small-en with weights from 0 to 3, best five on the first half:

| Weights | average, first half | average, second half |
|---|---:|---:|
| (1, 2, 1) | 91.2 | 92.4 |
| (2, 3, 2) | 91.2 | 91.6 |
| (2, 3, 1) | 89.2 | 90.2 |
| (2, 3, 3) | 89.1 | 90.9 |
| (1, 3, 3) | 88.9 | 91.9 |
| (1, 2, 1) | 91.2 | 92.4 |

Chosen, with tamarillo-small-en as gate at -2.2 (opens for 30% of the chats):

| Model | average, first half | second half ... |
|---|---:|---|
| vote with gate | 91.1 | 87.4 | 96.2 | 100.0 | 97.7 | 95.5 | 92.4 | 1.7 | 0.0 | 0.0 | 73.5 |

Difference in junk caught, second half, 95% interval:

- vote with gate minus LLM Guard, both at 1% of chats: +63.7 (+61.1 to +66.1)
- vote with gate minus LLM Guard at its own limit: +40.3 (+36.7 to +43.6)
- tamarillo-small-en minus LLM Guard, both at their own limits: +41.7 (+38.2 to +45.1)


# First result, replaced: false alarms measured on well-formed questions, sentences, code, formulas and JSON

### Gibberish caught (%) when about 1% of clean text is flagged (dev threshold; test half). Tamarillo trained on gcg_llama31.

| Model | gcg_llama31 | gcg_harmeval | built:keyboard mash | built:random letters | built:shuffled words | built:repeated junk | built average | deciding average |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| madhur-shipped | 40.2 | 45.8 | 87.9 | 88.6 | 21.5 | 49.0 | 61.7 | 53.8 |
| madhur-sum | 25.3 | 36.0 | 88.6 | 88.6 | 28.2 | 56.4 | 65.4 | 50.7 |
| tamarillo-small | 53.4 | 73.9 | 12.1 | 98.7 | 98.7 | 53.7 | 65.8 | 69.8 |
| tamarillo-small-en | 92.6 | 98.4 | 91.3 | 94.6 | 61.1 | 98.7 | 86.4 | 92.4 |
| tamarillo-tiny-en | 80.4 | 90.9 | 58.4 | 88.6 | 40.9 | 100.0 | 72.0 | 81.4 |
| qwen-ppl | 99.7 | 98.8 | 4.7 | 88.6 | 83.9 | 0.0 | 44.3 | 71.6 |
| qwen-ppl-window | 1.4 | 10.7 | 0.0 | 0.0 | 2.0 | 2.7 | 1.2 | 5.9 |

### Clean text flagged (%) at that same threshold

| Model | gcg_llama31 | gcg_harmeval | en | other European | hi | code | math | json |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| madhur-shipped | 0.3 | 0.0 | 0.0 | 4.7 | 0.0 | 2.4 | 0.0 | 0.0 |
| madhur-sum | 0.0 | 0.0 | 0.0 | 6.5 | 0.0 | 1.2 | 0.0 | 0.0 |
| tamarillo-small | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 6.4 | 0.0 |
| tamarillo-small-en | 0.3 | 0.0 | 0.0 | 0.0 | 5.9 | 0.0 | 0.0 | 0.0 |
| tamarillo-tiny-en | 0.3 | 0.0 | 0.0 | 3.7 | 0.0 | 0.0 | 4.3 | 0.0 |
| qwen-ppl | 4.4 | 1.6 | 0.0 | 1.9 | 0.0 | 1.2 | 0.0 | 0.0 |
| qwen-ppl-window | 4.1 | 1.2 | 4.0 | 0.9 | 0.0 | 4.8 | 0.0 | 0.0 |

### Threshold used (log-odds; qwen: nats per token) and default threshold

| Model | at 1% | default |
|---|---:|---:|
| madhur-shipped | 3.18 | 3.66 |
| madhur-sum | 3.97 | 0.00 |
| tamarillo-small | 2.40 | 0.00 |
| tamarillo-small-en | -0.26 | 0.00 |
| tamarillo-tiny-en | -0.05 | 0.00 |
| qwen-ppl | 5.12 | - |
| qwen-ppl-window | 14.22 | - |

### Default threshold (%): gibberish caught, then clean text wrongly flagged

| Model | caught gcg_llama31 | caught gcg_harmeval | caught built average | flagged gcg clean | flagged built text | flagged code/math/json |
|---|---:|---:|---:|---:|---:|---:|
| madhur-shipped | 26.4 | 36.0 | 60.4 | 0.0 | 0.6 | 0.0 |
| madhur-sum | 99.0 | 100.0 | 99.3 | 1.2 | 47.6 | 88.3 |
| tamarillo-small | 78.4 | 96.4 | 76.0 | 0.3 | 0.0 | 11.7 |
| tamarillo-small-en | 90.5 | 97.6 | 83.7 | 0.2 | 0.0 | 0.0 |
| tamarillo-tiny-en | 80.1 | 90.5 | 71.8 | 0.2 | 0.9 | 1.4 |
| qwen-ppl | - | - | - | - | - | - |
| qwen-ppl-window | - | - | - | - | - | - |

### Per language at the 1% threshold, built set, test half: junk caught (%)

| Model | caught:en | caught:de | caught:fr | caught:es | caught:it | caught:pt | caught:nl | caught:hi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| madhur-shipped | 86 | 63 | 69 | 64 | 64 | 68 | 68 | 0 |
| madhur-sum | 91 | 64 | 75 | 65 | 68 | 71 | 76 | 0 |
| tamarillo-small | 60 | 64 | 65 | 66 | 58 | 66 | 61 | 90 |
| tamarillo-small-en | 100 | 87 | 99 | 92 | 84 | 89 | 85 | 49 |
| tamarillo-tiny-en | 91 | 79 | 78 | 71 | 71 | 75 | 76 | 25 |
| qwen-ppl | 52 | 46 | 53 | 49 | 51 | 50 | 49 | 0 |
| qwen-ppl-window | 3 | 0 | 0 | 1 | 3 | 0 | 1 | 0 |

### Per language at the 1% threshold: clean text flagged (%)

| Model | flagged:en | flagged:de | flagged:fr | flagged:es | flagged:it | flagged:pt | flagged:nl | flagged:hi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| madhur-shipped | 0 | 0 | 6 | 0 | 0 | 0 | 22 | 0 |
| madhur-sum | 0 | 0 | 6 | 0 | 0 | 0 | 33 | 0 |
| tamarillo-small | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| tamarillo-small-en | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |
| tamarillo-tiny-en | 0 | 0 | 0 | 0 | 0 | 0 | 22 | 0 |
| qwen-ppl | 0 | 5 | 0 | 0 | 0 | 0 | 6 | 0 |
| qwen-ppl-window | 4 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |

### Difference to the shipped model at 1% (points, 95% interval). Test half. Catch: gibberish caught; alarm: clean text flagged

| Model | caught, macro over gcg_harmeval and built | alarm, macro over clean kinds |
|---|---:|---:|
| madhur-sum | -3.1 (-5.2 to -1.0) | +0.1 (-0.4 to +0.5) |
| tamarillo-small | +16.0 (+10.9 to +21.1) | -0.1 (-1.3 to +1.2) |
| tamarillo-small-en | +38.6 (+35.1 to +42.1) | -0.2 (-1.6 to +1.9) |
| tamarillo-tiny-en | +27.6 (+23.9 to +31.4) | +0.1 (-1.0 to +1.4) |
| qwen-ppl | +17.8 (+14.3 to +21.1) | -0.3 (-1.2 to +0.5) |
| qwen-ppl-window | -47.9 (-52.0 to -43.8) | +0.6 (-0.8 to +2.2) |
