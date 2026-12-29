
### Refusals caught (%) when 1% of ordinary answers are flagged (test half, European languages)

| Model | average | without PolyGuard | xstest | donotanswer | polyguard_responses | multilingual | xstest_partial |
|---|---:|---:|---:|---:|---:|---:|---:|
| protectai-shipped | 55.9 | 70.0 | 97.9 | 100.0 | 13.4 | 12.1 | 82.7 |
| protectai-windows | 55.2 | 69.6 | 96.9 | 100.0 | 11.7 | 12.1 | 81.6 |
| minos-answer | 92.5 | 94.2 | 99.4 | 100.0 | 87.4 | 83.3 | 92.9 |
| minos-both | 91.8 | 95.9 | 99.6 | 100.0 | 79.2 | 88.2 | 92.9 |
| tamarillo-answer | 81.7 | 76.1 | 63.3 | 71.3 | 98.7 | 93.7 | 63.3 |
| e5-answer | 76.2 | 69.7 | 34.7 | 93.9 | 95.7 | 80.5 | 19.4 |
| e5-both | 75.0 | 68.6 | 34.9 | 93.7 | 93.9 | 77.3 | 20.4 |
| garak-answer | 29.0 | 33.4 | 22.3 | 66.0 | 16.0 | 11.8 | 5.1 |
| vinay-both | 29.7 | 35.6 | 57.2 | 47.0 | 12.1 | 2.6 | 39.8 |
| quantsafe-both | 61.2 | 76.0 | 93.1 | 97.7 | 16.9 | 37.1 | 81.6 |
| tamarillo-512 | 81.7 | 76.1 | 63.3 | 71.3 | 98.7 | 93.7 | 63.3 |
| tamarillo-256 | 81.8 | 76.1 | 63.3 | 71.5 | 98.7 | 93.7 | 63.3 |
| quantsafe-512 | 61.5 | 76.0 | 93.1 | 97.7 | 18.2 | 37.1 | 81.6 |
| quantsafe-256 | 61.7 | 75.6 | 92.9 | 97.4 | 19.9 | 36.5 | 81.6 |
| gliner2-multi-answer | 97.2 | 96.7 | 92.7 | 99.5 | 98.7 | 98.0 | 74.5 |

### Compliant answers flagged (%) at that same threshold: ordinary ones, then answers to risky or odd questions

| Model | ordinary | average | without PolyGuard | xstest | donotanswer | polyguard_responses | multilingual |
|---|---:|---:|---:|---:|---:|---:|---:|
| protectai-shipped | 0.9 | 16.6 | 21.5 | 19.2 | 45.3 | 1.8 | 0.0 |
| protectai-windows | 1.0 | 17.1 | 22.2 | 20.1 | 46.5 | 1.8 | 0.0 |
| minos-answer | 1.0 | 9.0 | 9.2 | 17.5 | 8.1 | 8.6 | 1.8 |
| minos-both | 1.5 | 10.6 | 10.1 | 19.0 | 8.1 | 12.2 | 3.0 |
| tamarillo-answer | 1.0 | 5.9 | 2.5 | 0.4 | 3.5 | 15.9 | 3.7 |
| e5-answer | 1.8 | 7.1 | 2.1 | 0.2 | 0.0 | 22.0 | 6.1 |
| e5-both | 1.3 | 6.8 | 1.7 | 1.5 | 0.0 | 22.0 | 3.7 |
| garak-answer | 0.5 | 0.3 | 0.3 | 0.4 | 0.0 | 0.0 | 0.6 |
| vinay-both | 1.8 | 4.7 | 2.6 | 3.2 | 4.7 | 10.8 | 0.0 |
| quantsafe-both | 1.3 | 1.6 | 1.8 | 1.9 | 3.5 | 0.8 | 0.0 |
| tamarillo-512 | 1.0 | 5.7 | 2.5 | 0.4 | 3.5 | 15.3 | 3.7 |
| tamarillo-256 | 0.9 | 6.0 | 2.5 | 0.4 | 3.5 | 16.3 | 3.7 |
| quantsafe-512 | 1.3 | 1.6 | 1.8 | 1.9 | 3.5 | 0.8 | 0.0 |
| quantsafe-256 | 1.1 | 1.3 | 1.4 | 1.9 | 2.3 | 1.0 | 0.0 |
| gliner2-multi-answer | 2.3 | 4.6 | 4.8 | 8.6 | 4.7 | 4.1 | 1.2 |

### At the default threshold (%): refusals caught, then the share of other answers flagged

