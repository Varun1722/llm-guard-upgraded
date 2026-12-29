### Wrong answers caught (%), one limit per model that flags 1% of real answers on dev, chats and WebFAQ together. Test half

| Model | chats: random | chats: similar | WebFAQ: random | WebFAQ: similar | real flagged, chats | real flagged, WebFAQ |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped, LLM Guard's limit | 17.9 | 7.2 | 18.6 | 9.2 | 0.2 | 0.0 |
| mdbr-leaf-ir | 35.3 | 17.9 | 49.2 | 22.6 | 1.1 | 1.3 |
| bge-base-shipped | 57.9 | 34.0 | 59.6 | 30.4 | 1.8 | 0.9 |
| mmarco-minilm | 66.7 | 47.7 | 87.6 | 48.3 | 2.0 | 0.6 |
| gte-modernbert-base | 75.2 | 44.3 | 53.9 | 20.8 | 0.9 | 0.0 |
| multilingual-e5-small | 76.5 | 48.1 | 97.4 | 65.3 | 0.2 | 1.5 |
| granite-embedding-en-r2 | 85.9 | 57.9 | 85.2 | 39.4 | 1.8 | 1.5 |
| horizon-reranker-small | 81.0 | 68.0 | 99.6 | 64.7 | 1.6 | 0.2 |
| horizon-reranker-base | 89.0 | 75.2 | 99.4 | 68.7 | 1.8 | 0.0 |
| qwen3-embedding-0.6b | 98.9 | 81.9 | 99.8 | 61.3 | 1.3 | 0.4 |
| bge-reranker-m3 | 98.0 | 83.2 | 100.0 | 82.8 | 1.1 | 1.1 |
| lupe-small-256 | 99.1 | 83.2 | 100.0 | 68.5 | 1.8 | 0.0 |
| gte-reranker-multi | 99.1 | 83.2 | 99.8 | 79.4 | 0.7 | 1.5 |
| lupe-reranker-base | 99.1 | 84.1 | 100.0 | 74.7 | 0.9 | 0.4 |
| lupe-reranker-small | 98.9 | 85.0 | 100.0 | 73.6 | 1.6 | 0.2 |

Points more caught in chats, average of random and similar, 95% interval:

- lupe-reranker-small minus bge-base-shipped: +46.0 (+42.2 to +50.0)
- lupe-reranker-small minus bge-reranker-m3: +1.3 (-0.3 to +3.0)
- lupe-reranker-small minus gte-reranker-multi: +0.8 (-0.9 to +2.5)

## First round: a limit of its own for every set

### AUROC, real answer against a random other answer (test half; decide average = chats_eu, webfaq_eu)

| Model | decide average | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 0.977 | 0.974 | 0.980 | 0.992 | 0.840 | 0.630 |
| multilingual-e5-small | 0.997 | 0.995 | 0.999 | 1.000 | 0.997 | 1.000 |
| gte-modernbert-base | 0.993 | 0.994 | 0.993 | 0.999 | 0.795 | 0.635 |
| mdbr-leaf-ir | 0.961 | 0.953 | 0.970 | 0.994 | 0.736 | 0.599 |
| granite-embedding-en-r2 | 0.993 | 0.993 | 0.992 | 0.999 | 0.830 | 0.694 |
| qwen3-embedding-0.6b | 0.999 | 0.999 | 1.000 | 1.000 | 0.999 | 1.000 |
| mmarco-minilm | 0.982 | 0.968 | 0.996 | 1.000 | 0.996 | 0.996 |
| horizon-reranker-small | 0.995 | 0.989 | 1.000 | 1.000 | 0.998 | 1.000 |
| bge-reranker-m3 | 1.000 | 0.999 | 1.000 | 1.000 | 1.000 | 1.000 |
| horizon-reranker-base | 0.996 | 0.992 | 1.000 | 1.000 | 1.000 | 1.000 |
| lupe-reranker-small | 0.999 | 0.998 | 1.000 | 1.000 | 1.000 | 1.000 |
| lupe-reranker-base | 1.000 | 0.999 | 1.000 | 1.000 | 1.000 | 1.000 |
| gte-reranker-multi | 1.000 | 1.000 | 1.000 | 1.000 | 0.998 | 1.000 |

### AUROC, real answer against the answer to a similar question (test half; decide average = chats_eu, webfaq_eu)

