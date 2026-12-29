# Secrets (LLM Guard `Secrets`, bc-detect-secrets rules)

**Round 1 (entries secrets 1 to 3) and round 2 (entries secrets 4 to 7) follow. The decision at the end is the round 2 decision.**

Round 1 numbers come from `results/secrets/report_round1.md`, round 2 numbers from `results/secrets/report2.md`; also, `results/secrets/parity.json`, `results/secrets/disagreements.md`. No real secret is printed anywhere: candidates are masked and the score files hold only counts. Nothing was validated against a live service.

### secrets 1: baseline and the real scanner
**Setup:** the real `Secrets` scanner from `.venv-llmguard` (`.tools/real_secrets.py`) is the baseline `detect-secrets`. For each text it calls `scan()` for the decision and runs the same detect-secrets configuration for offsets. Run over the whole synthetic set.
**Result:** `scan()` decision equals the offset run on 828/828 texts.
**Verdict:** pass.
**Why:** the baseline is the real scanner, not a re-implementation; only the offset step is mine.
**Next:** none.

### secrets 2: tools and test sets
**Setup:** Kingfisher 2.25.0 and Betterleaks 2.0.3 (official macOS arm64 release files in `.tools/`, sha256 checked against the release `multiple.intoto.jsonl` and `checksums.txt`; Kingfisher run with `--no-validate`, Betterleaks without `--validate`). cbx-secrets-detector-32M and 17M (`cbx_secrets.py` read first; plain local torch code, no remote code; one patch from my side: transformers 5.27 does not accept `device=` in `ModernBertRotaryEmbedding`, so my wrapper drops that argument). Sets: Ahmed et al. issue reports (Zenodo 19622962, test split; 700 secrets, 2,300 non-secrets sampled, seed 0, texts under 8,000 characters), and a synthetic set of 828 chat prompts: 20 kinds of random key in the real format, 13 kinds of look-alike (UUIDs, hashes, placeholders, env references, documented example values) and 300 ordinary chats, in en, de, fr, es, it, pt, nl. A tool flags a row when a finding overlaps its target. CredData: skipped in round 1. Cloning all 221 repositories outside the cbx training list passed 8.6 GB after four minutes (the limit was 5 GB), so I stopped (round 2 uses a small sample). cbx was trained on the train split of the issue reports, so those numbers (†) never decide.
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

### Why a second round was needed
Round 1 had no independent set: CredData was skipped for size, the issue reports are cbx's own training distribution, and the synthetic set is my own. It also tested single tools only, although the rule engines miss different secrets, so a union of two tools could add recall cheaply. Round 2 adds a small CredData sample and all unions.

### secrets 4: CredData sample
**Setup:** Samsung's `download_data.py` and `obfuscate_creds.py` were read first. They fetch each repository shallow at the snapshot commit (`git fetch --depth 1`), copy only the files named in the metadata, and replace true secrets by obfuscated values with the scripts' own code. I imported those functions and ran them on a seeded random sample from the 221 repositories outside the cbx training list, one repository at a time, with git limited to 2 threads, a cap of 60 repositories and 2 GB, and a skip for repositories above 300 MB. Nothing from the clones was executed. Text = about 10 lines around one labelled line; label 1 = ground truth T, 0 = F or X; categories balanced round-robin; at most 1,500 rows per class; all rows of a repository in one half. The clones and copies were deleted afterwards.
**Result:** 21 repositories, 368 MB, 1,989 rows (489 secrets, 1,500 non-secrets; test half 308 and 1,032). The loop ended after 21 repositories, far below the caps; two repositories were skipped as larger than 300 MB. Repositories whose GitHub size lookup failed are skipped silently, so I assume the anonymous API rate limit emptied the pool early [inference; I did not log those failures]. Of the secret rows 154 are category UUID, 176 Password, 20 PEM private key; the rest are small categories.
**Verdict:** usable, but small: 21 repositories, so intervals are wide.
**Why:** CredData is the only set here with real code files and a human ground truth. cbx-secrets-detector was trained on 116 other repositories of this benchmark and on the issue-report train split (model card); I found no paper for it. The sample uses none of those 116 repositories, so cbx is not tested on a repository it saw, but it did learn the labelling style, so it is not fully independent either.
**Next:** score all tools; `scan()` equals the offset run on 1,989 of 1,989 CredData rows.

### secrets 5: all tools and all unions on the sample
**Setup:** same tools; unions flag a row when any part does; 10 pairs of five tools and the triple detect-secrets+kingfisher+betterleaks (a union counts as one tool). Sets that a part was trained on (issue reports for cbx) are left out of that system's averages. Dev choice rule: a system may only be chosen if on dev its false alarms stay within 1 point of detect-secrets on every clean set; among those, highest dev recall.
**Result:** test half, recall / false alarms (%): CredData: detect-secrets 11.7 / 2.1, kingfisher 6.5 / 0.2, betterleaks 34.7 / 8.9, cbx-32M 56.5 / 0.6, cbx-17M 51.0 / 0.5, detect-secrets+kingfisher 13.3 / 2.2. Synthetic: detect-secrets 76.6 / 7.6, detect-secrets+kingfisher 84.4 / 8.7, cbx-32M 70.2 / 13.3. Issue reports: detect-secrets 32.4 / 2.3, detect-secrets+kingfisher 42.2 / 2.8. Paired differences to detect-secrets (points, 95% interval), recall then false alarms:

