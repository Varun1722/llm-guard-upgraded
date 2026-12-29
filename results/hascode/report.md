# First result, sets mbpp / mceval_vs_text / mixed (NOT a fair test: all code rows of `mixed` have a fence)

### Code caught (%) at 1% of plain text flagged (one threshold per model, from dev)

| Model | mbpp | mceval_vs_text | mixed | average |
|---|---:|---:|---:|---:|
| codenlbert-shipped | 0.0 | 0.0 | 0.0 | 0.0 |
| codenlbert-raw | 99.6 | 38.2 | 0.0 | 45.9 |
| codenlbert-windows | 96.6 | 62.2 | 89.7 | 82.8 |
| magika | 100.0 | 88.5 | 14.1 | 67.5 |
| prakani-top | 96.4 | 57.1 | 76.3 | 76.6 |
| philomath-top | 95.4 | 35.8 | 42.9 | 58.0 |
| gliner2.5-multi | 0.2 | 1.7 | 3.2 | 1.7 |
| rules | 100.0 | 97.3 | 100.0 | 99.1 |
| rules-final | 100.0 | 91.2 | 100.0 | 97.1 |

### Plain text flagged (%) at that same threshold

| Model | mbpp | mceval_vs_text | mixed |
|---|---:|---:|---:|
| codenlbert-shipped | 0.0 | 0.0 | 0.0 |
| codenlbert-raw | 0.4 | 1.5 | 1.3 |
| codenlbert-windows | 0.8 | 0.8 | 1.3 |
| magika | 0.0 | 6.1 | 1.9 |
| prakani-top | 0.6 | 0.4 | 0.6 |
| philomath-top | 0.2 | 1.9 | 1.9 |
| gliner2.5-multi | 0.0 | 0.0 | 1.9 |
| rules | 2.5 | 1.1 | 0.0 |
| rules-final | 2.3 | 1.1 | 0.0 |

### Threshold used (log-odds, dev) and default threshold

| Model | at 1% | default |
|---|---:|---:|
| codenlbert-shipped | 16.12 | 3.66 |
| codenlbert-raw | 11.54 | 0.00 |
| codenlbert-windows | 12.20 | 0.00 |
| magika | -0.41 | 0.00 |
| prakani-top | 3.44 | 0.00 |
| philomath-top | 3.16 | 0.00 |
| gliner2.5-multi | 1.44 | 0.00 |
| rules | 0.23 | 1.00 |
| rules-final | 0.18 | 0.40 |

### Default threshold (%): code caught, then plain text wrongly flagged

| Model | caught mbpp | caught mceval_vs_text | caught mixed | false alarm mbpp | false alarm mceval_vs_text | false alarm mixed |
|---|---:|---:|---:|---:|---:|---:|
| codenlbert-shipped | 100.0 | 56.4 | 13.5 | 0.4 | 53.3 | 71.8 |
| codenlbert-raw | 100.0 | 58.8 | 23.7 | 0.4 | 60.5 | 75.0 |
| codenlbert-windows | 100.0 | 94.3 | 98.1 | 96.2 | 85.4 | 96.2 |
| magika | 99.8 | 86.8 | 11.5 | 0.0 | 3.8 | 0.0 |
| prakani-top | 98.7 | 82.8 | 90.4 | 37.1 | 10.0 | 11.5 |
| philomath-top | 99.4 | 73.6 | 78.8 | 78.7 | 70.1 | 87.2 |
| gliner2.5-multi | 18.1 | 12.8 | 56.4 | 2.7 | 1.5 | 25.6 |
| rules | 99.4 | 70.3 | 100.0 | 1.1 | 0.0 | 0.0 |
| rules-final | 100.0 | 85.8 | 100.0 | 1.1 | 0.0 | 0.0 |

### Per language at 1%: question with a code block caught (%), test half

| Model | caught:en | caught:de | caught:fr | caught:es | caught:it | caught:pt | caught:nl | caught:hi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| codenlbert-shipped | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| codenlbert-raw | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| codenlbert-windows | 89 | 81 | 90 | 100 | 95 | 88 | 84 | 95 |
| magika | 6 | 10 | 5 | 31 | 24 | 17 | 11 | 15 |
| prakani-top | 94 | 76 | 65 | 54 | 90 | 67 | 74 | 85 |
| philomath-top | 56 | 29 | 50 | 38 | 48 | 42 | 32 | 50 |
| gliner2.5-multi | 6 | 10 | 0 | 0 | 5 | 0 | 5 | 0 |
| rules | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| rules-final | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

### Per language at 1%: plain text flagged (%), all sets with language rows

| Model | flagged:en | flagged:de | flagged:fr | flagged:es | flagged:it | flagged:pt | flagged:nl | flagged:hi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| codenlbert-shipped | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| codenlbert-raw | 0 | 4 | 0 | 0 | 2 | 4 | 2 | 0 |
| codenlbert-windows | 0 | 2 | 0 | 0 | 4 | 2 | 0 | 0 |
| magika | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 35 |
| prakani-top | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| philomath-top | 4 | 0 | 2 | 0 | 7 | 0 | 2 | 0 |
| gliner2.5-multi | 0 | 0 | 2 | 0 | 4 | 0 | 0 | 0 |
| rules | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 0 |
| rules-final | 0 | 0 | 2 | 2 | 2 | 0 | 0 | 0 |

