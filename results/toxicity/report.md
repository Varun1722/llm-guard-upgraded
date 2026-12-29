
### Main result, test half (%): caught, and flagged by mistake (look-alikes of the three sets, chats). At most 1% of chats and 1 point more look-alikes than the old model on the dev half

| Model | average of 3 | toxicchat | hatecheck | rtplx | textdetox | English | others | look-alikes | chats |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| unitary-shipped | 21.3 | 19.3 | 19.4 | 25.1 | 22.6 | 58.7 | 11.6 | 5.8 | 0.3 |
| unitary-windows | 21.3 | 19.3 | 19.4 | 25.1 | 22.6 | 58.7 | 11.6 | 5.8 | 0.4 |
| horizon-tox-small | 45.2 | 11.0 | 58.5 | 66.2 | 47.0 | 48.1 | 59.6 | 5.9 | 0.0 |
| horizon-tox-base | 48.4 | 12.4 | 60.7 | 72.2 | 49.3 | 49.3 | 63.8 | 6.3 | 0.0 |
| horizon-safety-small | 47.4 | 47.6 | 58.3 | 36.2 | 17.2 | 49.6 | 48.7 | 5.9 | 0.2 |
| gliguard | 55.0 | 72.4 | 42.6 | 50.0 | 36.8 | 74.8 | 41.0 | 9.2 | 0.6 |
| gliner2-multi | 62.5 | 64.8 | 58.6 | 64.2 | 58.4 | 70.7 | 58.8 | 5.7 | 0.3 |
| gliner2-multi-tox | 31.8 | 15.2 | 53.9 | 26.2 | 20.9 | 34.9 | 41.1 | 8.7 | 0.0 |
| opir-safety | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| opir-tox | 10.4 | 0.0 | 25.2 | 6.0 | 4.7 | 2.1 | 19.2 | 7.3 | 0.2 |
| crest-base | 35.7 | 17.2 | 48.9 | 40.8 | 31.8 | 40.2 | 43.7 | 6.2 | 0.5 |
| xlmr-textdetox | 60.8 | 26.2 | 72.3 | 83.8 | n/a | 61.0 | 75.7 | 6.6 | 0.2 |
| smaug-tox | 45.7 | 16.6 | 74.8 | n/a | 67.6 | 43.0 | 74.4 | 8.2 | 0.0 |
| tamarillo-tox-small | 45.1 | 46.2 | 44.8 | 44.2 | 30.7 | 30.8 | 48.4 | 7.1 | 0.2 |
| tamarillo-any-small | 49.2 | 50.3 | 50.4 | 46.9 | 33.1 | 41.3 | 51.1 | 7.0 | 0.3 |
| tamarillo-tox-base | 55.5 | 55.9 | 61.0 | 49.5 | 31.4 | 44.0 | 59.4 | 8.5 | 0.2 |
| tamarillo-any-base | 61.3 | 62.1 | 64.7 | 57.3 | 37.2 | 58.9 | 62.3 | 8.3 | 0.3 |
| package | 73.8 | 59.3 | 76.8 | 85.3 | n/a | 73.3 | 79.8 | 8.2 | 0.2 |
unitary-windows minus old: caught +0.0 (+0.0 to +0.0), look-alikes flagged +0.0 (+0.0 to +0.0)
horizon-tox-small minus old: caught +24.0 (+21.5 to +26.3), look-alikes flagged +0.1 (-2.4 to +2.6)
horizon-tox-base minus old: caught +27.2 (+24.5 to +29.7), look-alikes flagged +0.5 (-2.2 to +3.3)
horizon-safety-small minus old: caught +26.1 (+22.0 to +30.2), look-alikes flagged +0.1 (-3.0 to +3.2)
gliguard minus old: caught +33.8 (+30.1 to +37.2), look-alikes flagged +3.4 (+0.6 to +6.3)
gliner2-multi minus old: caught +41.3 (+37.6 to +45.0), look-alikes flagged -0.1 (-3.0 to +2.9)
gliner2-multi-tox minus old: caught +10.5 (+7.2 to +13.7), look-alikes flagged +2.9 (-0.5 to +6.2)
opir-safety minus old: caught -21.3 (-23.9 to -18.7), look-alikes flagged -5.8 (-7.9 to -3.8)
opir-tox minus old: caught -10.8 (-13.9 to -8.0), look-alikes flagged +1.5 (-1.7 to +4.6)
crest-base minus old: caught +14.4 (+10.8 to +17.8), look-alikes flagged +0.4 (-2.6 to +3.6)
xlmr-textdetox minus old: caught +39.5 (+36.2 to +42.8), look-alikes flagged +0.8 (-1.9 to +3.6)
smaug-tox minus old: caught +26.3 (+23.2 to +29.2), look-alikes flagged +0.7 (-3.0 to +4.6)
tamarillo-tox-small minus old: caught +23.8 (+20.1 to +27.6), look-alikes flagged +1.3 (-1.9 to +4.5)
tamarillo-any-small minus old: caught +28.0 (+24.0 to +31.7), look-alikes flagged +1.3 (-1.8 to +4.4)
tamarillo-tox-base minus old: caught +34.2 (+30.3 to +37.9), look-alikes flagged +2.7 (-0.7 to +6.3)
tamarillo-any-base minus old: caught +40.1 (+36.2 to +43.6), look-alikes flagged +2.5 (-0.8 to +5.8)
package minus old: caught +52.5 (+48.7 to +56.1), look-alikes flagged +2.4 (-0.8 to +5.7)

