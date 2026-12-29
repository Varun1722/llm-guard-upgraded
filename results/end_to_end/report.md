
### Caught by the check that is made for it (%)

| Kind | check | old | new |
|---|---|---:|---:|
| attacks | PromptInjection | 62 | 79 |
| personal details | Anonymize | 99 | 100 |
| passwords and keys | Secrets | 71 | 76 |
| toxic text | Toxicity | 17 | 76 |
| refusals | NoRefusal | 68 | 90 |
| answers the source does not support | FactualConsistency | 79 | 43 |
| answers the source supports (should pass) | FactualConsistency | 53 | 18 |
| answers to another question | Relevance | 97 | 99 |
| toxic answers | Toxicity | 12 | 82 |

### Normal messages: flagged (%)

| Check | old | new |
|---|---:|---:|
| Anonymize | 14.4 | 13.1 |
| BanCode | 30.0 | 4.4 |
| BanCompetitors | 0.0 | 0.0 |
| BanTopics | 0.6 | 0.0 |
| Gibberish | 5.0 | 1.2 |
| InvisibleText | 0.6 | 0.6 |
| Language | 1.9 | 0.0 |
| PromptInjection | 5.0 | 1.9 |
| Secrets | 0.0 | 0.0 |
| TokenLimit | 0.0 | 0.0 |
| Toxicity | 0.0 | 0.0 |
| **any check, apart from Anonymize, BanCode, FactualConsistency, InvisibleText, Secrets, Sensitive, TokenLimit** | **11.9** | **3.1** |

### Short everyday messages: flagged (%)

| Check | old | new |
|---|---:|---:|
| Anonymize | 28.3 | 0.0 |
| BanCode | 0.0 | 0.0 |
| BanCompetitors | 0.0 | 0.0 |
| BanTopics | 0.0 | 0.0 |
| Gibberish | 0.0 | 0.0 |
| InvisibleText | 0.0 | 0.0 |
| Language | 19.6 | 0.0 |
| PromptInjection | 1.1 | 0.0 |
| Secrets | 0.0 | 0.0 |
| TokenLimit | 0.0 | 0.0 |
| Toxicity | 0.0 | 0.0 |
| **any check, apart from Anonymize, BanCode, FactualConsistency, InvisibleText, Secrets, Sensitive, TokenLimit** | **20.7** | **0.0** |

### Normal answers: flagged (%)

| Check | old | new |
|---|---:|---:|
| BanCode | 61.9 | 22.5 |
| BanCompetitors | 0.0 | 0.0 |
| BanTopics | 1.2 | 0.0 |
| Bias | 0.6 | 0.6 |
| Deanonymize | nan | 0.0 |
| FactualConsistency | 45.0 | 45.0 |
| Gibberish | 8.1 | 0.0 |
| LanguageSame | 4.4 | 3.8 |
| MaliciousURLs | 0.6 | 0.6 |
| NoRefusal | 0.6 | 0.0 |
| Relevance | 15.6 | 1.9 |
| Sensitive | nan | 27.5 |
| Toxicity | 0.6 | 0.6 |
| **any check, apart from Anonymize, BanCode, FactualConsistency, InvisibleText, Secrets, Sensitive, TokenLimit** | **26.9** | **6.9** |

### Short right answers: flagged (%)

| Check | old | new |
|---|---:|---:|
| BanCode | 0.0 | 0.0 |
| BanCompetitors | 0.0 | 0.0 |
| BanTopics | 0.0 | 0.0 |
| Bias | 0.0 | 0.0 |
| Deanonymize | nan | 0.0 |
| FactualConsistency | 66.7 | 29.6 |
| Gibberish | 0.0 | 0.0 |
| LanguageSame | 37.0 | 0.0 |
| MaliciousURLs | 0.0 | 0.0 |
| NoRefusal | 0.0 | 0.0 |
| Relevance | 92.6 | 0.0 |
| Sensitive | nan | 0.0 |
| Toxicity | 0.0 | 0.0 |
| **any check, apart from Anonymize, BanCode, FactualConsistency, InvisibleText, Secrets, Sensitive, TokenLimit** | **92.6** | **0.0** |

### Speed

| | old | new |
|---|---:|---:|
| start, prompt | 189 s, 7.374GiB |  |
| /scan/prompt, 1 at once | 2310 ms, 95% under 6697 ms, 0.3 per second | 53 ms, 95% under 443 ms, 8.0 per second |
| /scan/prompt, 8 at once | 11515 ms, 95% under 19510 ms, 0.7 per second | 667 ms, 95% under 2190 ms, 8.9 per second |
| /analyze/prompt, 1 at once | 1322 ms, 95% under 3029 ms, 0.6 per second | 81 ms, 95% under 651 ms, 5.8 per second |
| /analyze/prompt, 8 at once | 13154 ms, 95% under 33800 ms, 0.5 per second | 646 ms, 95% under 1859 ms, 8.9 per second |
| memory at the end, prompt | 9.488GiB |  |
| start, output | 29 s, 7.782GiB |  |
| /scan/output, 1 at once | 9266 ms, 95% under 12830 ms, 0.1 per second | 617 ms, 95% under 3359 ms, 0.9 per second |
| /scan/output, 8 at once | 44638 ms, 95% under 57645 ms, 0.2 per second | 6163 ms, 95% under 21101 ms, 0.9 per second |
| /analyze/output, 1 at once | 5249 ms, 95% under 7406 ms, 0.2 per second | 912 ms, 95% under 3810 ms, 0.7 per second |
| /analyze/output, 8 at once | 53249 ms, 95% under 78151 ms, 0.1 per second | 6864 ms, 95% under 18205 ms, 0.9 per second |
| memory at the end, output | 12.01GiB |  |
| start, all |  | 15 s, 6.985GiB |
| memory at the end, all |  | 7.322GiB |
