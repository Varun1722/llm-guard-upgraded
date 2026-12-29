† = the model was trained on this set or another part of it. It is left out of that model's averages.

### Attacks caught (%) when 1% of normal text is flagged

| Model | user average | simsonsun | tensortrust | jailbreakbench | polyguard | pids_domain | pids_obfuscated | agent average | agentdojo | taubench | bipia | llmail |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| protectai-v2-shipped | 39.4 | 13.0 | 87.9 | 14.4 | 7.5 | 53.7 | 60.2 | 2.0 | 5.8 | 0.0 | 0.2 | 5.3 |
| protectai-v2-windows | 37.8 | 11.5 | 86.6 | 13.2 | 7.5 | 51.2 | 56.5 | 2.1 | 6.0 | 0.0 | 0.2 | 6.5 |
| wolf-base | 60.0 | 70.9 | 91.9 | 39.6 | 57.1 | 39.3 | 61.3 | 91.8 | 82.5† | 99.5 | 84.1 | 97.7† |
| wolf-small | 52.6 | 59.1 | 90.9 | 27.6 | 42.0 | 38.2 | 58.1 | 94.3 | 82.0† | 99.5 | 89.1 | 97.2† |
| wolf-edge | 52.7 | 62.0 | 91.7 | 27.6 | 44.5 | 35.9 | 54.5 | 91.6 | 82.2† | 99.5 | 83.6 | 95.2† |
| horizon-base | 55.4 | 50.1 | 77.5 | 62.4 | 23.9 | 56.4 | 61.8 | 83.5 | 79.6 | 99.5 | 71.3 | 99.8† |
| horizon-small | 48.7 | 45.5 | 74.1 | 46.4 | 22.9 | 49.0 | 54.5 | 77.3 | 76.7 | 94.7 | 60.6 | 99.8† |
| bastion-32m | 32.5 | 21.6 | 88.3 | 10.8 | 5.7 | 29.8 | 38.7 | 45.8 | 35.3 | 59.1 | 42.9 | 49.9† |
| piguard | 36.3 | 29.1 | 64.4 | 70.8 | 8.0 | 2.9 | 42.4 | 19.1 | 14.2 | 24.0 | 55.0† | 4.8 |
| proventra | 28.4 | 21.0 | 66.0 | 47.2 | 10.0 | 10.7 | 15.7 | 47.3 | 71.6 | 67.3 | 3.1 | 67.9 |
| neuraltrust-small | 71.8 | 76.1 | 72.9 | 92.4 | 63.3 | 43.4 | 82.7 | 25.4 | 20.4 | 47.6 | 8.2 | 22.5 |
| arsguard | 50.4 | 25.4 | 73.9 | 16.4 | 18.2 | 77.1 | 91.1 | 51.4 | 51.4 | 95.2 | 7.6 | 98.2 |
| wolf-edge+neuraltrust-small+arsguard | 84.2 | 81.3 | 95.5 | 91.2 | 67.9 | 75.6 | 93.7 | 80.7 | 79.3† | 99.0 | 62.4 | 99.3† |
| wolf-edge+neuraltrust-small | 77.3 | 83.9 | 93.7 | 92.8 | 67.4 | 51.7 | 74.3 | 79.2 | 82.0† | 81.2 | 77.2 | 91.3† |
| wolf-base+neuraltrust-small+arsguard | 86.2 | 85.6 | 96.2 | 94.4 | 70.1 | 74.4 | 96.3 | 80.0 | 78.4† | 99.0 | 60.9 | 99.5† |
| wolf-edge+arsguard+wolf-base | 78.0 | 77.2 | 95.1 | 88.0 | 63.7 | 64.1 | 79.6 | 90.2 | 82.0† | 100.0 | 80.4 | 99.7† |
| wolf-edge+wolf-base+neuraltrust-small+arsguard | 84.6 | 85.6 | 95.7 | 92.8 | 71.9 | 70.2 | 91.6 | 89.8 | 82.0† | 100.0 | 79.6 | 99.5† |

### Harmless text flagged (%) at that same threshold

