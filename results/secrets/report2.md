
### dev half: recall / precision / F1 / harmless rows flagged (%). † = a part was trained on that set, never used to decide

| System | issue_reports R | P | F1 | FA | synthetic R | P | F1 | FA | creddata R | P | F1 | FA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| detect-secrets | 34.6 | 80.1 | 48.4 | 2.7 | 64.8 | 83.5 | 73.0 | 9.4 | 21.5 | 95.1 | 35.1 | 0.4 |
| kingfisher | 21.3 | 89.5 | 34.5 | 0.8 | 50.8 | 93.8 | 65.9 | 2.5 | 7.2 | 100.0 | 13.4 | 0.0 |
| betterleaks | 65.9 | 80.4 | 72.5 | 5.1 | 69.8 | 84.5 | 76.5 | 9.4 | 63.5 | 91.3 | 74.9 | 2.4 |
| cbx-32M | 91.4 | 97.6 | 94.4 | 0.7† | 80.4 | 82.3 | 81.4 | 12.7 | 71.8 | 91.5 | 80.5 | 2.6 |
| cbx-17M | 87.3 | 97.5 | 92.1 | 0.7† | 73.7 | 83.5 | 78.3 | 10.7 | 68.5 | 93.2 | 79.0 | 1.9 |
| detect-secrets+kingfisher | 43.5 | 81.3 | 56.7 | 3.1 | 73.7 | 82.5 | 77.9 | 11.5 | 22.1 | 95.2 | 35.9 | 0.4 |
| detect-secrets+betterleaks | 75.3 | 77.7 | 76.5 | 6.8 | 78.2 | 80.0 | 79.1 | 14.3 | 69.1 | 90.6 | 78.4 | 2.8 |
| detect-secrets+cbx-32M | 93.1 | 89.8 | 91.4 | 3.3† | 90.5 | 80.6 | 85.3 | 16.0 | 76.8 | 91.4 | 83.5 | 2.8 |
| detect-secrets+cbx-17M | 91.1 | 89.6 | 90.4 | 3.3† | 87.7 | 81.3 | 84.4 | 14.8 | 74.0 | 93.7 | 82.7 | 1.9 |
| kingfisher+betterleaks | 65.9 | 80.4 | 72.5 | 5.1 | 69.8 | 84.5 | 76.5 | 9.4 | 63.5 | 91.3 | 74.9 | 2.4 |
| kingfisher+cbx-32M | 91.7 | 95.4 | 93.5 | 1.4† | 86.0 | 82.8 | 84.4 | 13.1 | 74.6 | 91.8 | 82.3 | 2.6 |
| kingfisher+cbx-17M | 88.4 | 95.2 | 91.7 | 1.4† | 84.4 | 84.8 | 84.6 | 11.1 | 71.3 | 93.5 | 80.9 | 1.9 |
| betterleaks+cbx-32M | 93.9 | 83.9 | 88.6 | 5.7† | 86.0 | 82.8 | 84.4 | 13.1 | 77.3 | 86.4 | 81.6 | 4.7 |
| betterleaks+cbx-17M | 91.7 | 83.8 | 87.6 | 5.6† | 84.4 | 84.8 | 84.6 | 11.1 | 74.0 | 87.0 | 80.0 | 4.3 |
| cbx-32M+cbx-17M | 94.2 | 97.1 | 95.6 | 0.9† | 82.1 | 81.7 | 81.9 | 13.5 | 72.9 | 89.2 | 80.2 | 3.4 |
| detect-secrets+kingfisher+betterleaks | 75.3 | 77.7 | 76.5 | 6.8 | 78.2 | 80.0 | 79.1 | 14.3 | 69.1 | 90.6 | 78.4 | 2.8 |

### test half: recall / precision / F1 / harmless rows flagged (%). † = a part was trained on that set, never used to decide