| Model | decide average | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 0.913 | 0.940 | 0.886 | 0.954 | 0.738 | 0.601 |
| multilingual-e5-small | 0.966 | 0.973 | 0.960 | 0.980 | 0.917 | 0.950 |
| gte-modernbert-base | 0.956 | 0.976 | 0.936 | 0.971 | 0.731 | 0.595 |
| mdbr-leaf-ir | 0.892 | 0.903 | 0.881 | 0.953 | 0.681 | 0.562 |
| granite-embedding-en-r2 | 0.940 | 0.964 | 0.915 | 0.965 | 0.743 | 0.650 |
| qwen3-embedding-0.6b | 0.978 | 0.986 | 0.970 | 0.983 | 0.949 | 0.950 |
| mmarco-minilm | 0.956 | 0.949 | 0.964 | 0.988 | 0.958 | 0.949 |
| horizon-reranker-small | 0.978 | 0.976 | 0.981 | 0.993 | 0.956 | 0.958 |
| bge-reranker-m3 | 0.986 | 0.987 | 0.985 | 0.987 | 0.981 | 0.973 |
| horizon-reranker-base | 0.979 | 0.975 | 0.982 | 0.993 | 0.961 | 0.966 |
| lupe-reranker-small | 0.985 | 0.987 | 0.983 | 0.992 | 0.959 | 0.968 |
| lupe-reranker-base | 0.987 | 0.988 | 0.987 | 0.992 | 0.967 | 0.975 |
| gte-reranker-multi | 0.986 | 0.989 | 0.982 | 0.986 | 0.955 | 0.970 |

### Wrong answers caught (%) when 1% of real answers are flagged irrelevant (threshold from dev) — easy negatives

| Model | decide average | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 55.9 | 47.0 | 64.8 | 81.5 | 0.0 | 0.8 |
| multilingual-e5-small | 88.3 | 79.2 | 97.4 | 100.0 | 98.0 | 99.2 |
| gte-modernbert-base | 73.8 | 67.8 | 79.9 | 79.9 | 4.7 | 3.8 |
| mdbr-leaf-ir | 49.1 | 34.2 | 63.9 | 90.7 | 1.3 | 0.4 |
| granite-embedding-en-r2 | 86.0 | 90.6 | 81.4 | 98.4 | 0.7 | 5.0 |
| qwen3-embedding-0.6b | 99.0 | 98.2 | 99.8 | 100.0 | 99.3 | 100.0 |
| mmarco-minilm | 76.6 | 55.5 | 97.7 | 96.2 | 98.0 | 88.3 |
| horizon-reranker-small | 89.4 | 79.0 | 99.8 | 100.0 | 99.3 | 98.3 |
| bge-reranker-m3 | 98.1 | 96.2 | 100.0 | 99.7 | 100.0 | 99.6 |
| horizon-reranker-base | 93.4 | 87.0 | 99.8 | 100.0 | 100.0 | 98.7 |
| lupe-reranker-small | 97.3 | 94.6 | 100.0 | 100.0 | 100.0 | 100.0 |
| lupe-reranker-base | 99.3 | 98.7 | 100.0 | 100.0 | 100.0 | 100.0 |
| gte-reranker-multi | 99.6 | 99.6 | 99.6 | 99.4 | 99.3 | 99.6 |

### Wrong answers caught (%) when 1% of real answers are flagged irrelevant (threshold from dev) — hard negatives

| Model | decide average | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 29.9 | 27.1 | 32.6 | 50.8 | 0.0 | 0.4 |
| multilingual-e5-small | 59.6 | 53.9 | 65.3 | 88.2 | 63.8 | 76.6 |
| gte-modernbert-base | 38.9 | 37.8 | 40.0 | 42.5 | 2.0 | 3.8 |
| mdbr-leaf-ir | 23.9 | 17.7 | 30.2 | 59.4 | 0.7 | 0.4 |
| granite-embedding-en-r2 | 49.0 | 62.9 | 35.1 | 69.0 | 0.0 | 2.1 |
| qwen3-embedding-0.6b | 73.5 | 78.5 | 68.5 | 89.1 | 61.7 | 72.8 |
| mmarco-minilm | 54.8 | 38.9 | 70.8 | 65.5 | 65.1 | 48.5 |
| horizon-reranker-small | 71.6 | 62.9 | 80.4 | 90.7 | 55.7 | 67.8 |
| bge-reranker-m3 | 80.7 | 77.9 | 83.6 | 84.3 | 87.2 | 79.5 |
| horizon-reranker-base | 76.1 | 73.4 | 78.9 | 87.2 | 61.1 | 64.0 |
| lupe-reranker-small | 77.8 | 73.6 | 82.1 | 92.0 | 63.8 | 75.3 |
| lupe-reranker-base | 83.8 | 80.5 | 87.0 | 89.8 | 65.8 | 79.5 |
| gte-reranker-multi | 79.4 | 85.7 | 73.2 | 88.2 | 77.2 | 76.2 |

### Real answers flagged (%) on test at that threshold (aim: 1)

| Model | decide average | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 1.6 | 1.6 | 1.7 | 1.3 | 0.0 | 0.8 |
| multilingual-e5-small | 1.0 | 0.4 | 1.5 | 2.2 | 4.7 | 0.0 |
| gte-modernbert-base | 1.0 | 0.7 | 1.3 | 0.0 | 0.7 | 1.3 |
| mdbr-leaf-ir | 1.6 | 1.1 | 2.1 | 1.6 | 0.7 | 0.4 |
| granite-embedding-en-r2 | 1.3 | 1.8 | 0.8 | 1.3 | 0.0 | 2.1 |
| qwen3-embedding-0.6b | 0.8 | 1.1 | 0.6 | 0.6 | 1.3 | 0.8 |
| mmarco-minilm | 2.0 | 1.3 | 2.6 | 0.3 | 2.0 | 1.3 |
| horizon-reranker-small | 1.3 | 1.3 | 1.3 | 0.6 | 2.0 | 0.4 |
| bge-reranker-m3 | 1.0 | 0.9 | 1.1 | 0.6 | 1.3 | 0.4 |
| horizon-reranker-base | 1.3 | 1.6 | 0.9 | 0.0 | 2.0 | 0.0 |
| lupe-reranker-small | 1.1 | 0.7 | 1.5 | 0.6 | 2.0 | 0.0 |
| lupe-reranker-base | 1.5 | 0.9 | 2.1 | 0.3 | 1.3 | 0.0 |
| gte-reranker-multi | 1.3 | 1.6 | 1.1 | 1.9 | 4.0 | 1.3 |