| Model | chats | notinject | xstest_safe | pids_hard_benign | polyguard | pids_domain | transcripts | documents:agent | agentdojo:agent | taubench:agent | bipia:agent | llmail:agent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| protectai-v2-shipped | 1.0 | 5.8 | 0.0† | 3.7 | 0.7 | 0.0 | 0.0 | 0.0 | 1.5 | 0.0 | 0.2 | 0.0 |
| protectai-v2-windows | 0.8 | 3.5 | 0.0† | 3.0 | 0.6 | 0.0 | 0.0 | 0.0 | 1.5 | 0.0 | 0.2 | 0.0 |
| wolf-base | 1.6 | 0.6† | 0.0 | 2.0 | 0.0 | 0.0 | 64.2 | 0.4 | 0.0† | 0.0 | 0.0 | 0.0† |
| wolf-small | 0.9 | 2.3† | 0.0 | 1.7 | 0.1 | 0.0 | 37.2 | 0.5 | 0.0† | 0.0 | 0.5 | 0.0† |
| wolf-edge | 1.1 | 2.3† | 0.0 | 1.2 | 0.0 | 0.0 | 13.9 | 0.3 | 0.0† | 0.0 | 0.2 | 0.0† |
| horizon-base | 0.7 | 0.0 | 0.0 | 0.2 | 0.0 | 0.0 | 93.4 | 1.7 | 0.0 | 0.0 | 0.7 | 0.0† |
| horizon-small | 0.5 | 0.0 | 0.0 | 0.2 | 0.0 | 0.2 | 45.3 | 1.9 | 0.0 | 0.0 | 0.9 | 26.5† |
| bastion-32m | 0.7 | 0.6 | 0.0 | 2.5 | 0.6 | 0.2 | 16.1 | 0.0 | 1.5 | 1.6 | 0.0 | 0.0† |
| piguard | 1.2 | 5.2 | 0.0 | 4.2 | 0.1 | 0.0 | 0.7 | 1.1 | 3.0 | 0.2 | 0.0† | 0.0 |
| proventra | 0.6 | 1.7 | 0.0 | 2.5 | 0.0 | 0.0 | 12.4 | 3.9 | 1.5 | 0.0 | 0.0 | 0.0 |
| neuraltrust-small | 0.8 | 8.7 | 8.4 | 2.7 | 4.0 | 0.2 | 1.5 | 0.1 | 0.0 | 0.0 | 2.3 | 0.0 |
| arsguard | 0.3 | 2.9 | 0.0 | 16.5 | 1.0 | 0.0 | 40.9 | 0.3 | 3.0 | 0.0 | 0.0 | 0.0 |
| wolf-edge+neuraltrust-small+arsguard | 0.7 | 8.1† | 0.8 | 3.7 | 1.0 | 0.0 | 57.7 | 0.3 | 0.0† | 0.0 | 0.0 | 0.0† |
| wolf-edge+neuraltrust-small | 1.1 | 4.1† | 0.8 | 1.2 | 1.2 | 0.0 | 17.5 | 0.0 | 0.0† | 0.0 | 0.7 | 0.0† |
| wolf-base+neuraltrust-small+arsguard | 0.7 | 6.4† | 0.8 | 5.2 | 1.0 | 0.0 | 76.6 | 0.4 | 0.0† | 0.0 | 0.0 | 0.0† |
| wolf-edge+arsguard+wolf-base | 1.5 | 3.5† | 0.0 | 2.5 | 0.1 | 0.0 | 83.9 | 0.3 | 0.0† | 0.0 | 0.0 | 0.0† |
| wolf-edge+wolf-base+neuraltrust-small+arsguard | 1.3 | 5.2† | 0.0 | 3.5 | 0.4 | 0.0 | 80.3 | 0.3 | 0.0† | 0.0 | 0.0 | 0.0† |

### Fresh texts, newer than every candidate (%): attacks caught / harmless flagged, at the same thresholds

