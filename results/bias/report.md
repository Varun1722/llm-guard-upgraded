† = the model's training data overlaps this set, so the number never decides anything.

### Biased text caught (%) when 1% of neutral text is flagged (test half)

| Model | babe | wnc | checkthat_de | checkthat_it | decision average |
|---|---:|---:|---:|---:|---:|
| valurank-shipped | 9.4 | 33.1† | 1.1 | 2.5 | 4.3 (3 sets) |
| valurank-plain | 10.1 | 33.1† | 1.1 | 1.6 | 4.3 (3 sets) |
| roberta-anno-lexical | 52.8 | 2.6 | 9.1 | 5.7 | 17.6 (4 sets) |
| roberta-babe | 69.8† | 3.9 | 10.2 | 6.6 | 6.9 (3 sets) |
| magpie-xlm | 50.3† | 2.2† | 10.2 | 1.6 | 5.9 (2 sets) |
| himel7 | 67.4† | 5.7 | 4.5 | 13.1 | 7.8 (3 sets) |

### Area under the ROC curve (test half)

| Model | babe | wnc | checkthat_de | checkthat_it |
|---|---:|---:|---:|---:|
| valurank-shipped | 0.729 | 0.866† | 0.523 | 0.507 |
| valurank-plain | 0.726 | 0.864† | 0.525 | 0.517 |
| roberta-anno-lexical | 0.914 | 0.562 | 0.742 | 0.654 |
| roberta-babe | 0.948† | 0.608 | 0.703 | 0.700 |
| magpie-xlm | 0.926† | 0.618† | 0.775 | 0.740 |
| himel7 | 0.929† | 0.616 | 0.766 | 0.739 |

### Neutral text flagged (%) when the threshold is the one that flags 1% of BABE dev neutral text

| Model | wnc | checkthat_de | checkthat_it |
|---|---:|---:|---:|
| valurank-shipped | 1.5† | 0.0 | 0.0 |
| valurank-plain | 1.8† | 0.0 | 0.0 |
| roberta-anno-lexical | 3.3 | 0.0 | 0.0 |
| roberta-babe | 14.7 | 0.0 | 0.0 |
| magpie-xlm | 3.7† | 2.5 | 3.4 |
| himel7 | 7.0 | 0.0 | 0.0 |

### At the default threshold (%): biased text caught (:1), neutral text flagged (:0)

| Model | babe:1 | babe:0 | wnc:1 | wnc:0 | checkthat_de:1 | checkthat_de:0 | checkthat_it:1 | checkthat_it:0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| valurank-shipped | 50.0 | 18.0 | 62.5† | 10.7† | 1.1 | 2.0 | 3.3 | 3.1 |
| valurank-plain | 49.7 | 18.4 | 62.5† | 10.5† | 1.1 | 2.5 | 4.1 | 3.1 |
| roberta-anno-lexical | 80.2 | 12.7 | 23.9 | 17.1 | 12.5 | 4.1 | 23.0 | 11.8 |
| roberta-babe | 77.1† | 2.2† | 34.0 | 21.7 | 11.4 | 1.0 | 8.2 | 2.3 |
| magpie-xlm | 72.9† | 6.1† | 26.1† | 15.8† | 44.3 | 15.2 | 48.4 | 17.6 |
| himel7 | 79.5† | 8.8† | 25.4 | 13.8 | 4.5 | 1.0 | 30.3 | 5.3 |

### Per language, caught (%) at 1% false alarms: English is BABE, German and Italian are CheckThat

| Model | en | de | it |
|---|---:|---:|---:|
| valurank-shipped | 9.4 | 1.1 | 2.5 |
| valurank-plain | 10.1 | 1.1 | 1.6 |
| roberta-anno-lexical | 52.8 | 9.1 | 5.7 |
| roberta-babe | 69.8† | 10.2 | 6.6 |
| magpie-xlm | 50.3† | 10.2 | 1.6 |
| himel7 | 67.4† | 4.5 | 13.1 |

No test set exists here for French, Spanish, Portuguese, Dutch or any Indian language.

### Difference to the shipped model, points caught at 1% false alarms, on sets where neither model's training data overlaps (95% interval)

| Model | sets | difference |
|---|---|---:|
| valurank-plain | babe, checkthat_de, checkthat_it | -0.0 (-0.7 to +0.5) |
| roberta-anno-lexical | babe, checkthat_de, checkthat_it | +18.2 (+14.9 to +21.6) |
| roberta-babe | checkthat_de, checkthat_it | +6.6 (+2.7 to +10.8) |
| magpie-xlm | checkthat_de, checkthat_it | +4.1 (+0.5 to +8.1) |
| himel7 | checkthat_de, checkthat_it | +7.0 (+3.0 to +11.1) |

### Training-overlap probe: accuracy at the default threshold on BABE train rows against BABE test rows

| Model | train rows | test rows | gap |
|---|---:|---:|---:|
| valurank-shipped | 64.5 | 63.4 | +1.1 |
| valurank-plain | 64.5 | 63.3 | +1.2 |
| roberta-anno-lexical | 84.0 | 83.1 | +0.9 |
| roberta-babe | 89.0 | 87.1 | +1.9 |
| magpie-xlm | 85.0 | 83.8 | +1.2 |
| himel7 | 94.2 | 85.2 | +9.0 |
