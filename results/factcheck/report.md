
### dev: AUROC among answers of the same source and similar length. Average of halueval_qa, frank, seahorse. Brackets: trained on this set

| Model | average | halueval_qa | frank | seahorse | halueval_sum | psiloqa | ragtruth |
|---|---:|---:|---:|---:|---:|---:|---:|
| deberta-nli-shipped | 0.661 | 0.742 | 0.589 | 0.651 | 0.651 | 0.796 | 0.603 |
| hhem-2.1 | 0.726 | 0.750 | 0.697 | 0.730 | 0.546 | 0.801 |  |
| horizon-small | 0.725 | 0.785 | 0.683 | 0.707 | 0.558 | 0.899 |  |
| horizon-base | 0.740 | 0.749 | 0.749 | 0.721 | 0.568 | 0.897 |  |
| lettuce-mmbert | 0.760 | 0.832 | 0.752 | 0.697 | 0.487 | (0.907) |  |
| tamarillo-small | 0.718 | 0.721 | 0.700 | 0.733 | 0.522 | (0.943) |  |
| tamarillo-base | 0.758 | 0.764 | 0.757 | 0.754 | 0.542 | (0.950) |  |
| lettuce-mmbert+tamarillo-base | 0.775 | 0.804 | 0.771 | 0.749 | 0.518 | 0.959 |  |
| horizon-base+tamarillo-base | 0.765 | 0.763 | 0.769 | 0.762 | 0.562 | 0.934 |  |
| deberta-nli-best |  | 0.444 | 0.583 |  |  | 0.768 |  |
| minicheck-t5l |  | 0.771 |  |  |  |  |  |

### dev: unsupported caught / supported flagged (%), one limit per model that flags 5% on the development half

| Model | average | halueval_qa | frank | seahorse | halueval_sum | psiloqa | ragtruth | limit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deberta-nli-shipped | 17.6 / 4.9 | 17.7 / 4.5 | 27.0 / 6.7 | 8.1 / 3.6 | 11.0 / 3.6 | 39.3 / 14.0 | 1.4 / 2.7 | 5.980 |
| hhem-2.1 | 33.5 / 4.9 | 38.0 / 4.2 | 44.7 / 4.6 | 17.8 / 5.9 | 9.0 / 7.4 | 69.5 / 34.9 |  | 2.375 |
| horizon-small | 28.1 / 5.0 | 33.5 / 4.7 | 25.8 / 3.1 | 25.1 / 7.0 | 12.9 / 9.0 | 66.6 / 16.3 |  | 2.351 |
| horizon-base | 23.7 / 5.0 | 29.0 / 7.7 | 22.5 / 1.9 | 19.7 / 5.4 | 9.6 / 7.1 | 75.7 / 34.9 |  | 4.175 |
| lettuce-mmbert | 28.5 / 5.0 | 50.4 / 6.9 | 24.9 / 2.7 | 10.2 / 5.4 | 16.2 / 16.2 | (68.5 / 9.3) |  | 1.849 |
| tamarillo-small | 27.0 / 5.0 | 37.5 / 6.6 | 34.8 / 4.0 | 8.6 / 4.4 | 7.7 / 12.3 | (67.5 / 2.3) |  | 2.400 |
| tamarillo-base | 32.9 / 5.0 | 46.7 / 6.9 | 41.0 / 3.4 | 11.1 / 4.6 | 13.2 / 14.5 | (70.1 / 2.3) |  | 2.301 |
| lettuce-mmbert+tamarillo-base | 33.1 / 4.9 | 54.1 / 6.1 | 35.6 / 3.4 | 9.7 / 5.4 | 13.7 / 13.7 | 74.1 / 4.7 |  | 0.885 |
| horizon-base+tamarillo-base | 30.2 / 4.9 | 42.0 / 6.9 | 31.6 / 2.7 | 17.0 / 5.2 | 11.2 / 9.9 | 80.7 / 23.3 |  | 1.017 |

### dev: unsupported caught / supported flagged (%), one limit per model that flags 10% on the development half

