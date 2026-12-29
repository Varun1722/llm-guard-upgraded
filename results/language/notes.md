# Language identification (LLM Guard scanner Language)

Shipped: papluca/xlm-roberta-base-language-detection (20 languages). Scanner rule: block when the top label is not an allowed language and its confidence is at least 0.6.

## Setup
- Models: papluca-shipped, Horizon-Labs language-detection-small, PleIAs/CommonLingua, fastText lid.176, GlotLID v4 (cis-lmu/glotlid, model_v4.bin, 746 MB), Lingua.
- Sets (all with a dev half for thresholds and a test half for results): massive (MASSIVE utterances), short (short utterances), sib200 (arXiv 2309.07445), wili (WiLI-2018). Labels come from the dataset makers (human or Wikipedia language tags).
- The real LLM Guard 0.3.16 scanner gives the same block decision as our scoring rule on 450 of 450 checks (`.cache/verify/language.match.log`). GPU and CPU give the same labels (`device_check.txt`).
- Report: `python bench/language.py report`.

## Results (test half)
- The seven deciding languages (en de fr es it pt nl): accuracy 93.3 shipped, 94.6 GlotLID, 94.4 fastText, 94.2 Lingua, 89.8 Horizon, 62.3 CommonLingua. Differences of GlotLID, fastText and Lingua to the shipped model are within the 95% interval.
- Caught at 1% of allowed text flagged (scanner view, threshold from dev): shipped 56.1, GlotLID 90.6, fastText 92.9, Horizon 85.5, Lingua 85.7. Difference to shipped: +34.5 (+32.4 to +36.6) for GlotLID. GlotLID flags 0.2% of allowed text, shipped 1.7%.
- At the default 0.6 threshold: shipped catches 51.6% and flags 1.5% of allowed text; GlotLID catches 94.0% and flags 0.2%.
- Indian languages: the shipped model has no Bengali, Tamil, Telugu, Marathi and the like; it answers 0% on them and calls them Urdu, Bulgarian, Swahili. GlotLID: Indian-language accuracy 96 to 100% on massive, sib200 and wili (89.6% on the short set); Horizon is close behind; fastText misses Bhojpuri and Maithili; Lingua misses 8 of the 23 languages.
- Languages unknown to the shipped model: GlotLID 85.8 to 99.0% accuracy over the four sets.

## Disagreements read by hand
I read 21 random rows where GlotLID (threshold 0.742) and the shipped model (0.508) decide differently, both directions (the test half has only 9 such allowed-language rows in the sample I drew: 8 flagged only by the shipped model, 1 only by GlotLID, short French "jouons" scored as another language at 0.93, a real GlotLID error); the shipped model's flags are mostly one or two word Spanish/Dutch/English texts called Swahili, Hindi or Urdu at confidence 0.65 to 0.98. One WiLI "Italian" row is a list of Turkish names, a label error in the set, not a model error. Of the 12 foreign-language rows, all are caught only by GlotLID (Romanian, Swedish, Galician, Basque, Czech, Mongolian, Icelandic, Welsh) and its labels are right. Label noise is rare (one in 21, in a set that adds noise to every model equally) and does not change the decision.

## Decision
Replace papluca with GlotLID v4 (fastText format, runs on CPU, no GPU needed). Use its top label and confidence with the threshold 0.74 or higher, or the default 0.6 (the two give almost the same results). fastText lid.176 is an equal fallback with a smaller footprint but misses Bhojpuri and Maithili and needs a lower threshold (0.24), which is less stable. Do not use CommonLingua: it fails on short text. Caveat: very short texts (under 20 characters) remain at 80 to 85% accuracy for every model.