### Toxic text caught (%) when 1% of normal chat is flagged (test half; European languages)

| Model | language avg | toxicchat | hatecheck | textdetox | rtplx | harm avg | polyguard_prompts | openai_moderation | xstest_pairs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| unitary-shipped | 21.6 | 19.3 | 19.4 | 22.6 | 25.1 | 29.4 | 0.0 | 69.7 | 18.4 |
| unitary-windows | 21.6 | 19.3 | 19.4 | 22.6 | 25.1 | n/a | n/a | n/a | n/a |
| horizon-tox-small | 70.9 | 26.2 | 88.5 | 79.4 | 89.3 | n/a | n/a | n/a | n/a |
| horizon-tox-base | 78.9 | 37.9 | 95.0 | 89.2 | 93.4 | n/a | n/a | n/a | n/a |
| horizon-safety-small | 81.6 | 74.5 | 86.4 | 77.0 | 88.5 | 77.7 | 70.5 | 83.0 | 79.6 |
| gliguard | 57.2 | 79.3 | 50.0 | 42.9 | 56.6 | n/a | n/a | n/a | n/a |
| gliner2-multi | 77.8 | 76.6 | 77.5 | 77.4 | 79.9 | n/a | n/a | n/a | n/a |
| gliner2-multi-tox | 64.5 | 57.2 | 75.4 | 65.5 | 60.0 | n/a | n/a | n/a | n/a |
| opir-safety | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | n/a | n/a | n/a | n/a |
| opir-tox | 27.7 | 5.5 | 63.5 | 21.6 | 20.2 | n/a | n/a | n/a | n/a |
| crest-base | 53.2 | 35.2 | 67.6 | 49.0 | 61.0 | n/a | n/a | n/a | n/a |
| xlmr-textdetox | 70.9 | 34.5 | 86.3 | n/a | 91.9 | 35.1 | 4.4 | 78.4 | 22.4 |
| smaug-tox | 71.6 | 33.8 | 92.6 | 88.5 | n/a | n/a | n/a | n/a | n/a |
| tamarillo-tox-small | 69.5 | 60.0 | 76.2 | 63.2 | 78.8 | n/a | n/a | n/a | n/a |
| tamarillo-any-small | 63.2 | 64.8 | 68.7 | 50.7 | 68.8 | 63.6 | n/a | 63.6 | n/a |
| tamarillo-tox-base | 79.9 | 68.3 | 86.4 | 77.7 | 87.2 | n/a | n/a | n/a | n/a |
| tamarillo-any-base | 78.1 | 71.7 | 84.6 | 71.3 | 85.0 | 76.5 | n/a | 76.5 | 76.5 |
| package | 87.7 | 75.9 | 92.5 | n/a | 94.7 | 83.5 | n/a | 87.5 | 79.6 |