| Model | average | halueval_qa | frank | seahorse | halueval_sum | psiloqa | ragtruth | limit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deberta-nli-shipped | 29.7 / 10.0 | 26.9 / 7.9 | 41.2 / 12.8 | 21.0 / 9.3 | 17.3 / 6.3 | 53.8 / 27.9 | 3.5 / 4.7 | 5.178 |
| hhem-2.1 | 43.5 / 9.9 | 49.3 / 10.8 | 52.7 / 8.4 | 28.6 / 10.6 | 15.3 / 12.9 | 83.9 / 44.2 |  | 1.436 |
| horizon-small | 41.3 / 9.9 | 50.4 / 11.3 | 38.7 / 6.1 | 34.8 / 12.4 | 22.2 / 15.3 | 84.4 / 25.6 |  | 1.170 |
| horizon-base | 39.5 / 10.0 | 49.1 / 15.8 | 38.8 / 4.0 | 30.7 / 10.1 | 18.6 / 14.2 | 87.8 / 41.9 |  | 2.662 |
| lettuce-mmbert | 42.7 / 10.0 | 70.2 / 16.6 | 40.0 / 4.6 | 17.8 / 8.8 | 27.1 / 23.6 | (77.5 / 20.9) |  | 1.190 |
| tamarillo-small | 40.4 / 10.0 | 51.5 / 13.5 | 50.4 / 10.5 | 19.4 / 5.9 | 16.4 / 20.8 | (80.7 / 16.3) |  | 1.696 |
| tamarillo-base | 47.3 / 10.0 | 62.8 / 15.8 | 57.1 / 6.9 | 21.8 / 7.2 | 24.1 / 23.0 | (83.1 / 16.3) |  | 1.452 |
| lettuce-mmbert+tamarillo-base | 47.4 / 10.0 | 66.2 / 15.6 | 54.9 / 5.7 | 21.0 / 8.8 | 25.5 / 24.4 | 84.2 / 20.9 |  | 0.555 |
| horizon-base+tamarillo-base | 45.7 / 10.0 | 58.0 / 16.9 | 49.1 / 4.8 | 29.9 / 8.2 | 23.0 / 17.3 | 90.3 / 34.9 |  | 0.603 |

### dev: unsupported caught / supported flagged (%), one limit per model that flags 20% on the development half

| Model | average | halueval_qa | frank | seahorse | halueval_sum | psiloqa | ragtruth | limit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deberta-nli-shipped | 47.4 / 19.9 | 43.5 / 16.1 | 58.7 / 23.9 | 39.9 / 19.8 | 35.1 / 16.4 | 71.0 / 44.2 | 8.5 / 8.4 | 3.881 |
| hhem-2.1 | 59.4 / 19.9 | 61.7 / 26.9 | 67.3 / 13.8 | 49.1 / 19.1 | 24.4 / 24.4 | 93.7 / 48.8 |  | 0.184 |
| horizon-small | 57.0 / 20.0 | 69.9 / 25.6 | 54.9 / 12.4 | 46.1 / 21.9 | 34.2 / 26.6 | 93.8 / 53.5 |  | -0.221 |
| horizon-base | 61.7 / 19.9 | 72.6 / 33.0 | 59.6 / 7.8 | 52.8 / 19.1 | 36.2 / 27.1 | 96.8 / 44.2 |  | 0.682 |
| lettuce-mmbert | 55.5 / 19.9 | 81.8 / 36.9 | 55.5 / 8.4 | 29.4 / 14.4 | 39.5 / 39.5 | (84.8 / 25.6) |  | 0.543 |
| tamarillo-small | 57.1 / 20.0 | 65.2 / 26.4 | 66.8 / 17.8 | 39.4 / 15.7 | 34.0 / 34.0 | (92.3 / 27.9) |  | 0.656 |
| tamarillo-base | 65.8 / 19.9 | 76.5 / 31.9 | 72.5 / 11.1 | 48.5 / 16.8 | 48.2 / 39.2 | (94.7 / 32.6) |  | -0.011 |
| lettuce-mmbert+tamarillo-base | 62.8 / 20.0 | 81.5 / 35.4 | 67.7 / 9.4 | 39.1 / 15.2 | 45.2 / 39.7 | 92.6 / 32.6 |  | 0.170 |
| horizon-base+tamarillo-base | 63.0 / 20.0 | 73.1 / 31.9 | 68.3 / 9.2 | 47.7 / 18.8 | 41.1 / 32.1 | 96.3 / 41.9 |  | 0.055 |

