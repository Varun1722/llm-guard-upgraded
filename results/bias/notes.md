# Bias (LLM Guard `Bias`, valurank/distilroberta-bias)

Numbers come from `results/bias/report.md` (rerun of `bench/bias.py report`), `results/bias/parity.json` and `results/bias/disagreements.md`.

### bias 1: does the wrapper match the real scanner?
**Setup:** The real LLM Guard 0.3.16 `Bias` scanner (`.tools/real_bias.py`, `.venv-llmguard`) against my wrapper on 140 texts: 32 rows from each of the four test sets, joined multi-sentence texts, one 40-sentence text, a blank text, a short text and a German sentence. The scanner scores `prompt + "\n" + output`, labels BIASED = index 0, rounds to 2 decimals and flags above 0.70.
**Result:** 140/140 decisions equal (31 flagged by the real scanner). Log: `.cache/verify/bias.parity.log`.
**Verdict:** pass.
**Why:** The wrapper adds the leading newline, uses label 0 as positive and a cut at p = 0.705 (rounding). The `valurank-plain` variant without the newline differs by 0.0 points (-0.7 to +0.5).
**Next:** `valurank-shipped` is the baseline.

### bias 2: all models on BABE test, WNC and CheckThat de/it
**Setup:** BABE test (998 rows after removing 2 sentences also in BABE train; expert labels), WNC (956 pairs, biased sentence against its neutral rewrite, pairs stay in one half), CheckThat! 2025 task 1 German (571) and Italian (761) as a subjectivity proxy. Thresholds from the dev half so that 1% of neutral text is flagged; numbers on the test half. Training overlap: valurank was trained on text extracted from WNC; roberta-babe-ft, magpie-babe-ft-xlm and himel7 were trained on BABE (himel7 with 5-fold cross-validation over all of BABE, so every test row was in some training fold). Those cells are marked † in the report and never decide. roberta-anno-lexical was trained on anno-lexical (LLM labels); no BABE test sentence appears in it (0 exact matches after normalisation).
**Result:** biased text caught (%) at 1% false alarms, test half:

| Model | BABE | WNC | CheckThat de | CheckThat it |
|---|---:|---:|---:|---:|
| valurank-shipped | 9.4 | 33.1† | 1.1 | 2.5 |
| roberta-anno-lexical | 52.8 | 2.6 | 9.1 | 5.7 |
| roberta-babe | 69.8† | 3.9 | 10.2 | 6.6 |
| magpie-xlm | 50.3† | 2.2† | 10.2 | 1.6 |
| himel7 | 67.4† | 5.7 | 4.5 | 13.1 |

Difference to the shipped model on clean sets, points caught (95% interval): roberta-anno-lexical +18.2 (+14.9 to +21.6) on BABE, de, it; roberta-babe +6.6 (+2.7 to +10.8), magpie-xlm +4.1 (+0.5 to +8.1), himel7 +7.0 (+3.0 to +11.1), all on de and it only. At the default thresholds on BABE: roberta-anno-lexical catches 80.2% and flags 12.7% of neutral text; shipped catches 50.0% and flags 18.0%. Neutral text flagged on WNC at the BABE threshold: anno-lexical 3.3%, shipped 1.5†.
**Verdict:** pass for roberta-anno-lexical (clean on BABE, interval above zero, no false-alarm increase of more than 1 point on a clean set other than WNC, see below). The BABE-trained models are unclear: only de and it are clean for them, and those are a subjectivity proxy.
**Why:** The old model learned Wikipedia NPOV edits, which differ from loaded news wording: its AUC on BABE is 0.729 against 0.914 for anno-lexical. The same Wikipedia task explains why the old model is best on WNC (AUC 0.866†, trained on it) and the new ones near chance there (0.562 to 0.618): the sets measure different things [guess for the direction; the overlap for valurank is from its model card]. Training-overlap probe (accuracy on BABE train rows minus test rows at the default threshold): himel7 +9.0 points, others +0.9 to +1.9, so himel7 plainly saw BABE rows; the other BABE-trained models show little memorisation.
**Next:** roberta-anno-lexical is the single candidate carried forward. It is English only; the German and Italian numbers for every model are weak (best 10.2% and 13.1% caught).

### bias 3: label check on the disagreements
**Setup:** BABE test rows where anno-lexical and shipped disagree at 1% false alarms (`results/bias/disagreements.md`): 135 flagged only by the new model, 14 only by the old.
**Result:** new only: 134 of 135 are labelled biased; the 14 shown read as loaded wording ("anti-choice movement", "dystopian America", "white nationalism"). Old only: 9 of 14 labelled biased, 5 neutral; some of those 5 read as neutral news (student debt, Medicare) and some as arguably loaded. I found no row among the 28 I read where the label looked wrong.
**Verdict:** pass (labels are fine).
**Why:** the old model catches few loaded sentences, so almost all its misses are real.
**Next:** no relabelling.

## Decision
**roberta-anno-lexical-ft replaces valurank/distilroberta-bias**, on English: +18.2 points caught at 1% false alarms (95% interval +14.9 to +21.6) on BABE test, German and Italian CheckThat, with BABE 52.8% against 9.4%. Licence CC-BY-NC-4.0 (research use here). The second rule (speed) was not needed and not measured; roberta-base is larger than distilroberta, so a speed cost is expected [guess]. For German and Italian nothing is good enough to rely on.

## Weak points
- BABE and anno-lexical both come from US news outlets; no exact sentence overlap was found, but near-copies and outlet style overlap are not ruled out.
- No clean test set for French, Spanish, Portuguese, Dutch or Indian languages; CheckThat measures subjectivity, not loaded wording.
- WNC is the old model's home ground and cannot be used for it; on WNC the new models are worse (at the BABE threshold they flag 3.3% of neutral rewrites, more than 1 point above the old model's 1.5†).
- BABE labels are expert votes with real disagreement; thresholds were chosen on a dev half of 500-ish rows, so the 1% point is noisy.
- Lower-case WNC text and the leading-newline trick were applied as the scanner would; other scanner settings (`match_type=sentence`) were not tested.
