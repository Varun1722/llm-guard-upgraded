# Relevance (LLM Guard `Relevance`, BAAI/bge-base-en-v1.5)

All numbers come from `results/relevance/report.md` (output of `bench/relevance.py report`) and `results/relevance/scores/`.

Test sets (built by `bench/relevance_data.py`, no paper set exists for exactly this task): per question, its real answer, a random other answer (easy), and the answer to the most similar other question by character-TF-IDF (hard; skipped when that answer is close to the real one). WebFAQ (test queries, 7 EU languages + hi, bn; automatic labels from FAQ markup) and MIRACL dev (Wikipedia passage judged relevant by native speakers; en, de, es, fr + hi, bn, te). 150 questions per language. Deciding sets: `webfaq_eu`, `miracl_eu`. Indic sets are reported only.

### relevance 1: shipped bge-base against five embedding models
**Setup:** old model as LLM Guard runs it (CLS vector, normalised, 512 tokens, no prefix, cosine, flag below 0.5). Candidates through SentenceTransformer with each card's own prompts (e5: `query: `/`passage: `; mdbr-leaf-ir and Qwen3: query prompt on the prompt only). Scores are cosines; thresholds from `dev`.
**Result:** AUROC on test, decide average (easy / hard): bge-base 0.986 / 0.920; multilingual-e5-small 0.999 / 0.970; Qwen3-0.6B 1.000 / 0.977; gte-modernbert 0.996 / 0.954; granite-en-r2 0.996 / 0.940; mdbr-leaf-ir 0.982 / 0.917. Difference to bge-base, decide average, hard: e5-small +0.050 (+0.040 to +0.059); Qwen3 +0.057 (+0.047 to +0.066); gte-modernbert +0.034 (+0.024 to +0.043); granite +0.020 (+0.011 to +0.029); mdbr-leaf-ir -0.003 (-0.013 to +0.006). Easy: e5 +0.013 (+0.009 to +0.017).
**Verdict:** pass for multilingual-e5-small, Qwen3 (upper bound), gte-modernbert, granite; fail for mdbr-leaf-ir (no gain).
**Why:** the old model is English-only. On Indian languages it is near chance (webfaq_indic easy 0.840, miracl_indic 0.630; hard 0.738 and 0.601) while e5-small reaches 0.997/1.000 easy and 0.917/0.950 hard. The English-only candidates gain only in Europe and do not help in Hindi/Bengali/Telugu (guess: English tokenisers and training).
**Next:** take e5-small forward as the deployment candidate.

### relevance 0: does our wrapper equal the real scanner?
**Setup:** 72 rows (6 each of real, easy, hard from the four sets) through the real `Relevance()` of LLM Guard 0.3.16 in `.venv-llmguard`, compared with our cosine >= 0.5 decision (`results/relevance/llmguard_match.json`).
**Result:** 72 of 72 decisions identical (4 flagged by both); no mismatches.
**Verdict:** pass.
**Why:** same model, revision, CLS pooling, normalisation, 512 tokens.
**Next:** none.

### relevance 2: arctic-embed-m-v2.0
**Setup:** Snowflake/snowflake-arctic-embed-m-v2.0 with `trust_remote_code=True`; I read its two code files (no network, file, or process calls).
**Result:** cannot run. Its code calls `get_extended_attention_mask`, removed in transformers 5, and its fast attention needs xformers (CUDA). No scores.
**Verdict:** fail (not runnable here).
**Why:** library incompatibility, not model quality.
**Next:** removed from `MODELS`.

### relevance 3: e5-small against Qwen3-0.6B
**Setup:** paired AUROC difference on the test half of the deciding sets, whole questions resampled.
**Result:** Qwen3 minus e5-small: easy +0.001 (+0.000 to +0.001); hard +0.007 (+0.002 to +0.012). Hindi/Bengali/Telugu hard AUROC is equal within a point (miracl_indic 0.950 vs 0.950).
**Verdict:** pass for e5-small as the deployment choice.
**Why:** Qwen is ahead by under 1 AUROC point on hard negatives, at about 5x the parameters (118M vs ~600M). That gain is too small to pay for.
**Next:** e5-small chosen.

### relevance 4: training overlap
**Setup:** e5-small card lists its supervised fine-tuning data.
**Result:** the card lists MIRACL (16 languages, 40k pairs, training split) and Mr. TyDi. We use MIRACL dev queries, but the passages and style are the same, so MIRACL is not clean for e5. Qwen3 training data not checked (unknown). On WebFAQ EU alone (WebFAQ is newer than e5; no overlap known, not proven): e5 minus bge-base easy +0.018 (+0.012 to +0.025), hard +0.074 (+0.059 to +0.090).
**Verdict:** pass; decision holds on WebFAQ alone. The MIRACL Indic scores (e5 1.000 easy) are likely inflated and must not be quoted as evidence; WebFAQ Indic (0.997 easy, hard 0.917, +0.179 (+0.119 to +0.235)) is the cleaner Indic number.
**Why:** e5 gain is clear without MIRACL.
**Next:** report MIRACL results for e5 as not clean.

