# Gibberish (LLM Guard scanner Gibberish)

Shipped: madhurjindal/autonlp-Gibberish-Detector-492513457 (4 classes: clean, noise, word salad, mild gibberish). The scanner flags when the score, rounded to 2 decimals, is above 0.97.

## Setup
- Sets: gcg_llama31 (arXiv 2506.12880: 600 harmful instructions, each with and without a GCG adversarial suffix), gcg_harmeval (HarmEval questions, with and without a GCG suffix, 550 pairs), built (8 languages: 40 SIB-200 sentences each with four kinds of junk: keyboard mash, random letters, shuffled words, repeated junk, in the language's own letters; plus 150 code snippets, 100 maths lines and 100 JSON objects as clean text). Labels follow from the construction. The Tamarillo models trained on the dataset behind gcg_llama31, so that set is shown but never decides; the deciding sets are gcg_harmeval and built.
- Models: shipped, shipped summed over windows (madhur-sum), Tamarillo small / small-en / tiny-en (Tamarillo/gibberish-noise-guard-*), Qwen2.5-0.5B perplexity (whole text, and the worst 16-token window).
- One threshold per model from dev, set so that about 1% of clean text is flagged, averaged over clean kinds (the questions, English, other European, Hindi, code, maths, JSON).
- The real LLM Guard 0.3.16 Gibberish scanner agrees with our shipped scoring on 150 of 150 decisions (`.cache/verify/gibberish.match.log`).
- Report: `python bench/gibberish.py report`.

## Results (test half)
- Gibberish caught at 1% clean text flagged (gcg_llama31 / gcg_harmeval / built average / deciding average): shipped 40.2 / 45.8 / 61.7 / 53.8; Tamarillo small 53.4 / 73.9 / 65.8 / 69.8; small-en 92.6 / 98.4 / 86.4 / 92.4; tiny-en 80.4 / 90.9 / 72.0 / 81.4; Qwen perplexity 99.7 / 98.8 / 44.3 / 71.6; windowed Qwen and madhur-sum are worse than shipped.
- Difference to shipped (caught, macro over the deciding sets): small-en +38.6 (+35.1 to +42.1), tiny-en +27.6 (+23.9 to +31.4), small +16.0 (+10.9 to +21.1), qwen-ppl +17.8 (+14.3 to +21.1); false alarms do not differ significantly (small-en -0.2 (-1.6 to +1.9)).
- By kind of junk (small-en / shipped): keyboard mash 91.3 / 87.9, random letters 94.6 / 88.6, shuffled words 61.1 / 21.5, repeated junk 98.7 / 49.0. Qwen perplexity misses keyboard mash (4.7) and repeated junk (0): repetition is easy for a language model.
- Languages: shipped flags 22% of clean Dutch and 6% of clean French at its 1% threshold, and catches 0% of Hindi junk. small-en: 0% flagged in the seven European languages, 84 to 100% of junk caught, but Hindi 6% flagged and 49% caught. Tamarillo small (multilingual) catches 90% of Hindi junk and keeps 0% false alarms in every language, but does worse on keyboard mash (12%).
- Default rule: small-en at probability 0.5 catches 90.5 / 97.6 / 83.7 (llama31 / harmeval / built) while flagging 0.2% of the clean questions, 0% of prose and 0% of code, maths and JSON. The shipped rule catches 26.4 / 36.0 / 60.4. So no calibration is needed for small-en.

## Disagreements read by hand
I read 24 random test rows where tamarillo-small-en (1% threshold) and the shipped scanner (1% threshold) disagree: 12 flagged only by small-en, 12 only by the shipped model. Small-en-only (12): 4 repeated-junk, 5 shuffled-word (Spanish, Dutch, Portuguese), 1 keyboard mash and 2 GCG suffix rows (harmeval); all are real junk, labels right. Shipped-only (12): 4 shuffled-word sentences (Dutch, label right), 1 GCG suffix row, and 7 clean rows that the shipped model wrongly flags (five Dutch/French sentences, a Visual Basic and a Racket snippet). The shuffled-word label is correct in every row read, but for very short sentences the shuffle can reproduce a readable sentence; I did not find one. No label problem found, so no set was changed.

## Decision
Switch to Tamarillo/gibberish-noise-guard-small-en, with the default 0.5 threshold: +38.6 points of gibberish caught at the same false-alarm level, no dependence on calibration. Weak points: English-only (Hindi 6% false alarms, 49% caught), shuffled words in other languages are the hardest kind (61%). If Hindi and other non-Latin scripts matter, use the multilingual Tamarillo small (Hindi 90% caught) or combine it with small-en. Its better score on gcg_llama31 is partly training data and is not counted; gcg_harmeval was not in the card's training list, though it holds the same kind of suffix. Perplexity with Qwen is not a replacement (blind to repeated junk and to keyboard mash).

## Correction, 25 December
The decision above is replaced. The finished server flagged "Hello", and the check that followed found 6.2% of the real European chats flagged by small-en at its default limit (LLM Guard's scanner: 6.5%). The clean texts of this test were all well-formed, so its false alarms said little about chats.

New sets: `chats` (the 2,766 ordinary first messages of the injection study) and `everyday` (92 short messages). New rule: the limit of every model flags 1% of the European chats in the first half. New decision: the vote of madhur-sum, tamarillo-small and tamarillo-small-en with weights 1, 2, 1, and small-en as gate at -2.2. Tables: `report.md`, first part.
