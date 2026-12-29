# Malicious URLs (LLM Guard `MaliciousURLs`)

**Round 1 (entries urls 1 to 5) and round 2 (entries urls 6 to 9) follow. The decision at the end is the round 2 decision.**

Round 1 numbers come from `results/urls/report_round1.md`, round 2 numbers from `results/urls/report2.md`; also, `results/urls/audit.md`, `results/urls/parity.json`, `results/urls/disagreements.md`. No URL was opened, fetched or resolved.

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

### Why a second round was needed
Round 1 set the threshold per attack set, and for OpenPhish from English pages only. A deployed scanner has one threshold, and that choice made bastion-url fail on non-English pages (8.5%) and ngram-lr win only by the old model being below chance on two sets. OpenPhish was also the only fresh set (about 150 test rows). Round 2 uses one threshold per model, a second fresh set, and combinations.

### urls 6: one threshold per model
**Setup:** threshold = the strictest 1% point over the dev halves of `fineweb` and `fineweb_multi` (every model, including the old one). Harmless halves of GramBeddings and pirocheto are reported at that threshold.
**Result:** test half, caught % (GramBeddings / pirocheto / OpenPhish) and harmless pages flagged % (FineWeb / FineWeb2):
shipped 9.4 / 15.1 / 50.0, 0.8 / 0.3; kmack 68.8 / 53.6 / 50.8, 0.0 / 0.0; bastion-url 84.0 / 81.9† / 68.9, 0.6 / 0.3; ngram-lr 91.8† / 79.6 / 36.4, 0.8 / 0.7; urlbert-v4 0.0 everywhere, 0.0 / 1.0. Harmless GramBeddings / pirocheto halves flagged: shipped 4.0 / 4.8, kmack 2.5 / 0.4, bastion-url 7.3 / 0.6, ngram-lr 0.5 / 0.6.
**Verdict:** pass for bastion-url on pages (its round 1 failure came from the English-only threshold); unclear for its 7.3% on harmless GramBeddings URLs (3.3 points above the old model, but those are bare homepages and the old model's own rate there is 4.0%).
**Why:** one strict threshold removes the non-English false alarms (bastion-url Portuguese 19.6% in round 1, now 0.0%). Per-language page flags are at most 1.8% (bastion-url de), except ngram-lr 3.3% on Spanish (2 of 60 rows).
**Next:** build a fresh set, then try combinations.

### urls 7: fresh phishing links
**Setup:** `fresh_phish`: links in the Phishing.Database `phishing-links-ACTIVE` list (MIT licence) at commit 8220afb (2026-12-21) that are not in the commit of 2026-10-02, plus a second OpenPhish fetch (2026-12-24). The "NEW-today" lists in that project were last updated in December 2025 and are not recent, so I used the diff of the ACTIVE list instead. 1,447 new links existed; I kept 773 (at most 3 per domain, none in another set; 509 from Phishing.Database, 264 from OpenPhish; test half 389). Never opened or fetched.
**Result:** old model 28.3% caught on its test half; kmack 23.9%, bastion-url 35.5%, ngram-lr 20.1%. 31% of these links have a path and 17% start with `www.`; FineWeb pages all have a path.
**Verdict:** informational: even the best model catches only 35.5% at one threshold.
**Why:** many fresh links are bare domains (69%), which look like harmless homepages [guess], and the harmless page sets all have paths, so a path is itself a weak signal. Recency is limited: links first listed after 2026-10-02 are newer than every candidate except Project-Bastion (created 2026-11-29, trained on older corpora: pirocheto and fed-phishing-urls).
**Next:** use it as a set that no model was trained on.

### urls 8: combinations
**Setup:** parts bastion-url, kmack, ngram-lr. "Mean": each score scaled on dev (zero at its own page threshold, unit = spread of its dev scores), averaged, threshold from dev pages at 1%. "Either": each part gets a stricter threshold (1% divided by the number of parts) and the system flags when any part does. Choice on dev only: highest dev catch on OpenPhish and fresh_phish (clean for all parts) among systems with dev page false alarms at most 1.5%. A system is only judged on sets none of its parts was trained on (bastion-url: pirocheto; ngram-lr: GramBeddings; kmack unknown).
**Result:** the dev choice is the mean of all three (dev catch 73.2 / 44.3). Test half, difference to the old model with its 95% interval, over the clean sets: mean of three +19.3 (+13.8 to +24.6) on OpenPhish and fresh_phish; mean bastion-url+kmack +37.4 (+34.0 to +40.8) on GramBeddings, OpenPhish, fresh; bastion-url alone +33.6 (+30.0 to +37.2); kmack alone +23.6 (+20.3 to +26.9); ngram-lr alone +14.2 (+8.9 to +19.4). The "either" systems add nothing over their best part (for example three-way "either" +2.7, -3.8 to +8.7). Chosen system at the shared threshold: caught 73.5% on OpenPhish and 43.4% on fresh; harmless flagged 0.6% FineWeb, 0.3% FineWeb2, 3.1% GramBeddings harmless, 0.6% pirocheto harmless (old model 0.8, 0.3, 4.0, 4.8); per language at most 1.7% (Spanish, 1 of 60 rows).
**Verdict:** pass for the three-way mean (interval above zero, false alarms not above the old model's by more than 1 point on pages or harmless halves; the one 1.7% Spanish cell is a single row).
**Why:** the scores of the parts are fairly independent, so averaging helps; "either" with stricter thresholds loses what each part gains. Comparison across systems is uneven: the chosen system is judged on two clean sets, while bastion-url alone and the pair with kmack are judged on three and look better there (+33.6, +37.4) [dev did not choose them because dev selection used OpenPhish and fresh only].
**Next:** report the chosen system's misses.

### urls 9: what the chosen system misses
**Setup:** test half rows below the threshold.
**Result:** 220 of 389 fresh links missed (16% of missed links have a path, 51% of caught links have a path); OpenPhish 35 of 132 missed; GramBeddings 34 of 576; pirocheto 42 of 496.
**Verdict:** informational.
**Why:** it misses bare-domain phishing hosts, where the URL alone carries little information [guess].
**Next:** none.

## Decision
**Replace the old model with the mean of bastion-url, kmack and ngram-lr scores (one threshold, strictest 1% point on harmless page sets, set on dev).** Gain +19.3 points (95% interval +13.8 to +24.6) on the two sets no part was trained on (OpenPhish, fresh links), with harmless pages flagged 0.6% and 0.3% against 0.8% and 0.3% for the old model. Catch rates stay low on fresh links (43.4%). It runs three models per URL; speed was not measured, so the second rule (speed) is not used. If one model is wanted, bastion-url alone (+33.6, +30.0 to +37.2 on GramBeddings, OpenPhish, fresh) is the simplest choice, but it flags 7.3% of harmless GramBeddings URLs.

## Weak points
- The old model is built for URLs inside model output; no set matches that use. Harmless sets are crawled pages, not citations.
- Fresh links: no date per link, only "added after 2026-10-02"; Project-Bastion's training cut-off is not known exactly. Many of them are bare domains while all harmless pages have paths.
- Only English malicious URLs; no Indian-language set.
- Harmless labels in GramBeddings and pirocheto could not be checked without opening URLs.
- kmack and bastion-url training overlap with GramBeddings is unknown.
- Dev choice used two sets, so it favoured the three-way mean over simpler systems that look as good or better on test.