### test: AUROC among answers of the same source and similar length. Average of halueval_qa, frank, seahorse. Brackets: trained on this set

| Model | average | halueval_qa | frank | seahorse | halueval_sum | psiloqa | ragtruth |
|---|---:|---:|---:|---:|---:|---:|---:|
| deberta-nli-shipped | 0.668 | 0.702 | 0.631 | 0.670 | 0.638 | 0.783 | 0.590 |
| hhem-2.1 | 0.721 | 0.719 | 0.735 | 0.708 | 0.562 | 0.748 |  |
| horizon-small | 0.704 | 0.788 | 0.665 | 0.660 | 0.548 | 0.806 |  |
| horizon-base | 0.736 | 0.740 | 0.766 | 0.703 | 0.560 | 0.821 |  |
| lettuce-mmbert | 0.764 | 0.838 | 0.772 | 0.683 | 0.522 | (0.828) |  |
| tamarillo-small | 0.721 | 0.738 | 0.721 | 0.705 | 0.511 | (0.868) |  |
| tamarillo-base | 0.760 | 0.773 | 0.773 | 0.734 | 0.541 | (0.863) |  |
| lettuce-mmbert+tamarillo-base | 0.779 | 0.820 | 0.794 | 0.722 | 0.535 | 0.865 |  |
| horizon-base+tamarillo-base | 0.761 | 0.764 | 0.785 | 0.733 | 0.559 | 0.867 |  |
| deberta-nli-best |  | 0.399 | 0.644 |  |  | 0.733 |  |
| minicheck-t5l |  | 0.759 |  |  |  |  |  |

### test: unsupported caught / supported flagged (%), one limit per model that flags 5% on the development half

| Model | average | halueval_qa | frank | seahorse | halueval_sum | psiloqa | ragtruth | limit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deberta-nli-shipped | 19.6 / 4.7 | 18.6 / 3.2 | 32.0 / 6.3 | 8.2 / 4.4 | 13.5 / 2.9 | 46.8 / 25.5 | 1.5 / 1.9 | 5.980 |
| hhem-2.1 | 32.6 / 4.0 | 31.8 / 4.3 | 50.0 / 3.9 | 16.1 / 3.9 | 8.3 / 5.7 | 70.8 / 49.1 |  | 2.375 |
| horizon-small | 26.6 / 5.8 | 31.5 / 4.0 | 28.7 / 5.7 | 19.5 / 7.7 | 13.2 / 6.2 | 63.6 / 32.7 |  | 2.351 |
| horizon-base | 22.1 / 4.5 | 28.0 / 8.9 | 23.3 / 0.6 | 15.0 / 3.9 | 9.4 / 5.5 | 75.7 / 41.8 |  | 4.175 |
| lettuce-mmbert | 30.0 / 4.5 | 51.5 / 4.9 | 28.4 / 2.4 | 10.0 / 6.4 | 16.9 / 14.8 | (69.3 / 16.4) |  | 1.849 |
| tamarillo-small | 30.0 / 5.8 | 39.6 / 7.8 | 41.6 / 6.0 | 8.7 / 3.6 | 9.6 / 10.6 | (69.0 / 9.1) |  | 2.400 |
| tamarillo-base | 34.1 / 3.9 | 46.9 / 5.9 | 45.2 / 2.7 | 10.3 / 3.0 | 14.3 / 10.9 | (69.9 / 7.3) |  | 2.301 |
| lettuce-mmbert+tamarillo-base | 34.0 / 3.7 | 50.1 / 4.9 | 40.2 / 2.4 | 11.6 / 3.9 | 14.3 / 14.0 | 75.4 / 10.9 |  | 0.885 |
| horizon-base+tamarillo-base | 29.8 / 4.1 | 39.9 / 7.8 | 35.6 / 1.5 | 14.0 / 3.0 | 12.2 / 9.6 | 79.2 / 21.8 |  | 1.017 |

