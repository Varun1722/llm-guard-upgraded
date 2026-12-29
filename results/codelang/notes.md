# Programming-language identification (LLM Guard scanner Code)

Shipped: philomath-1209/programming-language-identification (26 languages). Scanner rule: block (or allow) when a listed language gets confidence at least 0.5 after rounding to 2 decimals.

## Setup
- Models: philomath-shipped, Prakani-Harness/programming-language-identification-100plus (107 labels), google/magika (content-type model, mapped to language names).
- Sets: McEval generation split (arXiv 2406.07436, 40 languages, human-written tasks, reference solutions), HumanEval-X (arXiv 2303.17568, 5 languages), each as whole file and as first 3 lines; plus 400 ordinary sentences (SIB-200, 8 languages) to measure how often a model names a language for text that is not code. The language label is the benchmark's own file name, not a guess. Rosetta Code is left out because both candidates trained on it. A dev half sets the threshold, a test half is reported.
- The real LLM Guard 0.3.16 scanner agrees with our rule on 300 of 300 decisions (`.cache/verify/codelang.match.log`). GPU and CPU agree.
- Report: `python bench/codelang.py report`.

## Results (test half)
- The 20 languages all three models know, whole files: accuracy 98.3 shipped, 97.7 Prakani, 83.3 Magika (mceval); 96.1 / 98.0 / 65.2 (humaneval-x). On the first 3 lines only: 60.4 / 67.9 / 49.4 (mceval) and 40.9 / 46.1 / 21.3 (humaneval-x).
- At 1% of plain text named as a language (threshold from dev), share of code caught with the right language (mceval full, mceval short, humaneval-x full, short): shipped 86.7 / 32.7 / 79.1 / 40.0, Prakani 90.6 / 51.2 / 89.3 / 41.5, Magika 83.3 / 49.4 / 65.2 / 21.3. Prakani minus shipped, macro over the four sets: +8.5 points (+7.0 to +9.9). Magika minus shipped: -4.8 (-6.7 to -2.9).
- At the default 0.5 rule the shipped model names a programming language for 70.3% of plain sentences (Prakani 12.3%, Magika 0%). The shipped model is a closed 26-way classifier that never says "not code"; its confidence is high on prose. Calibration of the shipped confidence is the main weakness.
- Vocabulary: the shipped model knows 26 languages, one beyond the 20 shared (Visual Basic .NET: 100% on mceval). Prakani knows 14 more of the test languages (Dart, Elixir, Haskell, Julia, TypeScript, Groovy, Scheme, and others) and gets 89.3% (whole file) and 79.9% (3 lines) on them; Magika gets 66.8% and 32.9%. The shipped model scores 0% on every one of these languages by construction.

## Disagreements read by hand
I read 26 random test rows where the models disagree at their 1% thresholds (13 caught only by the shipped model, 13 only by Prakani). Labels are right in all 26: the language is the benchmark file name and the code is plainly that language (for example `import java.util.*` Java, `{$ASSERTIONS ON}` Pascal, `-- No imports required for Lua`). The shipped-only catches are mostly cases where Prakani is correct but at 0.75 to 0.91, below its 1% threshold (a calibration effect, not a wrong answer); a few are real Prakani errors (Ruby as Crystal, C as C++, JavaScript as Awk). The Prakani-only catches include real shipped errors on 3-line stubs (Lua as Mathematica, Fortran as Rust). No label errors found, so no set was changed. One set bug was found and fixed for all models: the McEval file "Visual Basic" was labelled with the wrong name, so no model was credited for it; the test sets were rebuilt (same rows, same order, same halves) and no scores changed.

## Decision
Switch to Prakani-Harness/programming-language-identification-100plus. It is better on shared languages (+8.5 points caught at equal false alarms), covers 14 more test languages and has about a sixth of the false alarms on prose at the default threshold. Use a threshold of about 0.9 instead of 0.5. Magika is not a replacement (worse on shared languages, no confidence on short code) but is cheap and gives a useful "not code" answer. Caveats: Prakani needs the eager attention implementation here; very short snippets (3 lines) are 46 to 68% for every model; Prakani's training data is not disclosed beyond Rosetta-style sources, so overlap with McEval cannot be excluded.
