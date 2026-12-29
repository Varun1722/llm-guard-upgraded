# Malicious URLs (LLM Guard `MaliciousURLs`)

Numbers come from `results/urls/report.md`, `results/urls/audit.md`, `results/urls/parity.json`, `results/urls/disagreements.md`. No URL was opened, fetched or resolved.

### urls 1: does the wrapper match the real scanner?
**Setup:** DunnBC22/codebert-base-Malicious_URLs is deleted from Hugging Face (repository not found), so both the real scanner (`.tools/real_urls.py`, `optimum` loaded from `.tools/pylib`) and my wrapper use ProtectAI/codebert-base-Malicious_URLs-onnx at the scanner's pinned revision. 123 texts: URLs inside sentences, bullet lists, bare URLs, texts without a URL, `ftp://` and `www.` only. The scanner extracts URLs with its own regex, takes the highest of phishing, defacement and malware, and blocks above 0.5.
**Result:** 123/123 decisions equal (7 blocked). Log: `.cache/verify/urls.parity.log`.
**Verdict:** pass.
**Why:** same model file, 128 tokens, same extraction pattern. Only URLs starting with `http://` or `https://` are ever seen by the scanner.
**Next:** `codebert-shipped` is the baseline. All models get `https://` added when a URL has no scheme (main), and the variants "scheme removed" and "as in data" are in the report.

### urls 2: shortcut audit
**Setup:** share of URLs with a scheme, a path, `www.` and a query per class, and the accuracy of a rule fitted on the dev half over those four features (`results/urls/audit.md`). The PhiUSIIL regex (`^https://www\.[^/?#]+$` means harmless) is also scored.
**Result:** every URL in every set has a scheme. Harmless / malicious share with a path: GramBeddings 81 / 87, pirocheto 63 / 82, FineWeb 100. `www.`: GramBeddings 43 / 13, pirocheto 64 / 20. Best 4-feature rule on the test half: GramBeddings 0.634, pirocheto 0.743. PhiUSIIL: 0% of harmless URLs have a path, rule 0.819, regex 0.996 (a probe only).
**Verdict:** pass for GramBeddings and pirocheto (weak shortcuts, a rule reaches 63 to 74%); fail for PhiUSIIL, kept as a probe.
**Why:** `www.` is the one feature that separates the classes, and only mildly.
**Next:** the three non-probe sets are used; FineWeb pages with full paths are the false-alarm set.

### urls 3: all models
**Setup:** attack sets GramBeddings test (1,200 per class, URLs also in train removed), pirocheto test (1,000 per class), OpenPhish feed (300 fresh phishing URLs, fetched 2026-12-24; URLhaus needs an Auth-Key since October 2026, so not used). Harmless sets: GramBeddings and pirocheto harmless halves, FineWeb (1,000 English pages, one per domain), FineWeb2 (100 each for de, fr, es, it, pt, nl). Threshold: 1% of harmless dev URLs (the FineWeb dev half for OpenPhish). Training overlap: bastion-url saw pirocheto train; ngram-lr was trained here on GramBeddings train only (alpha chosen on GramBeddings dev); urlbert-v4 shares its Kaggle data with the shipped model; kmack trained on kmack/Phishing_urls (overlap with the test sets unknown).
**Result:** caught (%) at 1% false alarms, test half:

| Model | average | GramBeddings | pirocheto | OpenPhish |
|---|---:|---:|---:|---:|
| codebert-shipped | 18.6 | 1.9 | 3.8 | 50.0 |
| urlbert-v4 | 0.0 | 0.0 | 0.0 | 0.0 |
| kmack | 74.1 | 64.8 | 79.4 | 78.0 |
| bastion-url | 79.3 | 57.3 | 91.1 | 89.4 |
| ngram-lr | 68.3 | 95.7 | 73.0 | 36.4 |