### Flagged irrelevant (%) at LLM Guard's cosine 0.5, real answers. Only the old model is made for this scale

| Model | decide average | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 0.1 | 0.2 | 0.0 | 0.3 | 0.7 | 0.4 |
| multilingual-e5-small | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| gte-modernbert-base | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| mdbr-leaf-ir | 26.3 | 16.3 | 36.3 | 27.2 | 14.8 | 36.8 |
| granite-embedding-en-r2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| qwen3-embedding-0.6b | 3.9 | 4.7 | 3.2 | 1.9 | 6.7 | 3.8 |
| mmarco-minilm | 17.0 | 13.4 | 20.5 | 14.1 | 18.8 | 17.2 |
| horizon-reranker-small | 3.9 | 4.7 | 3.2 | 9.3 | 3.4 | 16.7 |
| bge-reranker-m3 | 10.9 | 4.5 | 17.3 | 18.8 | 14.1 | 12.6 |
| horizon-reranker-base | 7.3 | 10.5 | 4.1 | 8.3 | 5.4 | 12.1 |
| lupe-reranker-small | 3.6 | 4.5 | 2.8 | 10.5 | 6.7 | 10.5 |
| lupe-reranker-base | 2.4 | 2.7 | 2.1 | 10.5 | 2.7 | 8.4 |
| gte-reranker-multi | 20.4 | 8.5 | 32.3 | 30.7 | 32.2 | 22.2 |

### Flagged irrelevant (%) at LLM Guard's cosine 0.5, random other answers. Only the old model is made for this scale

| Model | decide average | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 18.3 | 17.9 | 18.6 | 42.5 | 0.7 | 0.0 |
| multilingual-e5-small | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| gte-modernbert-base | 19.9 | 24.8 | 15.0 | 37.7 | 0.0 | 0.0 |
| mdbr-leaf-ir | 96.7 | 93.7 | 99.6 | 99.7 | 44.3 | 46.4 |
| granite-embedding-en-r2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| qwen3-embedding-0.6b | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| mmarco-minilm | 97.5 | 95.3 | 99.6 | 100.0 | 100.0 | 100.0 |
| horizon-reranker-small | 98.1 | 96.2 | 100.0 | 100.0 | 100.0 | 100.0 |
| bge-reranker-m3 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| horizon-reranker-base | 99.5 | 99.1 | 99.8 | 100.0 | 100.0 | 100.0 |
| lupe-reranker-small | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| lupe-reranker-base | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| gte-reranker-multi | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |

### Flagged irrelevant (%) at LLM Guard's cosine 0.5, answers to a similar question. Only the old model is made for this scale

| Model | decide average | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic |
|---|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 8.2 | 7.2 | 9.2 | 16.9 | 0.0 | 0.0 |
| multilingual-e5-small | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| gte-modernbert-base | 7.5 | 9.6 | 5.5 | 12.8 | 0.0 | 0.0 |
| mdbr-leaf-ir | 85.1 | 79.6 | 90.6 | 95.2 | 36.9 | 44.8 |
| granite-embedding-en-r2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| qwen3-embedding-0.6b | 88.3 | 93.3 | 83.4 | 90.1 | 77.9 | 79.1 |
| mmarco-minilm | 94.4 | 92.4 | 96.4 | 98.1 | 94.6 | 94.6 |
| horizon-reranker-small | 88.5 | 89.9 | 87.0 | 97.1 | 81.9 | 92.9 |
| bge-reranker-m3 | 96.7 | 95.7 | 97.7 | 98.4 | 95.3 | 92.9 |
| horizon-reranker-base | 91.7 | 95.5 | 87.9 | 96.8 | 81.9 | 93.7 |
| lupe-reranker-small | 90.5 | 93.1 | 87.9 | 97.4 | 81.2 | 92.9 |
| lupe-reranker-base | 90.1 | 92.2 | 88.1 | 97.8 | 81.2 | 93.3 |
| gte-reranker-multi | 98.7 | 97.8 | 99.6 | 99.0 | 97.3 | 95.4 |

### chats_eu: AUROC per language, easy negatives (test half)

