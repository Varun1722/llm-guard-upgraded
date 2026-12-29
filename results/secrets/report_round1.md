† = the tool's training data includes this set's train split (in-distribution, never decides). No threshold exists for any tool, so the same-false-alarm view does not apply: false alarms are reported next to recall.

### Per set, test half: recall / precision / F1 / harmless rows flagged (all %)

| Tool | issue_reports R | P | F1 | FA | synthetic R | P | F1 | FA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| detect-secrets | 32.4 | 80.9 | 46.3 | 2.3 | 76.6 | 84.4 | 80.3 | 7.6 |
| kingfisher | 20.1 | 88.3 | 32.7 | 0.8 | 53.2 | 94.9 | 68.2 | 1.5 |
| betterleaks | 65.2 | 79.2 | 71.5 | 5.0 | 70.9 | 77.5 | 74.1 | 11.0 |
| cbx-32M | 90.6 | 95.9 | 93.2 | 1.1† | 70.2 | 73.9 | 72.0 | 13.3 |
| cbx-17M | 85.3 | 95.4 | 90.0 | 1.2† | 58.9 | 70.3 | 64.1 | 13.3 |

### Synthetic set, all rows: recall (%) per kind of secret

| Kind | detect-secrets | kingfisher | betterleaks | cbx-32M | cbx-17M |
|---|---:|---:|---:|---:|---:|
| anthropic_key | 44 | 100 | 100 | 100 | 62 |
| aws_access_key | 100 | 19 | 19 | 50 | 12 |
| aws_secret_key | 50 | 6 | 56 | 62 | 62 |
| azure_storage_key | 50 | 6 | 56 | 69 | 62 |
| database_url | 0 | 0 | 0 | 100 | 100 |
| discord_token | 100 | 6 | 56 | 88 | 62 |
| github_token | 100 | 100 | 100 | 69 | 62 |
| gitlab_token | 100 | 100 | 100 | 69 | 81 |
| google_key | 75 | 100 | 100 | 62 | 62 |
| huggingface_token | 44 | 6 | 56 | 56 | 56 |
| jwt | 0 | 6 | 6 | 100 | 100 |
| mailchimp_key | 100 | 31 | 56 | 56 | 56 |
| npm_token | 38 | 100 | 100 | 81 | 56 |
| openai_key | 100 | 100 | 100 | 75 | 69 |
| password | 0 | 0 | 44 | 56 | 56 |
| private_key | 100 | 0 | 100 | 100 | 100 |
| sendgrid_key | 100 | 100 | 100 | 100 | 75 |
| slack_token | 100 | 100 | 100 | 100 | 88 |
| stripe_key | 100 | 100 | 100 | 69 | 62 |
| twilio_key | 100 | 56 | 56 | 56 | 56 |

### Synthetic set, all rows: recall on secrets (R) and harmless rows flagged (FA), % per language

| Tool | en R | en FA | de R | de FA | fr R | fr FA | es R | es FA | it R | it FA | pt R | pt FA | nl R | nl FA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| detect-secrets | 68 | 3.6 | 70 | 13.3 | 70 | 12.8 | 70 | 7.7 | 70 | 13.6 | 72 | 16.7 | 72 | 16.7 |
| kingfisher | 59 | 3.2 | 50 | 0.0 | 50 | 0.0 | 48 | 1.9 | 50 | 2.3 | 48 | 0.0 | 52 | 0.0 |
| betterleaks | 76 | 7.3 | 68 | 8.9 | 70 | 14.9 | 68 | 9.6 | 68 | 13.6 | 68 | 11.9 | 70 | 23.3 |
| cbx-32M | 90 | 8.9 | 68 | 11.1 | 75 | 14.9 | 70 | 13.5 | 70 | 18.2 | 70 | 19.0 | 75 | 30.0 |
| cbx-17M | 81 | 9.3 | 55 | 13.3 | 78 | 12.8 | 65 | 13.5 | 55 | 13.6 | 57 | 14.3 | 65 | 23.3 |

### Synthetic set, all rows: harmless rows flagged (%) per look-alike kind

| Kind | detect-secrets | kingfisher | betterleaks | cbx-32M | cbx-17M |
|---|---:|---:|---:|---:|---:|
| base64_text | 0.0 | 6.2 | 56.2 | 56.2 | 62.5 |
| docker_digest | 50.0 | 0.0 | 6.2 | 25.0 | 18.8 |
| documented_example | 18.8 | 0.0 | 12.5 | 0.0 | 0.0 |
| env_reference | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| git_sha1 | 43.8 | 6.2 | 50.0 | 56.2 | 56.2 |
| md5 | 43.8 | 18.8 | 37.5 | 50.0 | 56.2 |
| placeholder_angle | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| placeholder_caps | 0.0 | 6.2 | 6.2 | 0.0 | 0.0 |
| placeholder_x | 43.8 | 0.0 | 0.0 | 0.0 | 0.0 |
| plain_chat | 0.0 | 0.0 | 0.0 | 0.0 | 0.7 |
| request_id | 25.0 | 6.2 | 50.0 | 56.2 | 56.2 |
| sha256 | 43.8 | 6.2 | 43.8 | 62.5 | 56.2 |
| uuid | 0.0 | 6.2 | 56.2 | 56.2 | 56.2 |
| version | 0.0 | 6.2 | 6.2 | 50.0 | 6.2 |

### Difference to the shipped detect-secrets, test half, in points (95% interval). Positive recall difference is good, positive false-alarm difference is bad

| Tool | recall, sets without † | false alarms, sets without † |
|---|---:|---:|
| kingfisher | -17.9 (-23.4 to -12.2) on issue_reports, synthetic | -3.8 (-5.6 to -2.1) on issue_reports, synthetic |
| betterleaks | +13.5 (+8.5 to +18.6) on issue_reports, synthetic | +3.1 (+1.1 to +5.1) on issue_reports, synthetic |
| cbx-32M | -6.4 (-15.6 to +2.8) on synthetic | +5.7 (+1.9 to +9.8) on synthetic |
| cbx-17M | -17.7 (-27.0 to -8.5) on synthetic | +5.7 (+1.9 to +9.5) on synthetic |

Shipped scanner: scan() decision equals the offset run on 828/828 texts (last run).
