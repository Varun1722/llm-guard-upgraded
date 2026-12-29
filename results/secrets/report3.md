Mean false alarms of detect-secrets on dev, the budget: 4.76%


dev half

| System | issue_reports caught | flagged | synthetic caught | flagged | creddata caught | flagged | average caught, synthetic and creddata | creddata caught without UUIDs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| detect-secrets (old) | 34.6 | 2.7 | 79.5 | 9.1 | 21.5 | 0.4 | 50.5 | 24.4 |
| cbx-32M-score above 6.86 | 71.2 | 0.2 | 71.1 | 9.1 | 54.1 | 0.2 | 62.6 | 61.3 |
| kingfisher+cbx-32M-score above 6.86 | 73.7 | 0.9 | 84.2 | 9.1 | 57.5 | 0.2 | 70.8 | 65.0 |
| detect-secrets-formats+cbx-32M-score above 8.63 | 64.3 | 1.3 | 89.5 | 9.5 | 44.8 | 0.0 | 67.1 | 50.6 |
| detect-secrets-formats+kingfisher+cbx-32M-score above 8.69 | 65.7 | 1.7 | 92.1 | 9.5 | 43.6 | 0.0 | 67.9 | 49.4 |
| detect-secrets-formats+new-formats+cbx-32M-score above 8.63 | 65.1 | 1.3 | 92.1 | 9.5 | 44.8 | 0.0 | 68.4 | 50.6 |
| cbx-17M-score above 3.98 | 68.7 | 0.2 | 65.8 | 9.1 | 59.1 | 0.4 | 62.5 | 66.9 |
| kingfisher+cbx-17M-score above 3.98 | 72.0 | 1.0 | 84.2 | 9.1 | 63.5 | 0.4 | 73.9 | 71.9 |
| detect-secrets-formats+cbx-17M-score above 5.84 | 59.3 | 1.3 | 86.8 | 9.1 | 54.7 | 0.2 | 70.8 | 61.9 |
| detect-secrets-formats+kingfisher+cbx-17M-score above 6.07 | 58.7 | 1.7 | 92.1 | 9.1 | 52.5 | 0.2 | 72.3 | 59.4 |
| detect-secrets-formats+new-formats+cbx-17M-score above 5.84 | 60.4 | 1.3 | 92.6 | 9.1 | 54.7 | 0.2 | 73.7 | 61.9 |
| detect-secrets-formats | 11.9 | 1.2 | 72.1 | 2.8 | 13.3 | 0.0 | 42.7 | 15.0 |

test half

| System | issue_reports caught | flagged | synthetic caught | flagged | creddata caught | flagged | average caught, synthetic and creddata | creddata caught without UUIDs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| detect-secrets (old) | 32.4 | 2.3 | 85.2 | 7.5 | 11.7 | 2.1 | 48.4 | 20.6 |
| cbx-32M-score above 6.86 | 68.4 | 0.3 | 56.2 | 10.2 | 36.7 | 0.2 | 46.4 | 64.6 |
| kingfisher+cbx-32M-score above 6.86 | 72.0 | 1.0 | 81.5 | 10.6 | 38.3 | 0.4 | 59.9 | 67.4 |
| detect-secrets-formats+cbx-32M-score above 8.63 | 58.4 | 1.2 | 90.1 | 10.2 | 28.2 | 1.5 | 59.2 | 49.7 |
| detect-secrets-formats+kingfisher+cbx-32M-score above 8.69 | 62.2 | 1.7 | 95.7 | 10.6 | 29.5 | 1.5 | 62.6 | 52.0 |
| detect-secrets-formats+new-formats+cbx-32M-score above 8.63 | 59.0 | 1.2 | 95.7 | 10.2 | 28.2 | 1.5 | 62.0 | 49.7 |
| cbx-17M-score above 3.98 | 62.8 | 0.8 | 53.1 | 10.6 | 41.2 | 0.5 | 47.2 | 72.6 |
| kingfisher+cbx-17M-score above 3.98 | 67.8 | 1.5 | 83.3 | 11.0 | 42.9 | 0.7 | 63.1 | 75.4 |
| detect-secrets-formats+cbx-17M-score above 5.84 | 55.8 | 1.3 | 87.0 | 9.0 | 30.8 | 1.5 | 58.9 | 54.3 |
| detect-secrets-formats+kingfisher+cbx-17M-score above 6.07 | 56.6 | 1.7 | 95.7 | 9.0 | 30.5 | 1.6 | 63.1 | 53.7 |
| detect-secrets-formats+new-formats+cbx-17M-score above 5.84 | 56.6 | 1.3 | 95.7 | 9.0 | 30.8 | 1.5 | 63.3 | 54.3 |
| detect-secrets-formats | 10.9 | 1.0 | 79.0 | 2.7 | 7.8 | 1.3 | 43.4 | 13.7 |

Test half, difference to detect-secrets on synthetic and creddata, points (95% interval). Issue reports are cbx training data and never decide.

| System | caught | false alarms |
|---|---:|---:|
| cbx-32M-score above 6.86 | -2.0 (-11.5 to +11.4) | +0.4 (-2.0 to +2.3) |
| kingfisher+cbx-32M-score above 6.86 | +11.5 (+1.9 to +25.1) | +0.7 (-1.7 to +2.6) |
| detect-secrets-formats+cbx-32M-score above 8.63 | +10.7 (+5.0 to +19.5) | +1.0 (-0.8 to +2.7) |
| detect-secrets-formats+kingfisher+cbx-32M-score above 8.69 | +14.2 (+7.8 to +23.8) | +1.2 (-0.7 to +3.0) |
| detect-secrets-formats+new-formats+cbx-32M-score above 8.63 | +13.5 (+7.5 to +22.4) | +1.0 (-0.8 to +2.7) |
| cbx-17M-score above 3.98 | -1.3 (-11.5 to +13.5) | +0.7 (-1.8 to +2.8) |
| kingfisher+cbx-17M-score above 3.98 | +14.7 (+3.9 to +29.9) | +1.0 (-1.4 to +3.0) |
| detect-secrets-formats+cbx-17M-score above 5.84 | +10.5 (+3.4 to +21.5) | +0.4 (-1.2 to +2.0) |
| detect-secrets-formats+kingfisher+cbx-17M-score above 6.07 | +14.7 (+7.3 to +25.9) | +0.5 (-1.2 to +2.1) |
| detect-secrets-formats+new-formats+cbx-17M-score above 5.84 | +14.8 (+7.5 to +25.8) | +0.4 (-1.2 to +2.0) |
| detect-secrets-formats | -5.0 (-8.7 to -2.8) | -2.8 (-4.4 to -1.5) |