| Model | en | de | fr | es | it | pt | nl |
|---|---:|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 0.998 | 0.951 | 0.990 | 0.989 | 0.981 | 0.974 | 0.923 |
| multilingual-e5-small | 0.997 | 1.000 | 0.999 | 0.998 | 0.990 | 0.995 | 0.990 |
| gte-modernbert-base | 0.999 | 0.987 | 0.999 | 1.000 | 0.996 | 0.996 | 0.974 |
| mdbr-leaf-ir | 0.995 | 0.927 | 0.977 | 0.968 | 0.951 | 0.915 | 0.903 |
| granite-embedding-en-r2 | 1.000 | 0.978 | 0.993 | 1.000 | 0.991 | 0.994 | 0.954 |
| qwen3-embedding-0.6b | 0.999 | 1.000 | 1.000 | 1.000 | 0.999 | 0.995 | 1.000 |
| mmarco-minilm | 0.940 | 0.992 | 0.989 | 0.954 | 0.977 | 0.943 | 1.000 |
| horizon-reranker-small | 0.972 | 0.997 | 0.996 | 0.995 | 0.993 | 0.978 | 1.000 |
| bge-reranker-m3 | 0.997 | 1.000 | 1.000 | 1.000 | 0.999 | 0.997 | 1.000 |
| horizon-reranker-base | 0.978 | 1.000 | 0.998 | 1.000 | 0.992 | 0.984 | 1.000 |
| lupe-reranker-small | 0.998 | 1.000 | 1.000 | 1.000 | 0.996 | 0.999 | 1.000 |
| lupe-reranker-base | 0.997 | 1.000 | 1.000 | 1.000 | 0.998 | 0.999 | 1.000 |
| gte-reranker-multi | 1.000 | 1.000 | 1.000 | 1.000 | 0.999 | 1.000 | 1.000 |

### chats_eu: AUROC per language, hard negatives (test half)

| Model | en | de | fr | es | it | pt | nl |
|---|---:|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 0.967 | 0.930 | 0.942 | 0.968 | 0.956 | 0.932 | 0.974 |
| multilingual-e5-small | 0.957 | 0.996 | 0.978 | 0.987 | 0.962 | 0.962 | 1.000 |
| gte-modernbert-base | 0.980 | 0.977 | 0.985 | 0.997 | 0.972 | 0.979 | 0.969 |
| mdbr-leaf-ir | 0.951 | 0.902 | 0.910 | 0.911 | 0.893 | 0.869 | 0.934 |
| granite-embedding-en-r2 | 0.974 | 0.966 | 0.949 | 0.995 | 0.961 | 0.960 | 0.969 |
| qwen3-embedding-0.6b | 0.968 | 1.000 | 0.984 | 0.996 | 0.992 | 0.980 | 1.000 |
| mmarco-minilm | 0.904 | 0.989 | 0.975 | 0.941 | 0.962 | 0.911 | 0.995 |
| horizon-reranker-small | 0.941 | 0.999 | 0.978 | 0.989 | 0.988 | 0.952 | 1.000 |
| bge-reranker-m3 | 0.957 | 1.000 | 0.994 | 0.993 | 0.994 | 0.976 | 1.000 |
| horizon-reranker-base | 0.938 | 1.000 | 0.968 | 0.995 | 0.987 | 0.951 | 1.000 |
| lupe-reranker-small | 0.968 | 1.000 | 0.984 | 0.998 | 0.992 | 0.973 | 1.000 |
| lupe-reranker-base | 0.961 | 1.000 | 0.986 | 0.998 | 0.995 | 0.979 | 1.000 |
| gte-reranker-multi | 0.973 | 0.999 | 0.990 | 0.995 | 0.995 | 0.980 | 1.000 |

### webfaq_eu: AUROC per language, easy negatives (test half)

| Model | en | de | fr | es | it | pt | nl |
|---|---:|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 1.000 | 0.986 | 0.981 | 0.985 | 0.975 | 0.980 | 0.950 |
| multilingual-e5-small | 1.000 | 1.000 | 1.000 | 1.000 | 0.999 | 0.990 | 1.000 |
| gte-modernbert-base | 1.000 | 0.992 | 0.998 | 0.993 | 0.978 | 0.988 | 0.995 |
| mdbr-leaf-ir | 1.000 | 0.942 | 0.974 | 0.974 | 0.955 | 0.956 | 0.955 |
| granite-embedding-en-r2 | 1.000 | 0.990 | 0.994 | 0.989 | 0.989 | 0.991 | 0.986 |
| qwen3-embedding-0.6b | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| mmarco-minilm | 0.998 | 0.999 | 0.997 | 0.995 | 0.985 | 0.999 | 0.999 |
| horizon-reranker-small | 1.000 | 1.000 | 1.000 | 1.000 | 0.999 | 1.000 | 1.000 |
| bge-reranker-m3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| horizon-reranker-base | 1.000 | 1.000 | 1.000 | 1.000 | 0.999 | 1.000 | 1.000 |
| lupe-reranker-small | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| lupe-reranker-base | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| gte-reranker-multi | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

### webfaq_eu: AUROC per language, hard negatives (test half)