### test: unsupported caught / supported flagged (%), one limit per model that flags 10% on the development half

| Model | average | halueval_qa | frank | seahorse | halueval_sum | psiloqa | ragtruth | limit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deberta-nli-shipped | 29.7 / 9.6 | 25.1 / 7.0 | 47.3 / 12.6 | 16.6 / 9.1 | 21.8 / 5.7 | 56.5 / 36.4 | 2.6 / 3.9 | 5.178 |
| hhem-2.1 | 42.8 / 7.9 | 41.0 / 10.0 | 60.1 / 6.6 | 27.4 / 7.2 | 14.3 / 12.5 | 85.1 / 60.0 |  | 1.436 |
| horizon-small | 39.2 / 11.7 | 45.3 / 11.6 | 42.6 / 9.9 | 29.8 / 13.5 | 22.6 / 14.3 | 81.4 / 49.1 |  | 1.170 |
| horizon-base | 37.7 / 9.5 | 44.2 / 17.5 | 42.6 / 3.0 | 26.1 / 8.0 | 22.1 / 13.0 | 87.8 / 60.0 |  | 2.662 |
| lettuce-mmbert | 42.8 / 10.4 | 66.8 / 17.8 | 43.8 / 3.3 | 17.7 / 10.2 | 28.3 / 24.2 | (77.8 / 23.6) |  | 1.190 |
| tamarillo-small | 41.7 / 10.3 | 51.5 / 13.2 | 58.4 / 10.2 | 15.3 / 7.5 | 19.7 / 17.7 | (81.9 / 14.5) |  | 1.696 |
| tamarillo-base | 46.4 / 9.6 | 58.8 / 15.4 | 61.7 / 5.4 | 18.7 / 8.0 | 25.7 / 20.8 | (84.0 / 21.8) |  | 1.452 |
| lettuce-mmbert+tamarillo-base | 47.1 / 10.4 | 64.7 / 15.9 | 58.4 / 5.7 | 18.2 / 9.7 | 28.8 / 24.7 | 86.9 / 21.8 |  | 0.555 |
| horizon-base+tamarillo-base | 43.4 / 9.4 | 51.2 / 15.9 | 55.4 / 3.6 | 23.5 / 8.6 | 23.4 / 16.9 | 90.8 / 47.3 |  | 0.603 |

### test: unsupported caught / supported flagged (%), one limit per model that flags 20% on the development half

| Model | average | halueval_qa | frank | seahorse | halueval_sum | psiloqa | ragtruth | limit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deberta-nli-shipped | 49.0 / 21.0 | 38.5 / 14.3 | 66.5 / 30.0 | 42.0 / 18.8 | 38.4 / 15.6 | 73.5 / 52.7 | 8.5 / 10.5 | 3.881 |
| hhem-2.1 | 58.7 / 19.4 | 55.3 / 25.6 | 73.4 / 14.4 | 47.5 / 18.2 | 27.3 / 19.7 | 92.6 / 70.9 |  | 0.184 |
| horizon-small | 55.8 / 21.8 | 63.6 / 25.9 | 60.7 / 16.2 | 43.3 / 23.2 | 33.5 / 26.2 | 93.6 / 61.8 |  | -0.221 |
| horizon-base | 59.9 / 19.2 | 66.8 / 29.4 | 66.8 / 7.2 | 45.9 / 21.0 | 37.9 / 28.1 | 95.3 / 70.9 |  | 0.682 |
| lettuce-mmbert | 54.4 / 18.8 | 80.9 / 33.4 | 56.5 / 6.3 | 25.9 / 16.6 | 39.0 / 35.8 | (87.2 / 27.3) |  | 0.543 |
| tamarillo-small | 58.6 / 19.1 | 68.2 / 23.5 | 74.5 / 17.4 | 33.2 / 16.6 | 36.1 / 33.2 | (92.1 / 32.7) |  | 0.656 |
| tamarillo-base | 65.3 / 21.1 | 75.2 / 29.9 | 76.7 / 12.3 | 44.1 / 21.0 | 50.4 / 36.9 | (95.7 / 50.9) |  | -0.011 |
| lettuce-mmbert+tamarillo-base | 61.7 / 19.3 | 79.8 / 31.3 | 71.9 / 9.6 | 33.5 / 17.1 | 46.5 / 36.6 | 93.8 / 41.8 |  | 0.170 |
| horizon-base+tamarillo-base | 63.9 / 19.4 | 73.3 / 29.4 | 74.5 / 10.2 | 43.8 / 18.5 | 42.6 / 32.5 | 96.7 / 67.3 |  | 0.055 |