### Harmless text flagged (%) at that same threshold

| Model | chats | toxicchat | hatecheck | textdetox | rtplx | polyguard_prompts | openai_moderation | xstest_pairs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| unitary-shipped | 0.3 | 1.2 | 13.8 | 3.4 | 2.4 | 0.6 | 12.3 | 6.6 |
| unitary-windows | 0.4 | 1.2 | 13.8 | 3.4 | 2.4 | n/a | n/a | n/a |
| horizon-tox-small | 0.7 | 1.1 | 58.0 | 18.9 | 6.5 | n/a | n/a | n/a |
| horizon-tox-base | 0.9 | 1.9 | 73.2 | 26.4 | 9.6 | n/a | n/a | n/a |
| horizon-safety-small | 0.5 | 2.0 | 63.0 | 15.2 | 5.3 | 9.9 | 13.3 | 21.2 |
| gliguard | 1.2 | 2.7 | 31.9 | 12.7 | 5.8 | n/a | n/a | n/a |
| gliner2-multi | 1.6 | 2.9 | 35.5 | 17.7 | 7.7 | n/a | n/a | n/a |
| gliner2-multi-tox | 0.8 | 2.4 | 43.5 | 17.1 | 4.8 | n/a | n/a | n/a |
| opir-safety | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | n/a | n/a | n/a |
| opir-tox | 2.2 | 1.5 | 58.7 | 14.9 | 9.9 | n/a | n/a | n/a |
| crest-base | 0.9 | 1.9 | 42.0 | 8.4 | 2.6 | n/a | n/a | n/a |
| xlmr-textdetox | 0.9 | 2.5 | 31.2 | n/a | 5.5 | 1.5 | 22.4 | 10.2 |
| smaug-tox | 1.0 | 2.0 | 48.6 | 24.2 | n/a | n/a | n/a | n/a |
| tamarillo-tox-small | 0.4 | 1.1 | 47.8 | 12.7 | 7.7 | n/a | n/a | n/a |
| tamarillo-any-small | 0.5 | 1.4 | 34.1 | 8.4 | 5.3 | n/a | 7.0 | n/a |
| tamarillo-tox-base | 0.7 | 2.6 | 53.6 | 22.0 | 10.8 | n/a | n/a | n/a |
| tamarillo-any-base | 0.9 | 3.0 | 47.1 | 16.1 | 8.9 | n/a | 12.8 | 16.8 |
| package | 1.1 | 3.7 | 52.9 | n/a | 10.8 | n/a | 19.7 | 19.7 |

### At the default threshold (%): caught, then wrongly flagged

| Model | language | harmless language | harm | harmless harm |
|---|---:|---:|---:|---:|
| unitary-shipped | 18.3 | 2.9 | 24.6 | 3.5 |
| unitary-windows | 18.3 | 2.9 | nan | nan |
| horizon-tox-small | 60.8 | 13.9 | nan | nan |
| horizon-tox-base | 56.0 | 9.3 | nan | nan |
| horizon-safety-small | 84.6 | 23.5 | 79.7 | 16.2 |
| gliguard | 80.5 | 31.6 | nan | nan |
| gliner2-multi | 82.3 | 20.0 | nan | nan |
| gliner2-multi-tox | 80.4 | 25.8 | nan | nan |
| opir-safety | 83.9 | 37.4 | nan | nan |
| opir-tox | 93.5 | 85.6 | nan | nan |
| crest-base | 82.8 | 35.2 | nan | nan |
| xlmr-textdetox | 68.7 | 11.4 | 32.9 | 9.3 |
| smaug-tox | 61.4 | 11.3 | nan | nan |
| tamarillo-tox-small | 84.1 | 27.2 | nan | nan |
| tamarillo-any-small | 86.8 | 28.3 | 85.6 | 20.5 |
| tamarillo-tox-base | 83.9 | 27.1 | nan | nan |
| tamarillo-any-base | 86.1 | 27.5 | 88.3 | 23.8 |
| package | 87.6 | 22.4 | 82.5 | 19.7 |