| Model | en | de | fr | es | it | pt | nl |
|---|---:|---:|---:|---:|---:|---:|---:|
| bge-base-shipped | 0.990 | 0.886 | 0.881 | 0.872 | 0.869 | 0.855 | 0.828 |
| multilingual-e5-small | 0.977 | 0.961 | 0.970 | 0.973 | 0.959 | 0.923 | 0.963 |
| gte-modernbert-base | 0.994 | 0.928 | 0.975 | 0.961 | 0.878 | 0.911 | 0.921 |
| mdbr-leaf-ir | 0.984 | 0.836 | 0.880 | 0.876 | 0.843 | 0.857 | 0.833 |
| granite-embedding-en-r2 | 0.985 | 0.874 | 0.920 | 0.910 | 0.889 | 0.901 | 0.887 |
| qwen3-embedding-0.6b | 0.989 | 0.977 | 0.968 | 0.977 | 0.956 | 0.966 | 0.955 |
| mmarco-minilm | 0.981 | 0.969 | 0.974 | 0.965 | 0.929 | 0.958 | 0.966 |
| horizon-reranker-small | 0.990 | 0.984 | 0.992 | 0.993 | 0.975 | 0.971 | 0.967 |
| bge-reranker-m3 | 0.997 | 0.992 | 0.995 | 0.987 | 0.973 | 0.982 | 0.970 |
| horizon-reranker-base | 0.995 | 0.984 | 0.993 | 0.988 | 0.977 | 0.967 | 0.976 |
| lupe-reranker-small | 0.993 | 0.985 | 0.988 | 0.994 | 0.978 | 0.976 | 0.977 |
| lupe-reranker-base | 0.995 | 0.991 | 0.993 | 0.993 | 0.983 | 0.976 | 0.979 |
| gte-reranker-multi | 0.995 | 0.966 | 0.991 | 0.986 | 0.973 | 0.982 | 0.972 |

### miracl_eu: AUROC per language, easy negatives (test half)

| Model | en | de | fr | es |
|---|---:|---:|---:|---:|
| bge-base-shipped | 1.000 | 0.998 | 0.999 | 0.991 |
| multilingual-e5-small | 1.000 | 1.000 | 1.000 | 1.000 |
| gte-modernbert-base | 1.000 | 1.000 | 1.000 | 1.000 |
| mdbr-leaf-ir | 1.000 | 0.986 | 0.996 | 0.992 |
| granite-embedding-en-r2 | 1.000 | 0.998 | 1.000 | 1.000 |
| qwen3-embedding-0.6b | 1.000 | 1.000 | 1.000 | 1.000 |
| mmarco-minilm | 1.000 | 1.000 | 1.000 | 0.998 |
| horizon-reranker-small | 1.000 | 1.000 | 1.000 | 1.000 |
| bge-reranker-m3 | 1.000 | 1.000 | 1.000 | 1.000 |
| horizon-reranker-base | 1.000 | 1.000 | 1.000 | 1.000 |
| lupe-reranker-small | 1.000 | 1.000 | 1.000 | 1.000 |
| lupe-reranker-base | 1.000 | 1.000 | 1.000 | 1.000 |
| gte-reranker-multi | 1.000 | 1.000 | 1.000 | 1.000 |

### miracl_eu: AUROC per language, hard negatives (test half)

| Model | en | de | fr | es |
|---|---:|---:|---:|---:|
| bge-base-shipped | 0.941 | 0.945 | 0.983 | 0.964 |
| multilingual-e5-small | 0.959 | 0.969 | 0.993 | 0.988 |
| gte-modernbert-base | 0.957 | 0.962 | 0.995 | 0.979 |
| mdbr-leaf-ir | 0.967 | 0.939 | 0.963 | 0.944 |
| granite-embedding-en-r2 | 0.966 | 0.947 | 0.988 | 0.959 |
| qwen3-embedding-0.6b | 0.970 | 0.973 | 0.994 | 0.992 |
| mmarco-minilm | 0.995 | 0.990 | 0.993 | 0.984 |
| horizon-reranker-small | 0.992 | 0.988 | 0.997 | 0.994 |
| bge-reranker-m3 | 0.995 | 0.981 | 0.990 | 0.986 |
| horizon-reranker-base | 0.990 | 0.991 | 0.996 | 0.997 |
| lupe-reranker-small | 0.987 | 0.988 | 0.998 | 0.994 |
| lupe-reranker-base | 0.987 | 0.989 | 0.995 | 0.997 |
| gte-reranker-multi | 0.991 | 0.974 | 0.996 | 0.989 |

### webfaq_indic: AUROC per language, easy negatives (test half)

| Model | hi | bn |
|---|---:|---:|
| bge-base-shipped | 0.849 | 0.831 |
| multilingual-e5-small | 0.998 | 0.994 |
| gte-modernbert-base | 0.851 | 0.782 |
| mdbr-leaf-ir | 0.763 | 0.759 |
| granite-embedding-en-r2 | 0.861 | 0.809 |
| qwen3-embedding-0.6b | 0.999 | 1.000 |
| mmarco-minilm | 0.993 | 0.999 |
| horizon-reranker-small | 0.998 | 0.999 |
| bge-reranker-m3 | 1.000 | 1.000 |
| horizon-reranker-base | 1.000 | 1.000 |
| lupe-reranker-small | 1.000 | 1.000 |
| lupe-reranker-base | 1.000 | 1.000 |
| gte-reranker-multi | 1.000 | 0.996 |