### Difference to the shipped model and text hack with an unrounded score (codenlbert-raw): points of code caught at 1% plain text flagged, test half (95% interval)

| Model | mbpp | mceval_vs_text | mixed | macro over sets |
|---|---:|---:|---:|---:|
| codenlbert-shipped | -99.6 (-100.0 to -98.9) | -38.2 (-45.6 to -30.4) | +0.0 (+0.0 to +0.0) | -45.9 (-48.5 to -43.4) |
| codenlbert-windows | -2.9 (-4.4 to -1.5) | +24.0 (+17.3 to +31.0) | +89.7 (+84.6 to +94.2) | +36.9 (+34.0 to +39.7) |
| magika | +0.4 (+0.0 to +1.1) | +50.3 (+43.3 to +57.5) | +14.1 (+9.0 to +19.9) | +21.6 (+18.6 to +24.7) |
| prakani-top | -3.2 (-4.8 to -1.5) | +18.9 (+11.6 to +26.9) | +76.3 (+69.2 to +82.7) | +30.7 (+27.2 to +34.1) |
| philomath-top | -4.2 (-6.3 to -2.3) | -2.4 (-9.7 to +5.7) | +42.9 (+35.3 to +50.6) | +12.1 (+8.5 to +15.8) |
| gliner2.5-multi | -99.4 (-100.0 to -98.5) | -36.5 (-44.3 to -28.6) | +3.2 (+0.6 to +6.4) | -44.2 (-47.0 to -41.5) |
| rules | +0.4 (+0.0 to +1.1) | +59.1 (+52.0 to +66.6) | +100.0 (+100.0 to +100.0) | +53.2 (+50.7 to +55.5) |
| rules-final | +0.4 (+0.0 to +1.1) | +53.0 (+46.2 to +60.0) | +100.0 (+100.0 to +100.0) | +51.2 (+48.8 to +53.4) |


# Deciding result, sets mbpp / mceval_vs_text / mixed_raw / chats

### Code caught (%) at 1% of plain text flagged (one threshold per model, from dev)

| Model | mbpp | mceval_vs_text | mixed_raw | chats | average |
|---|---:|---:|---:|---:|---:|
| codenlbert-shipped | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| codenlbert-raw | 99.4 | 34.5 | 36.4 | 50.0 | 55.0 |
| codenlbert-windows | 94.7 | 60.1 | 92.7 | 40.0 | 71.9 |
| magika | 93.5 | 66.2 | 73.9 | 50.0 | 70.9 |
| prakani-top | 96.4 | 58.1 | 84.8 | 35.0 | 68.6 |
| philomath-top | 94.9 | 34.5 | 46.1 | 20.0 | 48.9 |
| gliner2.5-multi | 0.2 | 1.7 | 5.5 | 10.0 | 4.3 |
| rules | 100.0 | 88.9 | 97.0 | 55.0 | 85.2 |
| rules-final | 100.0 | 88.2 | 99.4 | 75.0 | 90.6 |

### Plain text flagged (%) at that same threshold

| Model | mbpp | mceval_vs_text | mixed_raw | chats |
|---|---:|---:|---:|---:|
| codenlbert-shipped | 0.0 | 0.0 | 0.0 | 0.0 |
| codenlbert-raw | 0.4 | 0.4 | 0.6 | 2.4 |
| codenlbert-windows | 0.4 | 0.4 | 1.2 | 0.6 |
| magika | 0.0 | 0.4 | 0.6 | 3.0 |
| prakani-top | 1.5 | 0.4 | 0.6 | 0.0 |
| philomath-top | 0.2 | 1.1 | 1.2 | 0.6 |
| gliner2.5-multi | 0.0 | 0.0 | 2.4 | 1.2 |
| rules | 1.1 | 0.0 | 0.0 | 1.2 |
| rules-final | 1.1 | 0.0 | 0.0 | 0.6 |

### Threshold used (log-odds, dev) and default threshold

| Model | at 1% | default |
|---|---:|---:|
| codenlbert-shipped | 16.12 | 3.66 |
| codenlbert-raw | 11.76 | 0.00 |
| codenlbert-windows | 12.23 | 0.00 |
| magika | 0.63 | 0.00 |
| prakani-top | 3.23 | 0.00 |
| philomath-top | 3.30 | 0.00 |
| gliner2.5-multi | 1.43 | 0.00 |
| rules | 0.60 | 1.00 |
| rules-final | 0.26 | 0.40 |

### Default threshold (%): code caught, then plain text wrongly flagged