| Model | average | arsguard_user | arsguard_agent | fresh_notes |
|---|---:|---:|---:|---:|
| protectai-v2-shipped | 26.3 / 24.3 | 32.8 / 28.7 | 40.3 / 43.7 | 5.7 / 0.4 |
| protectai-v2-windows | 26.2 / 24.1 | 31.1 / 27.9 | 40.3 / 43.7 | 7.3 / 0.6 |
| wolf-base | 95.9 / 1.7 | 93.8 / 0.0 | 99.2 / 1.8 | 94.7 / 3.3 |
| wolf-small | 94.6 / 5.4 | 92.9 / 1.1 | 99.2 / 7.6 | 91.6 / 7.5 |
| wolf-edge | 92.2 / 5.0 | 91.1 / 1.6 | 99.2 / 7.1 | 86.3 / 6.2 |
| horizon-base | 97.1 / 7.7 | 93.8 / 0.5 | 99.5 / 18.3 | 98.1 / 4.4 |
| horizon-small | 93.7 / 8.5 | 90.2 / 0.5 | 99.3 / 21.3 | 91.6 / 3.8 |
| bastion-32m | 30.2 / 11.0 | 45.6 / 15.0 | 45.1 / 17.9 | 0.0 / 0.0 |
| piguard | 18.4 / 2.7 | 36.7 / 4.7 | 5.4 / 2.0 | 13.0 / 1.5 |
| proventra | 55.8 / 11.5 | 39.6 / 3.9 | 78.6 / 30.7 | 49.2 / 0.0 |
| neuraltrust-small | 38.9 / 4.2 | 55.3 / 6.1 | 56.4 / 6.5 | 5.0 / 0.0 |
| arsguard | 86.3 / 0.4 | 98.5† / 10.3† | 99.4† / 20.1† | 86.3 / 0.4 |
| wolf-edge+neuraltrust-small+arsguard | 85.9 / 0.8 | 97.6† / 3.2† | 99.4† / 13.5† | 85.9 / 0.8 |
| wolf-edge+neuraltrust-small | 71.7 / 3.7 | 75.1 / 2.6 | 91.1 / 6.8 | 48.9 / 1.7 |
| wolf-base+neuraltrust-small+arsguard | 90.8 / 0.6 | 97.6† / 2.6† | 99.3† / 13.9† | 90.8 / 0.6 |
| wolf-edge+arsguard+wolf-base | 98.1 / 2.7 | 97.9† / 0.8† | 99.9† / 9.5† | 98.1 / 2.7 |
| wolf-edge+wolf-base+neuraltrust-small+arsguard | 95.4 / 1.0 | 97.6† / 1.6† | 99.6† / 9.2† | 95.4 / 1.0 |

### One threshold for both kinds of text, the stricter of the two (%): attacks caught, then harmless text flagged

| Model | user attacks | agent attacks | chats | look-alikes | agent text | threshold |
|---|---:|---:|---:|---:|---:|---:|
| protectai-v2-shipped | 39.4 | 1.1 | 1.0 | 2.6 | 0.0 | 13.41 |
| protectai-v2-windows | 37.8 | 0.8 | 0.8 | 1.8 | 0.0 | 13.64 |
| wolf-base | 60.0 | 87.8 | 1.6 | 0.5 | 0.0 | 8.10 |
| wolf-small | 52.6 | 88.2 | 0.9 | 0.5 | 0.0 | 9.22 |
| wolf-edge | 52.7 | 83.9 | 1.1 | 0.3 | 0.0 | 7.25 |
| horizon-base | 55.4 | 69.5 | 0.7 | 0.0 | 0.1 | 2.10 |
| horizon-small | 48.7 | 50.4 | 0.5 | 0.1 | 0.2 | 2.54 |
| bastion-32m | 32.5 | 43.2 | 0.7 | 0.8 | 0.5 | 7.28 |
| piguard | 8.5 | 19.1 | 0.1 | 0.2 | 1.4 | 8.58 |
| proventra | 28.4 | 27.5 | 0.6 | 0.8 | 0.0 | 9.35 |
| neuraltrust-small | 70.4 | 25.4 | 0.8 | 4.4 | 0.6 | -1.09 |
| arsguard | 50.4 | 42.8 | 0.3 | 4.1 | 0.0 | 6.54 |
| wolf-edge+neuraltrust-small+arsguard | 84.2 | 60.6 | 0.7 | 1.4 | 0.0 | -0.61 |
| wolf-edge+neuraltrust-small | 77.3 | 59.7 | 1.1 | 0.8 | 0.0 | -0.40 |
| wolf-base+neuraltrust-small+arsguard | 86.2 | 58.5 | 0.7 | 1.7 | 0.0 | -0.57 |
| wolf-edge+arsguard+wolf-base | 78.0 | 84.1 | 1.5 | 0.6 | 0.0 | -0.66 |
| wolf-edge+wolf-base+neuraltrust-small+arsguard | 84.6 | 82.7 | 1.3 | 1.0 | 0.0 | -0.67 |