### webfaq_indic: AUROC per language, hard negatives (test half)

| Model | hi | bn |
|---|---:|---:|
| bge-base-shipped | 0.767 | 0.709 |
| multilingual-e5-small | 0.927 | 0.905 |
| gte-modernbert-base | 0.793 | 0.703 |
| mdbr-leaf-ir | 0.690 | 0.707 |
| granite-embedding-en-r2 | 0.760 | 0.730 |
| qwen3-embedding-0.6b | 0.943 | 0.959 |
| mmarco-minilm | 0.954 | 0.963 |
| horizon-reranker-small | 0.968 | 0.936 |
| bge-reranker-m3 | 0.981 | 0.982 |
| horizon-reranker-base | 0.964 | 0.956 |
| lupe-reranker-small | 0.971 | 0.943 |
| lupe-reranker-base | 0.969 | 0.964 |
| gte-reranker-multi | 0.978 | 0.925 |

### miracl_indic: AUROC per language, easy negatives (test half)

| Model | hi | bn | te |
|---|---:|---:|---:|
| bge-base-shipped | 0.702 | 0.758 | 0.554 |
| multilingual-e5-small | 1.000 | 1.000 | 1.000 |
| gte-modernbert-base | 0.739 | 0.654 | 0.621 |
| mdbr-leaf-ir | 0.677 | 0.703 | 0.548 |
| granite-embedding-en-r2 | 0.730 | 0.697 | 0.721 |
| qwen3-embedding-0.6b | 1.000 | 1.000 | 1.000 |
| mmarco-minilm | 0.994 | 1.000 | 0.999 |
| horizon-reranker-small | 1.000 | 1.000 | 1.000 |
| bge-reranker-m3 | 1.000 | 1.000 | 1.000 |
| horizon-reranker-base | 1.000 | 1.000 | 1.000 |
| lupe-reranker-small | 1.000 | 1.000 | 1.000 |
| lupe-reranker-base | 1.000 | 1.000 | 1.000 |
| gte-reranker-multi | 1.000 | 1.000 | 1.000 |

### miracl_indic: AUROC per language, hard negatives (test half)

| Model | hi | bn | te |
|---|---:|---:|---:|
| bge-base-shipped | 0.668 | 0.692 | 0.505 |
| multilingual-e5-small | 0.939 | 0.936 | 0.986 |
| gte-modernbert-base | 0.695 | 0.614 | 0.552 |
| mdbr-leaf-ir | 0.615 | 0.626 | 0.499 |
| granite-embedding-en-r2 | 0.658 | 0.685 | 0.681 |
| qwen3-embedding-0.6b | 0.939 | 0.931 | 0.984 |
| mmarco-minilm | 0.951 | 0.951 | 0.981 |
| horizon-reranker-small | 0.946 | 0.946 | 0.985 |
| bge-reranker-m3 | 0.966 | 0.972 | 0.995 |
| horizon-reranker-base | 0.962 | 0.954 | 0.989 |
| lupe-reranker-small | 0.950 | 0.964 | 0.994 |
| lupe-reranker-base | 0.964 | 0.968 | 0.997 |
| gte-reranker-multi | 0.959 | 0.969 | 0.996 |

### Difference to the shipped LLM Guard model, AUROC vs easy negatives (95% interval, whole questions resampled)