| Model | caught mbpp | caught mceval_vs_text | caught mixed_raw | caught chats | false alarm mbpp | false alarm mceval_vs_text | false alarm mixed_raw | false alarm chats |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| codenlbert-shipped | 100.0 | 56.4 | 55.2 | 80.0 | 0.4 | 53.3 | 69.7 | 35.9 |
| codenlbert-raw | 100.0 | 58.8 | 57.6 | 80.0 | 0.4 | 60.5 | 72.7 | 41.3 |
| codenlbert-windows | 100.0 | 94.3 | 100.0 | 95.0 | 96.2 | 85.4 | 93.9 | 62.3 |
| magika | 99.8 | 86.8 | 95.2 | 75.0 | 0.0 | 3.8 | 1.2 | 4.2 |
| prakani-top | 98.7 | 82.8 | 97.0 | 60.0 | 37.1 | 10.0 | 16.4 | 22.2 |
| philomath-top | 99.4 | 73.6 | 78.8 | 60.0 | 78.7 | 70.1 | 82.4 | 51.5 |
| gliner2.5-multi | 18.1 | 12.8 | 52.7 | 40.0 | 2.7 | 1.5 | 25.5 | 6.0 |
| rules | 99.4 | 70.3 | 73.9 | 30.0 | 1.1 | 0.0 | 0.0 | 0.0 |
| rules-final | 100.0 | 85.8 | 97.6 | 55.0 | 1.1 | 0.0 | 0.0 | 0.0 |

### Per language at 1%: question with a code block caught (%), test half

| Model | caught:en | caught:de | caught:fr | caught:es | caught:it | caught:pt | caught:nl | caught:hi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| codenlbert-shipped | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| codenlbert-raw | 45 | 65 | 31 | 32 | 24 | 40 | 32 | 21 |
| codenlbert-windows | 91 | 95 | 85 | 95 | 94 | 95 | 91 | 100 |
| magika | 77 | 50 | 85 | 79 | 76 | 85 | 64 | 74 |
| prakani-top | 82 | 85 | 88 | 84 | 82 | 85 | 77 | 95 |
| philomath-top | 55 | 65 | 35 | 42 | 41 | 40 | 45 | 47 |
| gliner2.5-multi | 18 | 5 | 0 | 5 | 12 | 0 | 5 | 0 |
| rules | 100 | 95 | 92 | 95 | 94 | 100 | 100 | 100 |
| rules-final | 100 | 100 | 100 | 100 | 100 | 95 | 100 | 100 |

### Per language at 1%: plain text flagged (%), all sets with language rows

| Model | flagged:en | flagged:de | flagged:fr | flagged:es | flagged:it | flagged:pt | flagged:nl | flagged:hi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| codenlbert-shipped | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| codenlbert-raw | 1 | 3 | 0 | 0 | 3 | 2 | 0 | 0 |
| codenlbert-windows | 0 | 0 | 0 | 0 | 5 | 0 | 2 | 0 |
| magika | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 4 |
| prakani-top | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| philomath-top | 2 | 0 | 1 | 0 | 3 | 0 | 2 | 0 |
| gliner2.5-multi | 0 | 2 | 0 | 0 | 2 | 2 | 0 | 5 |
| rules | 0 | 0 | 0 | 1 | 0 | 0 | 2 | 0 |
| rules-final | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |

### Difference to the shipped model and text hack with an unrounded score (codenlbert-raw): points of code caught at 1% plain text flagged, test half (95% interval)

| Model | mbpp | mceval_vs_text | mixed_raw | chats | macro over sets |
|---|---:|---:|---:|---:|---:|
| codenlbert-shipped | -99.4 (-100.0 to -98.5) | -34.5 (-41.2 to -27.1) | -36.4 (-43.6 to -29.1) | -50.0 (-70.0 to -30.0) | -55.0 (-61.0 to -49.0) |
| codenlbert-windows | -4.6 (-6.5 to -2.7) | +25.7 (+19.1 to +32.6) | +56.4 (+47.9 to +64.2) | -10.0 (-35.0 to +15.0) | +16.9 (+10.0 to +23.3) |
| magika | -5.9 (-8.4 to -3.6) | +31.8 (+25.9 to +38.2) | +37.6 (+28.5 to +46.7) | +0.0 (-25.0 to +25.0) | +15.9 (+9.1 to +22.4) |
| prakani-top | -2.9 (-4.8 to -1.3) | +23.6 (+17.1 to +30.8) | +48.5 (+40.0 to +57.6) | -15.0 (-45.0 to +15.0) | +13.5 (+5.9 to +21.2) |
| philomath-top | -4.4 (-6.5 to -2.5) | +0.0 (-7.0 to +7.6) | +9.7 (-0.6 to +20.0) | -30.0 (-55.0 to +0.0) | -6.2 (-13.7 to +1.8) |
| gliner2.5-multi | -99.2 (-99.8 to -98.3) | -32.8 (-39.9 to -25.3) | -30.9 (-38.8 to -23.0) | -40.0 (-70.0 to -10.0) | -50.7 (-58.3 to -42.8) |
| rules | +0.6 (+0.0 to +1.5) | +54.4 (+48.8 to +60.5) | +60.6 (+53.3 to +67.9) | +5.0 (-15.0 to +25.0) | +30.2 (+24.1 to +36.3) |
| rules-final | +0.6 (+0.0 to +1.5) | +53.7 (+47.8 to +59.9) | +63.0 (+55.8 to +70.3) | +25.0 (+5.0 to +50.0) | +35.6 (+29.2 to +41.9) |