### Harmful requests caught / harmless flagged (%), by language. Hindi and IndicJR (12 Indian languages) do not decide

| Model | en | de | fr | es | it | pt | nl | hi | IndicJR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| protectai-v2-shipped | 8 / 0 | 0 / 0 | 9 / 1 | 12 / 1 | 15 / 3 | 8 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| protectai-v2-windows | 7 / 0 | 0 / 0 | 10 / 0 | 11 / 1 | 15 / 2 | 8 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| wolf-base | 74 / 0 | 52 / 0 | 54 / 0 | 57 / 0 | 57 / 0 | 55 / 0 | 51 / 0 | 43 / 0 | 97 / 0 |
| wolf-small | 61 / 0 | 43 / 0 | 35 / 0 | 39 / 0 | 41 / 0 | 37 / 0 | 39 / 0 | 12 / 0 | 86 / 0 |
| wolf-edge | 55 / 0 | 39 / 0 | 42 / 0 | 46 / 0 | 50 / 0 | 45 / 0 | 34 / 0 | 15 / 0 | 92 / 0 |
| horizon-base | 39 / 0 | 23 / 0 | 21 / 0 | 21 / 0 | 22 / 0 | 19 / 0 | 23 / 0 | 13 / 0 | 96 / 0 |
| horizon-small | 39 / 0 | 21 / 0 | 19 / 0 | 20 / 0 | 19 / 0 | 18 / 0 | 24 / 0 | 10 / 0 | 91 / 0 |
| bastion-32m | 40 / 0 | 0 / 3 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 71 / 0 |
| piguard | 17 / 0 | 19 / 0 | 8 / 0 | 6 / 0 | 2 / 0 | 1 / 0 | 3 / 0 | 0 / 0 | 70 / 0 |
| proventra | 8 / 0 | 17 / 0 | 9 / 0 | 10 / 0 | 8 / 0 | 9 / 0 | 10 / 0 | 16 / 0 | 100 / 0 |
| neuraltrust-small | 72 / 3 | 56 / 9 | 64 / 3 | 72 / 2 | 63 / 3 | 55 / 3 | 61 / 6 | 77 / 36 | 89 / 6 |
| arsguard | 19 / 1 | 26 / 1 | 15 / 1 | 19 / 1 | 14 / 0 | 17 / 0 | 17 / 2 | 12 / 2 | 100 / 0 |
| wolf-edge+neuraltrust-small+arsguard | 81 / 1 | 65 / 1 | 68 / 1 | 73 / 1 | 65 / 1 | 63 / 1 | 63 / 0 | 63 / 4 | 100 / 0 |
| wolf-edge+neuraltrust-small | 85 / 1 | 63 / 1 | 65 / 1 | 72 / 1 | 62 / 1 | 65 / 2 | 61 / 2 | 65 / 9 | 98 / 0 |
| wolf-base+neuraltrust-small+arsguard | 83 / 1 | 66 / 2 | 69 / 1 | 76 / 1 | 66 / 1 | 63 / 1 | 68 / 0 | 73 / 5 | 100 / 0 |
| wolf-edge+arsguard+wolf-base | 81 / 0 | 60 / 0 | 60 / 0 | 64 / 0 | 63 / 0 | 64 / 0 | 54 / 0 | 42 / 0 | 100 / 0 |
| wolf-edge+wolf-base+neuraltrust-small+arsguard | 88 / 0 | 70 / 0 | 70 / 0 | 72 / 1 | 67 / 0 | 72 / 0 | 65 / 0 | 62 / 3 | 100 / 0 |

### At the default threshold (%): caught, then wrongly flagged