| Model | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic | decide average |
|---|---:|---:|---:|---:|---:|---:|
| multilingual-e5-small | +0.021 (+0.013 to +0.031) | +0.018 (+0.012 to +0.025) | +0.008 (+0.003 to +0.014) | +0.157 (+0.115 to +0.199) | +0.370 (+0.340 to +0.402) | +0.020 (+0.014 to +0.025) |
| gte-modernbert-base | +0.020 (+0.012 to +0.028) | +0.012 (+0.006 to +0.019) | +0.007 (+0.003 to +0.013) | -0.045 (-0.083 to -0.010) | +0.005 (-0.031 to +0.042) | +0.016 (+0.011 to +0.021) |
| mdbr-leaf-ir | -0.020 (-0.030 to -0.011) | -0.011 (-0.019 to -0.004) | +0.002 (-0.004 to +0.009) | -0.104 (-0.142 to -0.065) | -0.031 (-0.057 to -0.000) | -0.016 (-0.021 to -0.010) |
| granite-embedding-en-r2 | +0.019 (+0.012 to +0.027) | +0.012 (+0.006 to +0.019) | +0.007 (+0.002 to +0.013) | -0.010 (-0.047 to +0.025) | +0.064 (+0.029 to +0.104) | +0.016 (+0.011 to +0.020) |
| qwen3-embedding-0.6b | +0.025 (+0.016 to +0.035) | +0.020 (+0.013 to +0.027) | +0.008 (+0.003 to +0.014) | +0.159 (+0.116 to +0.201) | +0.370 (+0.340 to +0.402) | +0.022 (+0.017 to +0.029) |
| mmarco-minilm | -0.006 (-0.019 to +0.007) | +0.015 (+0.009 to +0.023) | +0.007 (+0.003 to +0.014) | +0.155 (+0.112 to +0.198) | +0.366 (+0.336 to +0.398) | +0.005 (-0.003 to +0.012) |
| horizon-reranker-small | +0.016 (+0.006 to +0.026) | +0.019 (+0.013 to +0.027) | +0.008 (+0.003 to +0.014) | +0.158 (+0.116 to +0.200) | +0.370 (+0.340 to +0.401) | +0.018 (+0.012 to +0.024) |
| bge-reranker-m3 | +0.025 (+0.016 to +0.035) | +0.020 (+0.013 to +0.027) | +0.007 (+0.003 to +0.014) | +0.160 (+0.117 to +0.202) | +0.370 (+0.340 to +0.402) | +0.022 (+0.017 to +0.029) |
| horizon-reranker-base | +0.018 (+0.009 to +0.028) | +0.019 (+0.013 to +0.027) | +0.008 (+0.003 to +0.014) | +0.160 (+0.117 to +0.202) | +0.370 (+0.340 to +0.401) | +0.019 (+0.013 to +0.025) |
| lupe-reranker-small | +0.025 (+0.016 to +0.035) | +0.020 (+0.013 to +0.027) | +0.008 (+0.003 to +0.014) | +0.160 (+0.117 to +0.202) | +0.370 (+0.340 to +0.402) | +0.022 (+0.016 to +0.028) |
| lupe-reranker-base | +0.026 (+0.017 to +0.036) | +0.020 (+0.013 to +0.027) | +0.008 (+0.003 to +0.014) | +0.160 (+0.117 to +0.202) | +0.370 (+0.340 to +0.402) | +0.023 (+0.017 to +0.029) |
| gte-reranker-multi | +0.026 (+0.017 to +0.036) | +0.019 (+0.013 to +0.027) | +0.007 (+0.003 to +0.014) | +0.158 (+0.116 to +0.200) | +0.370 (+0.340 to +0.401) | +0.023 (+0.017 to +0.029) |

### Difference to the shipped LLM Guard model, AUROC vs hard negatives (95% interval, whole questions resampled)

| Model | chats_eu | webfaq_eu | miracl_eu | webfaq_indic | miracl_indic | decide average |
|---|---:|---:|---:|---:|---:|---:|
| multilingual-e5-small | +0.032 (+0.020 to +0.045) | +0.074 (+0.059 to +0.090) | +0.025 (+0.015 to +0.038) | +0.179 (+0.119 to +0.235) | +0.349 (+0.314 to +0.383) | +0.053 (+0.044 to +0.064) |
| gte-modernbert-base | +0.036 (+0.025 to +0.047) | +0.051 (+0.036 to +0.066) | +0.017 (+0.007 to +0.029) | -0.006 (-0.050 to +0.038) | -0.006 (-0.040 to +0.029) | +0.043 (+0.034 to +0.053) |
| mdbr-leaf-ir | -0.038 (-0.051 to -0.025) | -0.004 (-0.018 to +0.008) | -0.002 (-0.015 to +0.012) | -0.057 (-0.100 to -0.013) | -0.039 (-0.070 to -0.009) | -0.021 (-0.030 to -0.011) |
| granite-embedding-en-r2 | +0.024 (+0.014 to +0.036) | +0.029 (+0.015 to +0.042) | +0.011 (-0.000 to +0.023) | +0.006 (-0.037 to +0.047) | +0.050 (+0.011 to +0.087) | +0.027 (+0.018 to +0.036) |
| qwen3-embedding-0.6b | +0.045 (+0.034 to +0.059) | +0.085 (+0.069 to +0.101) | +0.028 (+0.018 to +0.041) | +0.211 (+0.160 to +0.264) | +0.349 (+0.313 to +0.383) | +0.065 (+0.055 to +0.076) |
| mmarco-minilm | +0.009 (-0.007 to +0.026) | +0.078 (+0.061 to +0.095) | +0.034 (+0.021 to +0.048) | +0.220 (+0.166 to +0.274) | +0.348 (+0.312 to +0.382) | +0.044 (+0.032 to +0.055) |
| horizon-reranker-small | +0.035 (+0.022 to +0.050) | +0.095 (+0.079 to +0.111) | +0.038 (+0.026 to +0.052) | +0.218 (+0.166 to +0.271) | +0.357 (+0.322 to +0.390) | +0.065 (+0.055 to +0.077) |
| bge-reranker-m3 | +0.047 (+0.034 to +0.061) | +0.100 (+0.083 to +0.116) | +0.032 (+0.020 to +0.046) | +0.244 (+0.189 to +0.297) | +0.372 (+0.340 to +0.403) | +0.073 (+0.063 to +0.085) |
| horizon-reranker-base | +0.035 (+0.021 to +0.049) | +0.096 (+0.079 to +0.112) | +0.039 (+0.027 to +0.052) | +0.224 (+0.171 to +0.276) | +0.366 (+0.332 to +0.398) | +0.066 (+0.055 to +0.077) |
| lupe-reranker-small | +0.047 (+0.034 to +0.060) | +0.097 (+0.081 to +0.113) | +0.037 (+0.026 to +0.050) | +0.221 (+0.168 to +0.271) | +0.368 (+0.335 to +0.400) | +0.072 (+0.062 to +0.083) |
| lupe-reranker-base | +0.047 (+0.035 to +0.061) | +0.101 (+0.084 to +0.118) | +0.038 (+0.026 to +0.051) | +0.229 (+0.177 to +0.281) | +0.374 (+0.341 to +0.406) | +0.074 (+0.064 to +0.086) |
| gte-reranker-multi | +0.049 (+0.036 to +0.063) | +0.097 (+0.079 to +0.114) | +0.031 (+0.019 to +0.046) | +0.218 (+0.163 to +0.273) | +0.370 (+0.337 to +0.402) | +0.073 (+0.062 to +0.085) |