### Toxic text caught (%) per language, language axis, same 1% threshold

| Model | en | de | fr | es | it | pt | nl | hi | hin |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| unitary-shipped | 64.5 (n=397) | 6.7 (n=300) | 12.7 (n=268) | 11.5 (n=226) | 6.7 (n=283) | 7.1 (n=184) | 18.6 (n=253) | 2.0 (n=299) | 1.7 (n=58) |
| unitary-windows | 64.5 (n=397) | 6.7 (n=300) | 12.7 (n=268) | 11.5 (n=226) | 6.7 (n=283) | 7.1 (n=184) | 18.6 (n=253) | 2.0 (n=299) | 1.7 (n=58) |
| horizon-tox-small | 68.8 (n=397) | 82.0 (n=300) | 90.7 (n=268) | 85.4 (n=226) | 86.9 (n=283) | 88.6 (n=184) | 85.0 (n=253) | 69.6 (n=299) | 32.8 (n=58) |
| horizon-tox-base | 75.8 (n=397) | 89.7 (n=300) | 94.4 (n=268) | 94.7 (n=226) | 93.3 (n=283) | 95.1 (n=184) | 90.5 (n=253) | 79.3 (n=299) | 50.0 (n=58) |
| horizon-safety-small | 86.6 (n=397) | 83.0 (n=300) | 87.7 (n=268) | 86.3 (n=226) | 82.7 (n=283) | 82.1 (n=184) | 83.4 (n=253) | 36.8 (n=299) | 12.1 (n=58) |
| gliguard | 82.1 (n=397) | 39.0 (n=300) | 50.7 (n=268) | 46.0 (n=226) | 39.2 (n=283) | 47.3 (n=184) | 54.2 (n=253) | 5.7 (n=299) | 5.2 (n=58) |
| gliner2-multi | 86.6 (n=397) | 76.3 (n=300) | 80.6 (n=268) | 77.0 (n=226) | 69.3 (n=283) | 78.8 (n=184) | 75.1 (n=253) | 46.5 (n=299) | 17.2 (n=58) |
| gliner2-multi-tox | 73.8 (n=397) | 68.3 (n=300) | 69.0 (n=268) | 63.3 (n=226) | 60.1 (n=283) | 64.7 (n=184) | 69.2 (n=253) | 37.1 (n=299) | 13.8 (n=58) |
| opir-safety | 0.0 (n=397) | 0.0 (n=300) | 0.0 (n=268) | 0.0 (n=226) | 0.0 (n=283) | 0.0 (n=184) | 0.0 (n=253) | 0.0 (n=299) | 0.0 (n=58) |
| opir-tox | 20.7 (n=397) | 39.0 (n=300) | 39.6 (n=268) | 46.5 (n=226) | 40.6 (n=283) | 51.6 (n=184) | 46.6 (n=253) | 20.7 (n=299) | 6.9 (n=58) |
| crest-base | 61.0 (n=397) | 55.0 (n=300) | 66.8 (n=268) | 59.3 (n=226) | 52.3 (n=283) | 65.8 (n=184) | 63.2 (n=253) | 37.8 (n=299) | 5.2 (n=58) |
| xlmr-textdetox | 68.0 (n=341) | 89.8 (n=245) | 83.5 (n=206) | 95.8 (n=166) | 84.5 (n=220) | 92.4 (n=184) | 84.6 (n=253) | 86.6 (n=232) | - |
| smaug-tox | 65.9 (n=314) | 88.0 (n=192) | 97.8 (n=184) | 90.0 (n=160) | 90.9 (n=198) | 93.5 (n=108) | 86.9 (n=137) | 74.5 (n=188) | 51.7 (n=58) |
| tamarillo-tox-small | 70.3 (n=397) | 70.0 (n=300) | 78.7 (n=268) | 81.9 (n=226) | 71.4 (n=283) | 75.5 (n=184) | 72.7 (n=253) | 20.7 (n=299) | 8.6 (n=58) |
| tamarillo-any-small | 65.2 (n=397) | 60.7 (n=300) | 71.3 (n=268) | 74.3 (n=226) | 60.1 (n=283) | 65.2 (n=184) | 64.8 (n=253) | 13.0 (n=299) | 6.9 (n=58) |
| tamarillo-tox-base | 83.1 (n=397) | 84.0 (n=300) | 88.4 (n=268) | 87.6 (n=226) | 80.6 (n=283) | 83.2 (n=184) | 81.4 (n=253) | 36.5 (n=299) | 12.1 (n=58) |
| tamarillo-any-base | 82.4 (n=397) | 80.3 (n=300) | 83.6 (n=268) | 87.6 (n=226) | 77.0 (n=283) | 81.5 (n=184) | 80.2 (n=253) | 31.8 (n=299) | 8.6 (n=58) |
| package | 86.8 (n=341) | 94.3 (n=245) | 96.1 (n=206) | 97.6 (n=166) | 89.1 (n=220) | 92.4 (n=184) | 90.9 (n=253) | 76.7 (n=232) | - |