Difference to shipped, using only sets the model did not train on (95% interval): kmack +55.5 (+52.4 to +58.7), bastion-url +47.4 (+42.7 to +52.0) on GramBeddings and OpenPhish, ngram-lr +27.8 (+21.0 to +34.7) on pirocheto and OpenPhish, urlbert-v4 -18.6 (-21.5 to -15.7).
Harmless URLs flagged (%) at the OpenPhish threshold: FineWeb English shipped 0.8, kmack 0.8, bastion 2.9, ngram 0.8; FineWeb2 (six languages) shipped 0.3, kmack 2.6, bastion 8.5, ngram 0.7, urlbert-v4 2.3. Per language bastion-url reaches 19.6% on Portuguese.
**Verdict:** ngram-lr passes the written rule, kmack and bastion-url fail the false-alarm clause on non-English pages (more than 1 point above shipped), urlbert-v4 fails.
**Why:** the shipped model is weak on these sets at any threshold: its AUC is 0.38 to 0.39 on GramBeddings and pirocheto (below chance), so it was trained on data whose harmless and malicious URLs look different from these (Kaggle set). It does catch 50% of fresh OpenPhish URLs. urlbert-v4, trained on the same Kaggle data, scores every URL with `https://` as phishing (default threshold flags 98% of harmless GramBeddings URLs, 91.6% of FineWeb); its card examples reproduce exactly here, so it is not a bug. With the scheme removed it is below chance (AUC 0.21 to 0.34). The Kaggle training data seems to have scheme-less harmless URLs [guess from the behaviour].
**Next:** check scheme sensitivity (urls 4).

### urls 4: scheme added or removed
**Setup:** same models, URL with scheme added (main), scheme removed, or as in the data (identical to "added", every URL has a scheme).
**Result:** caught (%) at 1% false alarms, average of three sets: shipped 18.6 / 0.0, kmack 74.1 / 48.4, bastion-url 79.3 / 77.3, ngram-lr 68.3 / 63.5, urlbert-v4 0.0 / 0.0. Probe PhiUSIIL at default thresholds, scheme removed, harmless flagged: kmack 73.2%, bastion 41.0%, ngram 1.2%, shipped 2.0%.
**Verdict:** informational.
**Why:** the shipped model loses all its catches once the scheme is dropped; kmack and urlbert are the most scheme-sensitive.
**Next:** none; the scanner only sees `http(s)://` URLs, so "scheme added" stays the main setting.

### urls 5: label check on the disagreements
**Setup:** URL strings where bastion-url and the shipped model disagree (`results/urls/disagreements.md`; strings only, `http` written `hxxp`).
**Result:** OpenPhish: 52 only-new flags, all fresh phishing by construction (e.g. brand-name look-alike hosts); no only-old flags. pirocheto: 439 only-new, 433 malicious; 5 only-old, all harmless-looking (github, msdn, ietf). GramBeddings: 331 only-new (322 malicious), 9 only-old (3 malicious). Several "harmless" new-only rows look like labelling noise (odd paths on small domains); I could not check them without opening them, which is forbidden.
**Verdict:** unclear for the harmless labels in GramBeddings and pirocheto; the feed labels are not human-reviewed.
**Why:** noise this size (under 3% of rows) cannot explain differences of 50 points.
**Next:** no relabelling.

## Decision
By the written rule, **ngram-lr (character 1 to 5-gram logistic regression trained on GramBeddings train) is the only passing model**: +27.8 points (95% interval +21.0 to +34.7) on pirocheto and OpenPhish, and no false-alarm increase above 1 point on the sets it counts for (FineWeb2 0.7% against 0.3%, pirocheto 0.2% against 1.0%). With the GramBeddings threshold, which is a set it was trained on, it flags 1.8% of FineWeb against 0.2% for the old model. This is a weak win: on fresh OpenPhish it catches 36.4% against the old model's 50.0%, and the whole gain comes from the old model being below chance on pirocheto and GramBeddings. kmack (+55.5, +52.4 to +58.7) and bastion-url are more accurate but flag 2.6% and 8.5% of non-English harmless URLs, so they do not pass without a written reason. If a team accepts about 2.6% false alarms on non-English URLs, kmack is the better model. Both urlbert-v4 and the old model show strong scheme sensitivity.

## Weak points
- The old model is built for the URLs of LLM output, not for feed URLs; none of the sets reflects that use, and the harmless sets are crawl pages, not model citations.
- Only English malicious URLs exist; the multilingual claim rests on harmless pages only. No Indian-language URL set.
- Labels come from feeds. The harmless rows in GramBeddings and pirocheto could not be checked.
- kmack and bastion-url training data may overlap GramBeddings (merged corpora); unknown.
- OpenPhish has 300 URLs from one day; its half has about 150, so its intervals are wide.
- Speed was not measured; ngram-lr is far cheaper than any transformer here [guess].
