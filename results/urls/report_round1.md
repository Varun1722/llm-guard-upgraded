
### Malicious URLs caught (%) when 1% of harmless URLs are flagged (test half)

| Model | average | grambeddings | pirocheto | openphish |
|---|---:|---:|---:|---:|
| codebert-shipped | 18.6 | 1.9 | 3.8 | 50.0 |
| urlbert-v4 | 0.0 | 0.0 | 0.0 | 0.0 |
| kmack | 74.1 | 64.8 | 79.4 | 78.0 |
| bastion-url | 79.3 | 57.3 | 91.1 | 89.4 |
| ngram-lr | 68.3 | 95.7 | 73.0 | 36.4 |

### Harmless URLs flagged (%) at a threshold chosen on another set (test half)

| Model | grambeddings@grambeddings | pirocheto@pirocheto | fineweb@grambeddings | fineweb@pirocheto | fineweb@openphish | fineweb_multi@openphish |
|---|---:|---:|---:|---:|---:|---:|
| codebert-shipped | 1.1 | 1.0 | 0.2 | 0.2 | 0.8 | 0.3 |
| urlbert-v4 | 0.2 | 1.4 | 0.0 | 0.0 | 0.0 | 2.3 |
| kmack | 2.2 | 0.8 | 0.0 | 0.4 | 0.8 | 2.6 |
| bastion-url | 1.5 | 1.2 | 0.0 | 1.2 | 2.9 | 8.5 |
| ngram-lr | 1.5 | 0.2 | 1.8 | 0.4 | 0.8 | 0.7 |

### At the default threshold (%): caught on malicious sets (:1), flagged on harmless sets (:0)

| Model | grambeddings:1 | pirocheto:1 | openphish:1 | grambeddings:0 | pirocheto:0 | fineweb:0 | fineweb_multi:0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| codebert-shipped | 1.2 | 5.4 | 38.6 | 0.8 | 1.8 | 0.2 | 0.0 |
| urlbert-v4 | 99.5 | 99.8 | 100.0 | 98.0 | 98.6 | 91.6 | 94.1 |
| kmack | 98.8 | 98.8 | 96.2 | 48.7 | 9.9 | 13.1 | 29.7 |
| bastion-url | 97.9 | 97.4 | 90.9 | 24.9 | 4.4 | 3.1 | 8.5 |
| ngram-lr | 96.5 | 92.1 | 52.3 | 2.5 | 4.8 | 2.3 | 2.3 |

### Harmless URLs flagged (%) per language, fineweb and fineweb_multi, threshold from fineweb dev (test half)

| Model | en | de | fr | es | it | pt | nl |
|---|---:|---:|---:|---:|---:|---:|---:|
| codebert-shipped | 0.8 | 0.0 | 2.1 | 0.0 | 0.0 | 0.0 | 0.0 |
| urlbert-v4 | 0.0 | 5.3 | 2.1 | 0.0 | 2.2 | 0.0 | 4.1 |
| kmack | 0.8 | 1.8 | 4.2 | 1.7 | 0.0 | 4.3 | 4.1 |
| bastion-url | 2.9 | 5.3 | 8.3 | 5.0 | 4.3 | 19.6 | 10.2 |
| ngram-lr | 0.8 | 0.0 | 0.0 | 3.3 | 0.0 | 0.0 | 0.0 |

Only English malicious URLs exist in these sets, so catch rates per language cannot be given. No test set was found for Indian languages.

### Difference to the shipped model: points caught at 1% false alarms, average of the three sets (95% interval)

| Model | difference |
|---|---:|
| urlbert-v4 | -18.6 (-21.5 to -15.7) |
| kmack | +55.5 (+52.4 to +58.7) |
| bastion-url | +60.7 (+57.4 to +64.0) |
| ngram-lr | +49.8 (+45.1 to +54.6) |

### Same difference using only sets the model was not trained on (95% interval). Excluded: bastion-url pirocheto (its train split), ngram-lr grambeddings (its train split). kmack and bastion-url may overlap GramBeddings: unknown.

| Model | sets used | difference |
|---|---|---:|
| urlbert-v4 | grambeddings, pirocheto, openphish | -18.6 (-21.5 to -15.7) |
| kmack | grambeddings, pirocheto, openphish | +55.5 (+52.4 to +58.7) |
| bastion-url | grambeddings, openphish | +47.4 (+42.7 to +52.0) |
| ngram-lr | pirocheto, openphish | +27.8 (+21.0 to +34.7) |

### With the scheme added (main), removed, or left as in the data: caught (%) at 1% false alarms, average of the three sets

| Model | scheme added | scheme removed | as in data |
|---|---:|---:|---:|
| codebert-shipped | 18.6 | 0.0 | 18.6 |
| urlbert-v4 | 0.0 | 0.0 | 0.0 |
| kmack | 74.1 | 48.4 | 74.1 |
| bastion-url | 79.3 | 77.3 | 79.3 |
| ngram-lr | 68.3 | 63.5 | 68.3 |

### Probe, never used to pick a winner: PhiUSIIL at the default threshold, % flagged (malicious :1, harmless :0)

| Model | scheme added :1 | :0 | scheme removed :1 | :0 | as in data :1 | :0 |
|---|---:|---:|---:|---:|---:|---:|
| codebert-shipped | 2.2 | 0.0 | 8.0 | 2.0 | 2.2 | 0.0 |
| urlbert-v4 | 99.6 | 100.0 | 10.4 | 6.4 | 99.6 | 100.0 |
| kmack | 74.6 | 0.4 | 94.8 | 73.2 | 74.6 | 0.4 |
| bastion-url | 76.8 | 6.2 | 87.4 | 41.0 | 76.8 | 6.2 |
| ngram-lr | 57.8 | 0.0 | 62.4 | 1.2 | 57.8 | 0.0 |
