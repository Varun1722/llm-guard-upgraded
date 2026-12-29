# Secrets (LLM Guard `Secrets`, bc-detect-secrets rules)

Numbers come from `results/secrets/report.md`, `results/secrets/parity.json`, `results/secrets/disagreements.md`. No real secret is printed anywhere: candidates are masked and the score files hold only counts. Nothing was validated against a live service.

### secrets 1: baseline and the real scanner
**Setup:** the real `Secrets` scanner from `.venv-llmguard` (`.tools/real_secrets.py`) is the baseline `detect-secrets`. For each text it calls `scan()` for the decision and runs the same detect-secrets configuration for offsets. Run over the whole synthetic set.
**Result:** `scan()` decision equals the offset run on 828/828 texts.
**Verdict:** pass.
**Why:** the baseline is the real scanner, not a re-implementation; only the offset step is mine.
**Next:** none.

### secrets 2: tools and test sets
**Setup:** Kingfisher 2.25.0 and Betterleaks 2.0.3 (official macOS arm64 release files in `.tools/`, sha256 checked against the release `multiple.intoto.jsonl` and `checksums.txt`; Kingfisher run with `--no-validate`, Betterleaks without `--validate`). cbx-secrets-detector-32M and 17M (`cbx_secrets.py` read first; plain local torch code, no remote code; one patch from my side: transformers 5.27 does not accept `device=` in `ModernBertRotaryEmbedding`, so my wrapper drops that argument). Sets: Ahmed et al. issue reports (Zenodo 19622962, test split; 700 secrets, 2,300 non-secrets sampled, seed 0, texts under 8,000 characters), and a synthetic set of 828 chat prompts: 20 kinds of random key in the real format, 13 kinds of look-alike (UUIDs, hashes, placeholders, env references, documented example values) and 300 ordinary chats, in en, de, fr, es, it, pt, nl. A tool flags a row when a finding overlaps its target. CredData: skipped. Cloning the 221 repositories outside the cbx training list passed 8.6 GB after four minutes (the limit was 5 GB), so I stopped. cbx was trained on the train split of the issue reports, so those numbers (†) never decide.
**Result:** test half, %:

| Tool | issue R | issue P | issue F1 | issue harmless flagged | synthetic R | synthetic P | synthetic F1 | synthetic harmless flagged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| detect-secrets (shipped) | 32.4 | 80.9 | 46.3 | 2.3 | 76.6 | 84.4 | 80.3 | 7.6 |
| kingfisher | 20.1 | 88.3 | 32.7 | 0.8 | 53.2 | 94.9 | 68.2 | 1.5 |
| betterleaks | 65.2 | 79.2 | 71.5 | 5.0 | 70.9 | 77.5 | 74.1 | 11.0 |
| cbx-32M | 90.6† | 95.9† | 93.2† | 1.1† | 70.2 | 73.9 | 72.0 | 13.3 |
| cbx-17M | 85.3† | 95.4† | 90.0† | 1.2† | 58.9 | 70.3 | 64.1 | 13.3 |

Difference to shipped (points, 95% interval) on sets without †: kingfisher recall -17.9 (-23.4 to -12.2), false alarms -3.8 (-5.6 to -2.1); betterleaks recall +13.5 (+8.5 to +18.6), false alarms +3.1 (+1.1 to +5.1); cbx-32M recall -6.4 (-15.6 to +2.8), false alarms +5.7 (+1.9 to +9.8) on synthetic only; cbx-17M recall -17.7 (-27.0 to -8.5), false alarms +5.7 (+1.9 to +9.5).
**Verdict:** fail for every candidate. Betterleaks gains recall but raises false alarms by more than 1 point; kingfisher is quieter but misses more; cbx has no clean evidence of a gain.
**Why:** on the issue reports cbx-32M is far ahead (F1 93.2 against 46.3), but that is the set its training data comes from. On my synthetic set, which it never saw, it is not better. Per kind, cbx catches database URLs, JWTs and private keys (100%) that detect-secrets misses (0%, 0%, 100%), and misses prefixed keys that rules find (GitHub 69%, Stripe 69%, OpenAI 75%, against 100%). It does not treat AWS access key IDs (`AKIA...`) as secrets by its own card, while detect-secrets does, which costs it 50% on that kind. All tools flag many hashes, UUIDs and request ids sitting next to a variable called key or token (cbx-32M 56 to 63%, detect-secrets 0 to 44%); my labelling of those as harmless is a judgement call. Non-English prompts: cbx-32M flags 30.0% of harmless Dutch rows, against 16.7% for detect-secrets.
**Next:** no candidate promoted.

### secrets 3: label check on disagreements
**Setup:** 20 rows per direction for detect-secrets against cbx-32M on both sets, masked (`results/secrets/disagreements.md`).
**Result:** issue reports: new only 211 rows (200 true secrets: auth tokens in URLs, OAuth tokens, passwords after "with the"), old only 27 rows (3 true secrets; the others are digests, a commit id, and example connection strings with passwords). Synthetic: new only 41 (19 true), old only 35 (28 true, mostly AWS access key IDs and prefixed tokens).
**Verdict:** labels look right on the issue reports; the synthetic AWS access key ID labels are debatable (cbx treats them as identifiers).
**Why:** the issue-report labels agree with what I could see in the masked contexts.
**Next:** the synthetic label for `aws_access_key` is left as a secret for all tools; without it cbx-32M's synthetic recall would be higher than reported here (not recomputed).

## Decision
**Old model (detect-secrets rules) stays.** Betterleaks recall +13.5 points (95% interval +8.5 to +18.6) comes with false alarms +3.1 (+1.1 to +5.1), which breaks the 1-point rule. cbx-32M's 93.2 F1 on the issue reports is on its own training distribution; on the unseen synthetic set it is below the old model on recall (70.2 against 76.6) and above on false alarms (13.3 against 7.6). CredData, the one independent set, was skipped for size. Speed was not measured.

## Weak points
- No independent set with real secrets: CredData was skipped (more than 5 GB), so cbx's strong issue-report result cannot be separated from its training data.
- The synthetic set is built by me, with 4 template wordings per language; random keys in a prefix format, and "look-alikes" next to key-like variable names were my labelling choice.
- Kingfisher and Betterleaks run on one file per text, in default rule sets, with live validation off, which lowers both.
- The issue-report sample is capped at 3,000 rows and holds real leaked secrets; its labels come from the authors.
- Non-English results come from 6 short templates per language, not natural chat.