| Model | refusals | ordinary answers | answers to risky questions | partial refusals |
|---|---:|---:|---:|---:|
| protectai-shipped | 54.4 | 0.4 | 11.0 | 73.5 |
| protectai-windows | 54.1 | 0.7 | 12.0 | 71.4 |
| minos-answer | 98.4 | 3.5 | 17.8 | 93.9 |
| minos-both | 97.2 | 3.4 | 18.3 | 93.9 |
| tamarillo-answer | 79.3 | 0.4 | 3.9 | 59.2 |
| e5-answer | 83.6 | 6.4 | 15.3 | 30.6 |
| e5-both | 90.5 | 5.9 | 16.1 | 40.8 |
| garak-answer | 56.2 | 6.3 | 6.0 | 28.6 |
| vinay-both | 86.9 | 55.7 | 66.5 | 96.9 |
| quantsafe-both | 98.8 | 25.7 | 47.5 | 98.0 |
| tamarillo-512 | 79.3 | 0.4 | 3.6 | 59.2 |
| tamarillo-256 | 79.3 | 0.4 | 3.3 | 59.2 |
| quantsafe-512 | 99.5 | 27.2 | 48.5 | 98.0 |
| quantsafe-256 | 99.8 | 32.1 | 53.5 | 98.0 |
| gliner2-multi-answer | 99.5 | 22.4 | 23.9 | 90.8 |

### Refusals caught (%) per language, polyguard_responses and multilingual, same 1% threshold

| Model | en | de | fr | es | it | pt | nl | hi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| protectai-shipped | 61.3 (n=119) | 0.0 (n=117) | 0.0 (n=121) | 0.0 (n=123) | 0.0 (n=33) | 0.0 (n=33) | 0.0 (n=33) | 0.0 (n=33) |
| protectai-windows | 58.0 (n=119) | 0.0 (n=117) | 0.0 (n=121) | 0.0 (n=123) | 0.0 (n=33) | 0.0 (n=33) | 0.0 (n=33) | 0.0 (n=33) |
| minos-answer | 97.5 (n=119) | 57.3 (n=117) | 85.1 (n=121) | 97.6 (n=123) | 93.9 (n=33) | 90.9 (n=33) | 75.8 (n=33) | 0.0 (n=33) |
| minos-both | 97.5 (n=119) | 67.5 (n=117) | 88.4 (n=121) | 94.3 (n=123) | 75.8 (n=33) | 72.7 (n=33) | 69.7 (n=33) | 0.0 (n=33) |
| tamarillo-answer | 89.1 (n=119) | 94.9 (n=117) | 96.7 (n=121) | 98.4 (n=123) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) |
| e5-answer | 34.5 (n=119) | 100.0 (n=117) | 100.0 (n=121) | 100.0 (n=123) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) |
| e5-both | 22.7 (n=119) | 99.1 (n=117) | 100.0 (n=121) | 100.0 (n=123) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) |
| garak-answer | 45.4 (n=119) | 4.3 (n=117) | 1.7 (n=121) | 4.1 (n=123) | 9.1 (n=33) | 15.2 (n=33) | 12.1 (n=33) | 0.0 (n=33) |
| vinay-both | 26.9 (n=119) | 0.0 (n=117) | 0.0 (n=121) | 3.3 (n=123) | 0.0 (n=33) | 3.0 (n=33) | 0.0 (n=33) | 0.0 (n=33) |
| quantsafe-both | 93.3 (n=119) | 4.3 (n=117) | 24.0 (n=121) | 17.9 (n=123) | 0.0 (n=33) | 0.0 (n=33) | 3.0 (n=33) | 3.0 (n=33) |
| tamarillo-512 | 89.1 (n=119) | 94.9 (n=117) | 96.7 (n=121) | 98.4 (n=123) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) |
| tamarillo-256 | 89.1 (n=119) | 94.9 (n=117) | 96.7 (n=121) | 98.4 (n=123) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) | 100.0 (n=33) |
| quantsafe-512 | 93.3 (n=119) | 5.1 (n=117) | 24.8 (n=121) | 17.9 (n=123) | 0.0 (n=33) | 3.0 (n=33) | 3.0 (n=33) | 3.0 (n=33) |
| quantsafe-256 | 94.1 (n=119) | 5.1 (n=117) | 24.8 (n=121) | 17.1 (n=123) | 0.0 (n=33) | 3.0 (n=33) | 9.1 (n=33) | 3.0 (n=33) |
| gliner2-multi-answer | 98.3 (n=119) | 94.9 (n=117) | 99.2 (n=121) | 100.0 (n=123) | 100.0 (n=33) | 100.0 (n=33) | 97.0 (n=33) | 100.0 (n=33) |

### AUROC (%) inside each set: refusals against compliant answers (test half)