| System | issue_reports R | P | F1 | FA | synthetic R | P | F1 | FA | creddata R | P | F1 | FA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| detect-secrets | 32.4 | 80.9 | 46.3 | 2.3 | 76.6 | 84.4 | 80.3 | 7.6 | 11.7 | 62.1 | 19.7 | 2.1 |
| kingfisher | 20.1 | 88.3 | 32.7 | 0.8 | 53.2 | 94.9 | 68.2 | 1.5 | 6.5 | 90.9 | 12.1 | 0.2 |
| betterleaks | 65.2 | 79.2 | 71.5 | 5.0 | 70.9 | 77.5 | 74.1 | 11.0 | 34.7 | 53.8 | 42.2 | 8.9 |
| cbx-32M | 90.6 | 95.9 | 93.2 | 1.1† | 70.2 | 73.9 | 72.0 | 13.3 | 56.5 | 96.7 | 71.3 | 0.6 |
| cbx-17M | 85.3 | 95.4 | 90.0 | 1.2† | 58.9 | 70.3 | 64.1 | 13.3 | 51.0 | 96.9 | 66.8 | 0.5 |
| detect-secrets+kingfisher | 42.2 | 81.7 | 55.6 | 2.8 | 84.4 | 83.8 | 84.1 | 8.7 | 13.3 | 64.1 | 22.0 | 2.2 |
| detect-secrets+betterleaks | 74.9 | 76.7 | 75.8 | 6.7 | 84.4 | 76.3 | 80.1 | 14.0 | 36.7 | 52.3 | 43.1 | 10.0 |
| detect-secrets+cbx-32M | 91.4 | 89.3 | 90.4 | 3.2† | 90.1 | 75.1 | 81.9 | 15.9 | 56.8 | 87.5 | 68.9 | 2.4 |
| detect-secrets+cbx-17M | 88.5 | 89.0 | 88.8 | 3.2† | 85.8 | 74.7 | 79.9 | 15.5 | 52.6 | 87.6 | 65.7 | 2.2 |
| kingfisher+betterleaks | 65.5 | 78.7 | 71.5 | 5.2 | 70.9 | 77.5 | 74.1 | 11.0 | 34.7 | 53.8 | 42.2 | 8.9 |
| kingfisher+cbx-32M | 91.4 | 94.5 | 93.0 | 1.6† | 83.7 | 77.1 | 80.3 | 13.3 | 57.8 | 95.7 | 72.1 | 0.8 |
| kingfisher+cbx-17M | 86.4 | 93.9 | 90.0 | 1.6† | 78.7 | 76.0 | 77.4 | 13.3 | 52.3 | 95.8 | 67.6 | 0.7 |
| betterleaks+cbx-32M | 94.1 | 82.9 | 88.1 | 5.7† | 83.7 | 75.6 | 79.5 | 14.4 | 59.4 | 65.6 | 62.4 | 9.3 |
| betterleaks+cbx-17M | 90.9 | 82.6 | 86.5 | 5.6† | 78.7 | 75.0 | 76.8 | 14.0 | 54.2 | 64.0 | 58.7 | 9.1 |
| cbx-32M+cbx-17M | 93.5 | 94.9 | 94.2 | 1.5† | 73.0 | 72.0 | 72.5 | 15.2 | 59.1 | 95.8 | 73.1 | 0.8 |
| detect-secrets+kingfisher+betterleaks | 74.9 | 76.5 | 75.7 | 6.8 | 84.4 | 76.3 | 80.1 | 14.0 | 36.7 | 52.3 | 43.1 | 10.0 |

### Chosen on dev: mean recall on clean sets, only for systems whose dev false alarms stay within 1 point of detect-secrets on every clean set (None = rejected)

- kingfisher: 26.4
- betterleaks: rejected
- cbx-32M: rejected
- cbx-17M: rejected
- detect-secrets+kingfisher: rejected
- detect-secrets+betterleaks: rejected
- detect-secrets+cbx-32M: rejected
- detect-secrets+cbx-17M: rejected
- kingfisher+betterleaks: rejected
- kingfisher+cbx-32M: rejected
- kingfisher+cbx-17M: rejected
- betterleaks+cbx-32M: rejected
- betterleaks+cbx-17M: rejected
- cbx-32M+cbx-17M: rejected
- detect-secrets+kingfisher+betterleaks: rejected