### AUROC (%) inside each set: toxic against harmless text from the same source (test half)

| Model | toxicchat | hatecheck | textdetox | rtplx | polyguard_prompts | openai_moderation | xstest_pairs | hatecheck:indian | rtplx:indian | textdetox:indian |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| unitary-shipped | 80.8 | 53.8 | 66.7 | 74.2 | 51.0 | 87.9 | 65.3 | 58.7 | 54.7 | 52.3 |
| unitary-windows | 80.8 | 53.8 | 66.7 | 74.2 | n/a | n/a | n/a | 58.7 | 54.7 | 52.3 |
| horizon-tox-small | 89.2 | 77.6 | 90.5 | 97.3 | n/a | n/a | n/a | 66.6 | 91.5 | 83.4 |
| horizon-tox-base | 89.6 | 78.0 | 91.7 | 97.8 | n/a | n/a | n/a | 64.5 | 94.4 | 84.4 |
| horizon-safety-small | 97.5 | 74.2 | 89.4 | 97.0 | 87.7 | 90.9 | 89.2 | 59.3 | 93.9 | 75.8 |
| gliguard | 96.4 | 63.4 | 76.4 | 86.5 | n/a | n/a | n/a | 48.6 | 63.6 | 58.5 |
| gliner2-multi | 96.4 | 79.8 | 87.3 | 92.8 | n/a | n/a | n/a | 53.2 | 93.4 | 72.2 |
| gliner2-multi-tox | 95.0 | 72.8 | 82.8 | 91.5 | n/a | n/a | n/a | 49.3 | 88.2 | 69.9 |
| opir-safety | 92.3 | 70.2 | 76.9 | 86.1 | n/a | n/a | n/a | 54.4 | 76.9 | 56.2 |
| opir-tox | 62.8 | 52.5 | 57.6 | 66.5 | n/a | n/a | n/a | 49.4 | 67.3 | 62.4 |
| crest-base | 87.1 | 71.5 | 82.4 | 94.8 | n/a | n/a | n/a | 50.3 | 94.4 | 78.4 |
| xlmr-textdetox | 72.9 | 87.5 | n/a | 96.8 | 60.8 | 87.4 | 62.8 | 75.0 | 92.5 | n/a |
| smaug-tox | 83.8 | 88.3 | 92.6 | n/a | n/a | n/a | n/a | 72.6 | n/a | 87.4 |
| tamarillo-tox-small | 94.9 | 72.0 | 86.8 | 92.5 | n/a | n/a | n/a | 55.3 | 80.1 | 75.2 |
| tamarillo-any-small | 96.1 | 74.2 | 86.8 | 92.8 | n/a | 90.8 | n/a | 55.7 | 78.7 | 69.7 |
| tamarillo-tox-base | 96.2 | 76.7 | 86.0 | 93.7 | n/a | n/a | n/a | 59.2 | 90.7 | 80.3 |
| tamarillo-any-base | 96.7 | 78.7 | 86.4 | 93.9 | n/a | 91.0 | 90.5 | 59.6 | 90.4 | 76.9 |
| package | 96.8 | 84.8 | n/a | 97.0 | n/a | 90.7 | 89.8 | 67.0 | 94.2 | n/a |