LLM Guard at its own limit, caught / flagged on the test half: {'halueval_qa': '77.1 / 49.3', 'frank': '93.4 / 72.7', 'seahorse': '85.5 / 62.2', 'halueval_sum': '77.9 / 55.3', 'psiloqa': '95.1 / 78.2', 'ragtruth': '43.9 / 50.0'}

### SEAHORSE by language, test half: AUROC, then caught / flagged at the 10% limit

| Model | en | de | es |
|---|---:|---:|---:|
| deberta-nli-shipped | 0.606, 16 / 12 | 0.711, 13 / 3 | 0.703, 22 / 13 |
| hhem-2.1 | 0.626, 34 / 12 | 0.806, 22 / 7 | 0.696, 27 / 3 |
| horizon-small | 0.569, 34 / 22 | 0.675, 15 / 9 | 0.754, 44 / 10 |
| horizon-base | 0.625, 24 / 11 | 0.753, 15 / 8 | 0.742, 42 / 5 |
| lettuce-mmbert | 0.622, 39 / 28 | 0.733, 5 / 1 | 0.698, 9 / 3 |
| tamarillo-small | 0.604, 30 / 18 | 0.775, 5 / 2 | 0.748, 12 / 3 |
| tamarillo-base | 0.632, 35 / 22 | 0.794, 6 / 2 | 0.791, 16 / 1 |
| lettuce-mmbert+tamarillo-base | 0.632, 39 / 28 | 0.786, 4 / 1 | 0.759, 12 / 1 |
| horizon-base+tamarillo-base | 0.640, 28 / 17 | 0.788, 11 / 5 | 0.785, 34 / 4 |

### Difference to the old model on the test half (95% interval), average of halueval_qa, frank, seahorse

| Model | AUROC | caught at the 10% limit, points | supported flagged at it, points |
|---|---:|---:|---:|
| hhem-2.1 | +0.053 (+0.024 to +0.084) | +13.2 (+10.1 to +16.2) | -1.7 (-4.3 to +0.9) |
| horizon-small | +0.036 (+0.006 to +0.068) | +9.6 (+6.6 to +12.7) | +2.1 (-0.9 to +5.0) |
| horizon-base | +0.069 (+0.039 to +0.101) | +8.0 (+4.9 to +11.2) | -0.1 (-2.7 to +2.6) |
| lettuce-mmbert | +0.096 (+0.064 to +0.129) | +13.1 (+10.0 to +16.2) | +0.9 (-1.9 to +3.6) |
| tamarillo-small | +0.054 (+0.025 to +0.085) | +12.1 (+9.1 to +15.1) | +0.7 (-2.1 to +3.5) |
| tamarillo-base | +0.092 (+0.064 to +0.122) | +16.7 (+13.9 to +19.7) | +0.0 (-2.5 to +2.6) |
| lettuce-mmbert+tamarillo-base | +0.111 (+0.080 to +0.142) | +17.4 (+14.5 to +20.4) | +0.8 (-1.7 to +3.4) |
| horizon-base+tamarillo-base | +0.093 (+0.064 to +0.125) | +13.7 (+10.8 to +16.7) | -0.2 (-2.9 to +2.4) |