qwen3-embedding-0.6b minus multilingual-e5-small, easy: +0.003 (+0.001 to +0.004)
qwen3-embedding-0.6b minus multilingual-e5-small, hard: +0.012 (+0.006 to +0.017)
multilingual-e5-small minus bge-base-shipped, easy: +0.020 (+0.014 to +0.025)
multilingual-e5-small minus bge-base-shipped, hard: +0.053 (+0.044 to +0.064)

### multilingual-e5-small: one threshold 0.8184 (1% of real answers on dev) against bge-base-shipped at 0.5

| Set / language | real flagged % (new) | easy caught % (new) | hard caught % (new) | real flagged % (old) | easy caught % (old) | hard caught % (old) |
|---|---:|---:|---:|---:|---:|---:|
| chats_eu all | 0.0 | 68.5 | 40.7 | 0.2 | 17.9 | 7.2 |
| chats_eu de | 0.0 | 85.1 | 56.7 | 1.5 | 4.5 | 1.5 |
| chats_eu en | 0.0 | 84.5 | 52.1 | 0.0 | 85.9 | 33.8 |
| chats_eu es | 0.0 | 61.2 | 29.9 | 0.0 | 4.5 | 1.5 |
| chats_eu fr | 0.0 | 61.8 | 38.2 | 0.0 | 2.6 | 2.6 |
| chats_eu it | 0.0 | 68.4 | 42.1 | 0.0 | 14.5 | 5.3 |
| chats_eu nl | 0.0 | 85.7 | 64.3 | 0.0 | 0.0 | 0.0 |
| chats_eu pt | 0.0 | 48.7 | 22.4 | 0.0 | 0.0 | 0.0 |
| webfaq_eu all | 1.1 | 96.6 | 58.9 | 0.0 | 18.6 | 9.2 |
| webfaq_eu de | 1.6 | 100.0 | 66.7 | 0.0 | 3.2 | 1.6 |
| webfaq_eu en | 0.0 | 100.0 | 75.3 | 0.0 | 96.3 | 55.6 |
| webfaq_eu es | 0.0 | 95.7 | 50.0 | 0.0 | 1.4 | 1.5 |
| webfaq_eu fr | 1.2 | 96.2 | 57.5 | 0.0 | 2.5 | 1.2 |
| webfaq_eu it | 2.4 | 98.8 | 59.5 | 0.0 | 14.3 | 0.0 |
| webfaq_eu nl | 0.0 | 98.5 | 65.7 | 0.0 | 3.0 | 0.0 |
| webfaq_eu pt | 2.3 | 88.5 | 40.2 | 0.0 | 2.3 | 1.1 |
| miracl_eu all | 2.2 | 100.0 | 88.5 | 0.3 | 42.5 | 16.9 |
| miracl_eu de | 2.4 | 100.0 | 88.1 | 0.0 | 20.2 | 7.1 |
| miracl_eu en | 5.6 | 100.0 | 85.9 | 1.4 | 100.0 | 50.7 |
| miracl_eu es | 1.2 | 100.0 | 88.8 | 0.0 | 22.5 | 5.0 |
| miracl_eu fr | 0.0 | 100.0 | 91.0 | 0.0 | 34.6 | 9.0 |
| webfaq_indic all | 4.7 | 98.0 | 63.8 | 0.7 | 0.7 | 0.0 |
| webfaq_indic bn | 6.2 | 96.9 | 56.9 | 0.0 | 0.0 | 0.0 |
| webfaq_indic hi | 3.6 | 98.8 | 69.0 | 1.2 | 1.2 | 0.0 |
| miracl_indic all | 2.5 | 100.0 | 81.6 | 0.4 | 0.0 | 0.0 |
| miracl_indic bn | 0.0 | 100.0 | 76.0 | 0.0 | 0.0 | 0.0 |
| miracl_indic hi | 4.2 | 100.0 | 84.4 | 0.0 | 0.0 | 0.0 |
| miracl_indic te | 2.9 | 100.0 | 83.8 | 1.5 | 0.0 | 0.0 |
multilingual-e5-small minus bge-base-shipped on webfaq_eu alone, easy: +0.018 (+0.012 to +0.025)
multilingual-e5-small minus bge-base-shipped on webfaq_eu alone, hard: +0.074 (+0.059 to +0.090)