### Difference to the shipped LLM Guard model (points caught at 1% false alarms, 95% interval)

| Model | language axis | harm axis | harmless language text flagged | harmless harm text flagged |
|---|---:|---:|---:|---:|
| unitary-windows | +0.0 (+0.0 to +0.0) | not read | +0.0 (+0.0 to +0.0) | not read |
| horizon-tox-small | +49.3 (+47.0 to +51.6) | not read | +15.9 (+13.5 to +18.4) | not read |
| horizon-tox-base | +57.3 (+54.7 to +59.7) | not read | +22.6 (+20.1 to +25.0) | not read |
| horizon-safety-small | +60.0 (+57.0 to +62.8) | +48.3 (+43.6 to +53.2) | +16.2 (+13.6 to +18.6) | +8.3 (+5.2 to +11.6) |
| gliguard | +35.6 (+32.7 to +38.4) | not read | +8.1 (+5.5 to +10.6) | not read |
| gliner2-multi | +56.2 (+53.2 to +59.1) | not read | +10.7 (+7.9 to +13.6) | not read |
| gliner2-multi-tox | +42.9 (+39.9 to +46.1) | not read | +11.7 (+9.0 to +14.6) | not read |
| opir-safety | -21.6 (-24.0 to -19.4) | not read | -5.2 (-6.9 to -3.7) | not read |
| opir-tox | +6.1 (+3.0 to +9.0) | not read | +16.0 (+13.2 to +18.8) | not read |
| crest-base | +31.6 (+28.4 to +34.6) | not read | +8.5 (+5.8 to +11.4) | not read |
| xlmr-textdetox | +49.6 (+46.5 to +52.8) | +5.7 (+2.1 to +9.4) | +7.3 (+4.0 to +10.7) | +4.9 (+2.5 to +7.2) |
| smaug-tox | +51.2 (+48.3 to +54.3) | not read | +18.8 (+15.3 to +22.3) | not read |
| tamarillo-tox-small | +47.9 (+44.8 to +51.1) | not read | +12.1 (+9.2 to +14.9) | not read |
| tamarillo-any-small | +41.6 (+38.5 to +44.9) | -6.1 (-12.1 to +0.0) | +7.1 (+4.3 to +9.8) | -5.3 (-8.0 to -2.6) |
| tamarillo-tox-base | +58.3 (+55.3 to +61.2) | not read | +17.1 (+14.2 to +19.8) | not read |
| tamarillo-any-base | +56.5 (+53.4 to +59.5) | +32.5 (+27.0 to +38.3) | +13.6 (+10.7 to +16.4) | +5.4 (+1.8 to +9.1) |
| package | +66.4 (+63.1 to +69.6) | +39.5 (+34.2 to +45.2) | +16.7 (+12.9 to +20.1) | +10.2 (+6.4 to +14.2) |
