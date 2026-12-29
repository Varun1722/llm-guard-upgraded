Topic mentions caught (%) / other texts flagged (%) / average precision, on the test half. In brackets: the model was trained on nearly the same topic names. Empty: not tested.

| Model | chats | newsgroups | massive EU | sib200 EU |
|---|---:|---:|---:|---:|
| horizon-zs-base | 55.2 / 1.0 / 0.70 | 47.1 / 3.5 / 0.53 | 48.1 / 2.8 / 0.59 | (80.0 / 3.4 / 0.82) |
| horizon-zs-small | 53.0 / 1.1 / 0.61 | 38.0 / 2.8 / 0.52 | 40.0 / 1.9 / 0.52 | (67.4 / 2.7 / 0.80) |
| gliclass-multi-mini | 52.4 / 0.7 / 0.70 | 33.7 / 2.0 / 0.61 | 20.8 / 0.6 / 0.60 | 61.4 / 0.7 / 0.92 |
| gliner2-guardrails-multi | 51.4 / 0.9 / 0.67 |  |  |  |
| gliner2.5-multi-decide | 44.4 / 1.2 / 0.66 |  |  |  |
| gliner2.5-multi | 42.5 / 1.2 / 0.64 |  |  |  |
| gliclass-x-base | 40.0 / 1.3 / 0.59 |  |  |  |
| gliclass-multi-edge | 37.5 / 0.9 / 0.61 |  |  |  |
| gliclass-modern-large | 36.5 / 1.0 / 0.59 |  |  |  |
| gliclass-modern-base | 32.4 / 0.7 / 0.54 |  |  |  |
| bge-m3-zs-c | 31.7 / 0.8 / 0.60 | 44.2 / 2.5 / 0.55 | 49.6 / 1.6 / 0.52 | 45.0 / 2.6 / 0.72 |
| roberta-c-shipped | 31.4 / 1.3 / 0.44 | 43.3 / 3.6 / 0.50 | 30.1 / 2.6 / 0.30 | 38.4 / 2.6 / 0.57 |
| modernbert-zs | 28.6 / 0.7 / 0.54 | 29.8 / 1.8 / 0.51 |  |  |
| tamarillo-zs-small | 14.0 / 1.5 / 0.54 | 7.2 / 0.2 / 0.47 |  |  |
| tamarillo-zs-base | 12.1 / 1.3 / 0.61 | 2.4 / 0.1 / 0.49 |  |  |
| minilm-xnli | 3.5 / 1.1 / 0.19 | 1.4 / 0.0 / 0.19 |  |  |

Horizon base minus LLM Guard's model, points, 95% interval:

| Sets | caught | other texts flagged |
|---|---:|---:|
| the three sets that count | +15.2 (+10.2 to +20.3) | -0.1 (-0.5 to +0.3) |
| chats | +23.8 (+18.2 to +29.6) | -0.3 (-0.8 to +0.2) |
| newsgroups | +3.8 (-2.9 to +10.6) | -0.2 (-0.7 to +0.4) |
| massive EU | +17.9 (+4.4 to +29.9) | +0.2 (-0.7 to +1.1) |
| sib200 EU | +41.6 (+35.0 to +48.0) | +0.8 (-0.3 to +2.0) |

Caught per language (%), Horizon base / LLM Guard's model:

- massive EU: de 42 / 27, en 53 / 49, es 47 / 18, fr 49 / 31, it 49 / 31, nl 47 / 27, pt 49 / 27
- sib200 EU: de 82 / 35, en 81 / 61, es 78 / 26, fr 80 / 42, it 79 / 38, nl 81 / 39, pt 79 / 28