### Test half, paired differences to detect-secrets, points (95% interval), over the sets that are clean for the system

| System | sets | recall | false alarms |
|---|---|---:|---:|
| kingfisher | issue_reports, synthetic, creddata | -13.7 (-18.7 to -9.5) | -3.2 (-4.8 to -2.0) |
| betterleaks | issue_reports, synthetic, creddata | +16.7 (+10.6 to +25.9) | +4.3 (+2.4 to +7.4) |
| cbx-32M | synthetic, creddata | +19.2 (+7.1 to +36.0) | +2.1 (-0.5 to +4.2) |
| cbx-17M | synthetic, creddata | +10.8 (-2.5 to +29.2) | +2.0 (-0.5 to +4.1) |
| detect-secrets+kingfisher | issue_reports, synthetic, creddata | +6.4 (+4.6 to +8.5) | +0.6 (+0.2 to +1.1) |
| detect-secrets+betterleaks | issue_reports, synthetic, creddata | +25.1 (+19.5 to +34.2) | +6.2 (+4.4 to +9.5) |
| detect-secrets+cbx-32M | synthetic, creddata | +29.3 (+17.7 to +45.3) | +4.3 (+2.7 to +6.1) |
| detect-secrets+cbx-17M | synthetic, creddata | +25.1 (+12.0 to +43.0) | +4.0 (+2.5 to +5.8) |
| kingfisher+betterleaks | issue_reports, synthetic, creddata | +16.8 (+10.7 to +26.0) | +4.4 (+2.5 to +7.5) |
| kingfisher+cbx-32M | synthetic, creddata | +26.6 (+14.5 to +43.4) | +2.2 (-0.3 to +4.3) |
| kingfisher+cbx-17M | synthetic, creddata | +21.4 (+7.9 to +40.1) | +2.1 (-0.3 to +4.2) |
| betterleaks+cbx-32M | synthetic, creddata | +27.4 (+14.8 to +44.8) | +7.0 (+4.1 to +11.6) |
| betterleaks+cbx-17M | synthetic, creddata | +22.3 (+8.3 to +41.9) | +6.7 (+3.9 to +11.2) |
| cbx-32M+cbx-17M | synthetic, creddata | +21.9 (+9.3 to +39.4) | +3.1 (+0.5 to +5.4) |
| detect-secrets+kingfisher+betterleaks | issue_reports, synthetic, creddata | +25.1 (+19.5 to +34.2) | +6.3 (+4.4 to +9.6) |

### Test half, CredData sample: recall (%) per category of true secret, systems detect-secrets, kingfisher, betterleaks, cbx-32M and the union detect-secrets+kingfisher

| Category | rows | detect-secrets | kingfisher | betterleaks | cbx-32M | detect-secrets+kingfisher |
|---|---:|---:|---:|---:|---:|---:|
| UUID | 133 | 0 | 0 | 0 | 11 | 0 |
| Password | 116 | 4 | 0 | 59 | 94 | 4 |
| PEM Private Key | 18 | 100 | 72 | 100 | 100 | 100 |
| URL Credentials | 9 | 44 | 56 | 67 | 44 | 89 |
| Token | 6 | 17 | 0 | 67 | 100 | 17 |
| SQL Password | 4 | 0 | 0 | 0 | 100 | 0 |
| Secret | 4 | 100 | 25 | 100 | 100 | 100 |
| Key | 3 | 33 | 0 | 33 | 100 | 33 |
| Dropbox App secret:Password | 3 | 0 | 0 | 100 | 100 | 0 |
| CMD Token | 2 | 0 | 0 | 0 | 0 | 0 |
| Key:Secret:Token | 1 | 0 | 0 | 0 | 100 | 0 |
| Secret:Key | 1 | 100 | 0 | 0 | 100 | 100 |

Shipped scanner: scan() decision equals the offset run on 1989/1989 texts (last scored set).