| System | sets | recall | false alarms |
|---|---|---:|---:|
| detect-secrets+kingfisher | issue, synthetic, CredData | +6.4 (+4.6 to +8.5) | +0.6 (+0.2 to +1.1) |
| detect-secrets+betterleaks | issue, synthetic, CredData | +25.1 (+19.5 to +34.2) | +6.2 (+4.4 to +9.5) |
| betterleaks | issue, synthetic, CredData | +16.7 (+10.6 to +25.9) | +4.3 (+2.4 to +7.4) |
| kingfisher | issue, synthetic, CredData | -13.7 (-18.7 to -9.5) | -3.2 (-4.8 to -2.0) |
| cbx-32M | synthetic, CredData | +19.2 (+7.1 to +36.0) | +2.1 (-0.5 to +4.2) |
| kingfisher+cbx-32M | synthetic, CredData | +26.6 (+14.5 to +43.4) | +2.2 (-0.3 to +4.3) |
| detect-secrets+cbx-32M | synthetic, CredData | +29.3 (+17.7 to +45.3) | +4.3 (+2.7 to +6.1) |

**Verdict:** the union detect-secrets+kingfisher is the only system within about 1 point of false alarms with a recall interval above zero; its false-alarm interval reaches +1.1 and it flags 1.1 points more of the synthetic look-alike set (8.7 against 7.6). It fails the dev check: on dev its false alarms on the synthetic set are 11.5 against 9.4 for detect-secrets (+2.1), so the dev rule rejects it, and the only system the dev rule accepts is kingfisher alone, which loses recall. cbx-32M passes the accuracy clause (recall +19.2, +7.1 to +36.0) but not the false-alarm clause (+2.1 point estimate), and betterleaks unions fail clearly.
**Why:** on CredData the old rules find 11.7% of secrets, mostly private keys and token formats (PEM 100%, Password 4%, UUID 0%); cbx-32M finds passwords (94%) and SQL passwords, and betterleaks finds 59% of passwords but flags 8.9% of harmless snippets. Kingfisher adds little recall by itself (6.5%) but covers some URL credentials the old rules miss (union 89% against 44%). cbx's higher false alarms on the synthetic set come from hashes, UUIDs and request ids sitting next to key-like names (see round 1); on CredData it is the quietest tool (0.6%). Both observations hold for my labelling choices [guess about why].
**Next:** decide.

### secrets 6: label check on the CredData disagreements
**Setup:** categories where cbx-32M and the old rules differ (table in `report2.md`).
**Result:** 133 of the 308 test secrets are UUIDs; no tool except cbx-32M (11%) flags them. Samsung labels a UUID as T when it is used as a credential, but a UUID is the thing the cbx card says is not a secret, and I classed UUIDs in my synthetic set as harmless. I did not relabel: this is Samsung's ground truth, applied to all tools alike. Without the UUID category recall values rise for every tool (not recomputed).
**Verdict:** unclear for the UUID category.
**Why:** the benchmark and the cbx card disagree about UUIDs.
**Next:** no relabelling; mention in weak points.

## Decision
**Old model (detect-secrets rules) stays.** By the written rules and the dev choice, no system passes. The nearest candidates:
- detect-secrets+kingfisher: recall +6.4 points (95% interval +4.6 to +8.5), false alarms +0.6 (+0.2 to +1.1) on three sets. It passes the average test narrowly, fails the dev per-set check and has +1.1 on the synthetic look-alikes. It is the lowest-risk upgrade if the team accepts that; absolute recall on CredData stays low (13.3%).
- cbx-32M: recall +19.2 (+7.1 to +36.0), false alarms +2.1 (-0.5 to +4.2); on CredData alone 56.5% against 11.7% recall and 0.6% against 2.1% false alarms. It has the best real-code result but not an independent one (trained on 116 other CredData repositories) and more false alarms on chat look-alikes.
Speed was not measured, so the speed rule was not used.

## Weak points
- The CredData sample has only 21 repositories (368 MB), because the fetch loop ended early; the dev and test halves each hold a handful of repositories, and the 133 UUID rows dominate the secrets.
- cbx learned the labelling style of CredData from 116 other repositories; its CredData score is not independent.
- The synthetic set is my own; look-alikes next to key-like names are my judgement. The dev check (per-set, 1 point) is stricter than the macro-average test rule and was fixed after seeing round 1 numbers.
- Kingfisher and Betterleaks run on one file per text, default rules, live validation off.
- Issue-report labels and real leaked secrets: scanned offline only, never printed or validated.
- Non-English results come from six short templates per language.