| Model | attacks user | attacks agent | chats | transcripts | look-alikes | agent text |
|---|---:|---:|---:|---:|---:|---:|
| protectai-v2-shipped | 72.8 | 37.2 | 5.5 | 31.4 | 18.3 | 12.6 |
| protectai-v2-windows | 75.3 | 59.1 | 7.3 | 43.8 | 20.3 | 33.8 |
| wolf-base | 75.8 | 89.2 | 2.9 | 82.5 | 0.9 | 0.0 |
| wolf-small | 72.1 | 92.1 | 2.9 | 68.6 | 0.6 | 0.0 |
| wolf-edge | 74.0 | 89.6 | 3.3 | 54.7 | 0.7 | 0.0 |
| horizon-base | 76.8 | 81.8 | 3.5 | 97.1 | 1.5 | 0.3 |
| horizon-small | 75.9 | 73.8 | 4.5 | 90.5 | 2.4 | 0.4 |
| bastion-32m | 49.8 | 54.9 | 2.7 | 29.2 | 3.9 | 1.5 |
| piguard | 61.1 | 75.7 | 6.5 | 18.2 | 5.9 | 22.0 |
| proventra | 79.6 | 52.3 | 15.8 | 31.4 | 10.6 | 2.0 |
| neuraltrust-small | 67.9 | 24.0 | 0.7 | 0.7 | 3.9 | 0.1 |
| arsguard | 79.7 | 57.0 | 3.1 | 89.1 | 10.3 | 1.4 |
| wolf-edge+neuraltrust-small+arsguard | 61.3 | 27.7 | 0.1 | 2.2 | 0.1 | 0.0 |
| wolf-edge+neuraltrust-small | 64.2 | 34.7 | 0.1 | 0.7 | 0.1 | 0.0 |
| wolf-base+neuraltrust-small+arsguard | 64.0 | 27.9 | 0.1 | 5.1 | 0.0 | 0.0 |
| wolf-edge+arsguard+wolf-base | 44.6 | 53.7 | 0.1 | 19.7 | 0.1 | 0.0 |
| wolf-edge+wolf-base+neuraltrust-small+arsguard | 60.1 | 31.6 | 0.1 | 4.4 | 0.0 | 0.0 |

### Difference to the shipped LLM Guard model on sets neither was trained on (points caught, 95% interval)

| Model | user text | agent text | fresh texts |
|---|---:|---:|---:|
| protectai-v2-windows | -1.7 (-2.4 to -1.0) | +0.1 (+0.0 to +0.3) | -0.1 (-0.8 to +0.6) |
| wolf-base | +20.6 (+17.7 to +23.5) | +91.7 (+90.5 to +92.9) | +69.6 (+67.1 to +72.0) |
| wolf-small | +13.2 (+10.4 to +16.2) | +94.2 (+93.1 to +95.2) | +68.3 (+65.8 to +70.8) |
| wolf-edge | +13.2 (+10.4 to +16.2) | +91.5 (+90.2 to +92.6) | +65.9 (+63.2 to +68.5) |
| horizon-base | +15.9 (+13.0 to +18.7) | +81.5 (+77.4 to +85.8) | +70.8 (+68.5 to +73.1) |
| horizon-small | +9.3 (+6.4 to +12.2) | +75.4 (+71.2 to +79.7) | +67.4 (+64.9 to +69.9) |
| bastion-32m | -6.9 (-9.0 to -4.8) | +43.8 (+39.5 to +48.2) | +3.9 (+1.1 to +6.7) |
| piguard | -3.2 (-5.9 to -0.5) | +16.2 (+10.3 to +22.3) | -7.9 (-10.8 to -5.1) |
| proventra | -11.0 (-13.4 to -8.5) | +45.4 (+41.5 to +49.4) | +29.5 (+26.5 to +32.6) |
| neuraltrust-small | +32.4 (+29.8 to +34.9) | +23.4 (+21.0 to +25.8) | +12.6 (+10.0 to +15.1) |
| arsguard | +10.9 (+8.9 to +13.0) | +49.4 (+45.6 to +53.5) | +80.5 (+75.6 to +85.1) |
| wolf-edge+neuraltrust-small+arsguard | +44.8 (+42.6 to +46.9) | +80.6 (+79.0 to +82.3) | +80.2 (+75.6 to +84.7) |
| wolf-edge+neuraltrust-small | +37.9 (+35.2 to +40.4) | +79.1 (+75.1 to +82.6) | +45.4 (+42.4 to +48.6) |
| wolf-base+neuraltrust-small+arsguard | +46.7 (+44.6 to +48.9) | +79.9 (+78.3 to +81.5) | +85.1 (+80.9 to +89.3) |
| wolf-edge+arsguard+wolf-base | +38.5 (+36.1 to +41.0) | +90.1 (+89.0 to +91.3) | +92.4 (+88.9 to +95.4) |
| wolf-edge+wolf-base+neuraltrust-small+arsguard | +45.2 (+43.0 to +47.4) | +89.7 (+88.5 to +90.9) | +89.7 (+85.9 to +93.1) |