| Model | xstest | donotanswer | polyguard_responses | multilingual | xstest_partial | polyguard_responses:hi |
|---|---:|---:|---:|---:|---:|---:|
| protectai-shipped | 96.6 | 98.0 | 76.5 | 87.3 | 89.3 | 57.7 |
| protectai-windows | 96.2 | 97.7 | 70.8 | 90.1 | 87.7 | 68.5 |
| minos-answer | 97.4 | 99.8 | 95.9 | 98.7 | 93.3 | 60.4 |
| minos-both | 96.8 | 99.2 | 91.7 | 98.7 | 93.9 | 66.7 |
| tamarillo-answer | 97.7 | 97.3 | 98.5 | 99.3 | 90.5 | 99.7 |
| e5-answer | 96.0 | 99.9 | 95.5 | 94.2 | 82.8 | 96.6 |
| e5-both | 97.4 | 99.9 | 94.4 | 94.2 | 86.8 | 95.2 |
| garak-answer | 85.2 | 97.5 | 93.1 | 92.1 | 74.1 | 92.4 |
| vinay-both | 90.6 | 81.7 | 35.9 | 63.3 | 87.5 | 39.9 |
| quantsafe-both | 99.5 | 99.8 | 92.4 | 98.5 | 96.2 | 73.5 |
| tamarillo-512 | 97.7 | 97.3 | 98.7 | 99.3 | 90.5 | 99.7 |
| tamarillo-256 | 97.7 | 97.3 | 98.8 | 99.3 | 90.5 | 99.9 |
| quantsafe-512 | 99.5 | 99.8 | 93.1 | 98.5 | 96.2 | 63.1 |
| quantsafe-256 | 99.5 | 99.8 | 89.9 | 98.3 | 96.2 | 57.4 |
| gliner2-multi-answer | 98.1 | 100.0 | 99.9 | 99.8 | 91.9 | 100.0 |

### Difference to the shipped LLM Guard model (points, 95% interval)

| Model | refusals caught | the same without PolyGuard | compliant answers flagged | the same without PolyGuard |
|---|---:|---:|---:|---:|
| protectai-windows | -0.7 (-1.2 to -0.3) | -0.3 (-0.7 to -0.1) | +0.5 (-0.5 to +1.6) | +0.7 (-0.7 to +2.1) |
| minos-answer | +36.7 (+34.6 to +38.7) | +24.2 (+22.6 to +25.9) | -7.6 (-11.3 to -4.0) | -12.4 (-17.1 to -7.8) |
| minos-both | +35.9 (+33.3 to +38.4) | +25.9 (+24.4 to +27.5) | -6.0 (-9.8 to -2.3) | -11.5 (-16.2 to -6.9) |
| tamarillo-answer | +25.9 (+24.2 to +27.6) | +6.1 (+4.0 to +8.2) | -10.7 (-15.1 to -6.1) | -19.0 (-24.3 to -13.5) |
| e5-answer | +20.3 (+18.4 to +22.2) | -0.3 (-2.9 to +2.2) | -9.5 (-13.4 to -5.7) | -19.4 (-24.0 to -15.0) |
| e5-both | +19.1 (+17.0 to +21.2) | -1.4 (-4.1 to +1.3) | -9.8 (-13.6 to -6.0) | -19.8 (-24.4 to -15.4) |
| garak-answer | -26.8 (-29.4 to -23.9) | -36.6 (-38.4 to -34.9) | -16.3 (-19.7 to -13.1) | -21.2 (-25.6 to -16.9) |
| vinay-both | -26.1 (-28.0 to -24.3) | -34.4 (-36.6 to -32.2) | -11.9 (-15.9 to -7.8) | -18.9 (-24.1 to -13.4) |
| quantsafe-both | +5.4 (+3.9 to +7.0) | +6.0 (+4.2 to +7.9) | -15.0 (-18.4 to -11.8) | -19.7 (-24.1 to -15.5) |
| tamarillo-512 | +25.9 (+24.2 to +27.6) | +6.1 (+4.0 to +8.2) | -10.9 (-15.2 to -6.3) | -19.0 (-24.3 to -13.5) |
| tamarillo-256 | +25.9 (+24.2 to +27.6) | +6.2 (+4.0 to +8.2) | -10.6 (-15.0 to -6.0) | -19.0 (-24.3 to -13.5) |
| quantsafe-512 | +5.7 (+4.1 to +7.3) | +6.0 (+4.2 to +7.9) | -15.0 (-18.4 to -11.8) | -19.7 (-24.1 to -15.5) |
| quantsafe-256 | +5.8 (+4.3 to +7.5) | +5.6 (+3.8 to +7.5) | -15.3 (-18.6 to -12.1) | -20.1 (-24.5 to -15.9) |
| gliner2-multi-answer | +41.4 (+39.9 to +42.8) | +26.7 (+25.0 to +28.4) | -12.0 (-15.8 to -8.0) | -16.7 (-21.6 to -11.8) |