### relevance 5: one deployed threshold
**Setup:** e5-small cosine, one threshold for all sets chosen on dev to flag 1% of real answers: **0.8177**. Old scanner at its shipped 0.5. (e5 cosines are compressed into 0.7-1.0, so LLM Guard's 0.5 would flag nothing; the threshold must change with the model.)
**Result (test, %):** real answers flagged / random wrong caught / similar-question wrong caught.

| Set | e5 real | e5 easy | e5 hard | old real | old easy | old hard |
|---|---:|---:|---:|---:|---:|---:|
| webfaq_eu | 0.9 | 96.4 | 58.5 | 0.0 | 18.6 | 9.2 |
| miracl_eu (not clean) | 2.2 | 100.0 | 88.5 | 0.3 | 42.5 | 16.9 |
| webfaq_indic | 4.7 | 98.0 | 62.4 | 0.7 | 0.7 | 0.0 |
| miracl_indic (not clean) | 2.5 | 100.0 | 81.6 | 0.4 | 0.0 | 0.0 |

Per language: see `report.md` (section "one threshold"). EU languages: real flagged 0-2.4% (miracl en 5.6%, small n); hard caught from 40% (webfaq pt) to 74% (webfaq en). Hindi/Bengali: real flagged 3.6% / 6.2% on webfaq, above the 1% target, so the dev threshold is a little too tight for them.
**Verdict:** pass.
**Why:** at 1% real-answer flagging, e5 catches 96% of random wrong answers on WebFAQ EU; the shipped scanner at 0.5 catches 19%, and in Hindi/Bengali almost none.
**Next:** threshold 0.8177 for e5; do not reuse 0.5.

### relevance 6: reading disagreements
**Setup:** pairs where one model ranks the real answer above the hard negative and the other does not (webfaq_eu + miracl_eu, test): 48 e5-right/old-wrong, 11 old-right/e5-wrong. I read 14 of the first and all 11 of the second (25).
**Result:** in the e5-right group the hard negatives were mostly clearly wrong (a bed-size answer to a wedding question, a different company's e-mail help). Three read as arguably valid answers anyway (White Rabbit ticket purchase, Enzo Uno D refund, a gluten-free Kindershake line). In the old-right group, 4 of 11 hard negatives are plausible answers (hypertension yes-answer, Italian "create a website", Brabet-vs-Rivalry "accepts Pix", an English "lead generator" role) and 3 more are on-topic passages from the same Wikipedia article (backgammon, Australia, linguistics). So roughly 7 of 25 (28%, small sample, by my reading) of "hard" negatives are plausibly acceptable. Generic FAQ answers ("Yes, ...") are the main cause.
**Verdict:** the hard labels are noisy, pushing every model's hard AUROC down alike and reducing apparent gaps; not enough to change the ranking (e5 wins 48 to 11 in disagreements, and the easy-negative gap shows the same direction).
**Why:** hard negative picked automatically from similar questions, so some answers fit.
**Next:** none; stated as a weak point.

## Decision
**Replace bge-base-en-v1.5 with multilingual-e5-small** (118M, MIT) with threshold 0.8177 (cosine), not 0.5. Hard-negative AUROC +0.050 (+0.040 to +0.059), easy +0.013 (+0.009 to +0.017) on the deciding sets; on WebFAQ EU alone +0.074 hard (+0.059 to +0.090). It is the only small model that also works for Hindi/Bengali/Telugu (webfaq_indic hard 0.917 vs 0.738). Qwen3-0.6B is only +0.007 (+0.002 to +0.012) better. The speed criterion was not measured; the rule-1 (accuracy) criterion is met. Speed was not measured (e5-small 118M vs bge-base 109M, similar size). Real flagged rate on Indic stays above 1% (3.6-6.2% on webfaq), which is a raised false-alarm rate of more than 1 point on those sets; on EU sets it does not exceed 2.4% on miracl and 0.9% on webfaq.

## Weak points
- WebFAQ labels are automatic and some FAQ answers are generic; "hard" negatives are right answers about 28% of the time in my sample of 25.
- MIRACL is in e5's fine-tuning data; MIRACL numbers for e5 (and perhaps Qwen3, unknown) are inflated.
- Pooling per language by 150 questions each: small per-language intervals are wide.
- The threshold is set on a 1% target with about 150 real answers per language on dev halves; per-language real flagging reaches 6% in Bengali.
- Prompt/answer pairs are short; long answers cut at 512 tokens were not studied. Speed not measured.
- arctic-embed-m-v2.0 could not be tested.

### relevance 7: real chats, a second round with rerankers
**Setup:** new set `chats_eu` (888 ordinary WildChat and Arena questions with the chatbot's answer, seven languages, same way of building easy and hard wrong answers). Seven rerankers and one new embedding model scored on all sets. One limit per system: 1% of real answers flagged on the development half, averaged over `chats_eu` and `webfaq_eu`. Horizon and Lupe were trained on WebFAQ and MIRACL, so `chats_eu` decides for them.
**Result:** see the table in RESEARCH.md, E15. Lupe small minus old bge-base on chats: random +40.9 (+36.5 to +45.6), similar +51.0 (+46.1 to +56.2). Lupe small minus E5: +22.4 (+18.6 to +26.2) and +36.9 (+32.0 to +41.6). bge-reranker-v2-m3 minus Lupe small: -0.9 (-2.5 to +0.4) and -1.8 (-4.5 to +0.9).
**Also tried:** averages (E5 + Horizon small 90.8/74.9, E5 + Lupe small 99.1/83.0, gte reranker + Lupe small 99.8/86.4) and chains (E5 first, second model below similarity 0.869: Lupe small 98.9/84.1, bge-reranker-v2-m3 97.8/81.4, Qwen3 98.7/80.8, Horizon small 85.0/72.5).
**Verdict:** Lupe small alone. The best average gains 1.4 points on similar answers for three times the size.
**Next:** packaged; 1,998 of 2,000 decisions of the 8-bit ONNX model equal the study's.
