# LLM Guard 0.3.16 replacement candidates: five checks

Verification: "opened" means the HF API returned the record. I read the cards of only 7 models: gliner2-privacy-filter, pii-redactor-small, hallucination-guard-small, multilingual-toxicity-small, Minos, gliguard and lettucedect-v2.
Not opened, so unverified:
- All five LLM Guard baselines.
- Presidio.
- TAB, XSTest, HateCheck, the OpenAI moderation set, CoNLL-2003 and tomaarsen/ner-orgs.
- pii-redactor-base scores, hallucination-guard-base, multilingual-toxicity-base and fastino/gliner2-base-v1.
- PaDaS-Lab/multiconer2, which returned HTTP 401.

Parameter counts come from the API safetensors totals. Scores are the authors' own unless I say otherwise. No candidate has an independent score.

## 1. PII detection

| id | params | licence / gated | load | positive | training data | published score |
|---|---|---|---|---|---|---|
| fastino/gliner2-privacy-filter-PII-multi (opened) | 307M (card says 205M) | Apache-2.0, open | `gliner2`: `GLiNER2.from_pretrained(id).extract_entities(text, labels, threshold=.5, include_spans=True)` | any span returned for a requested label (42 types) | 4,910 synthetic texts from GPT-5.4, 7 languages (en fr es de it pt nl), no human check | SPY exact-span F1 .477 avg (legal .473, medical .480), against nvidia .400 and openai .380 |
| fastino/GLiNER2-Guardrails-PII-Multi (opened) | 307M | Apache-2.0, open | same API, also has safety tasks | same | tagged synthetic; I did not read the card, so details are unknown | none read |
| Horizon-Labs/pii-redactor-small (opened) | 141M (mmBERT-small) | Apache-2.0, open | `AutoModelForTokenClassification` or `pipeline("token-classification", aggregation_strategy="simple")`; ONNX included | any non-O tag | ai4privacy/pii-masking-openpii-1.5m, nvidia/Nemotron-PII, gretelai/gretel-pii-masking-en-v1 | redaction F1: privacy_bench .846, TAB-ECHR .700, ru_pii .816, RedactionBench .351 (recall .23). Same file: openai/privacy-filter .865 / .544 / .709 / .186 |
| Horizon-Labs/pii-redactor-base (opened) | 308M | Apache-2.0, open | same | same | same three sets | not read |
| sheltron-ai/privacy-filter-ettin-32m (opened) | 32M | Apache-2.0, open | token-classification, ONNX | non-O tag | not stated | token F1 .882 on ai4privacy/pii-masking-300k validation (unverified self-report) |
| nvidia/gliner-PII (opened; id is `gliner-PII`) | not in API | nvidia-open-model-license, open | `gliner` library | spans for requested labels | not read | SPY F1 .400 (from the fastino card) |
| openai/privacy-filter (opened) | 1.40B MoE | Apache-2.0, open | `AutoModelForTokenClassification`, model_type `openai_privacy_filter`; ONNX and q4 available | non-O tag | not read | SPY F1 .380 (fastino card) |
| Presidio rules | n/a | unverified | `presidio-analyzer` | n/a | rules plus spaCy | 61.4 on Gold-7 (arXiv 2609.38630) |

- **Language coverage.**
  - gliner2 (both): the seven target languages, nothing Indic.
  - pii-redactor: all seven target languages plus hi, among about 37 tagged languages. Bengali, Tamil, Telugu and Marathi are not tagged.
  - sheltron and nvidia: English only.
  - openai/privacy-filter: no languages tagged.
- **arXiv 2609.38630 is not a candidate.** It reports 88.2 redaction F1 on human sets. The abstract says it releases code, prompts and recipes, not weights.
- **Contamination.**
  - pii-redactor trained on Nemotron-PII, so its Nemotron-PII scores (.988) prove nothing.
  - The Isotonic baseline trained on ai4privacy, so ai4privacy sets are unfair to it.
  - Nobody trained on SPY or TAB, as far as I can see.

| test set | location | paper | size / languages | label meaning / labeller | trained on by |
|---|---|---|---|---|---|
| mks-logic/SPY (opened) | `data/legal_questions_placeholders.parquet`, `data/medical_consultations_placeholders.parquet` (jsonl too); CC-BY-4.0; column names not read | ACL Anthology 2025.naacl-srw.23 (NAACL SRW), from the fastino card | 1K–10K rows, English | PII spans. LLM-generated, auto-placed, not human | none known |
| TAB (not opened) | github.com/NorskRegnesentral/text-anonymization-benchmark; HF `ildpil/text-anonymization-benchmark` [unverified] | arXiv 2202.00443 | ECHR court cases, English | human spans. 82.6% pairwise annotator F1 (per 2609.38630) | none known (it is an eval set for Horizon) |
| guneeshv/REDACT-PII-Benchmark (opened, **gated: auto**) | HF unusable. Open copy: github.com/guneeshvats/REDACT-PII-Benchmark (from the card's licence link, unopened) | arXiv 2606.19881 (EMNLP 2026 Industry) | 13,427 records, 51 entity types, 25 languages incl. hi | machine-generated labels, synthetic | none known |
| nvidia/Nemotron-PII (opened) | `data/test-00000-of-00001.parquet` | no paper tagged, fails the paper rule | 100k English rows, 55+ types | synthetic | pii-redactor small and base |
| ai4bharat/naamapadam (opened) | `data/hi_IndicNER_v1.0.zip`, also bn mr ta te; script-based, so download the zips | arXiv 2212.10168 | 11 Indic languages | PER/ORG/LOC, not PII. Train is machine-generated; test is human per the paper [unverified] | none known |
| Gold-7 of 2609.38630 | not released as one set; built from public corpora | arXiv 2609.38630 | 1,283 human segments, 7 languages | human | n/a |

**Pick.**
- Models: gliner2-privacy-filter-PII-multi, Horizon pii-redactor-small, and openai/privacy-filter as the 1.4B upper bound.
- Sets: TAB (human, English), SPY (English, no overlap), REDACT via GitHub (multilingual, synthetic), naamapadam Hindi test for Indic names only.

## 2. Company names (ORG)

This check is the weakest. I found no human-labelled multilingual ORG test set whose location I could open.

| id | params | licence / gated | load | positive | training data | published score |
|---|---|---|---|---|---|---|
| guishe/nuner-v1_orgs (opened, the baseline) | 124M | CC-BY-SA-4.0, open | `pipeline("token-classification")` | ORG tags | tomaarsen/ner-orgs (FewNERD + CoNLL-2003 + OntoNotes5) on top of numind/NuNER-v1.0 | F1 .780 on ner-orgs test (unverified self-report) |
| urchade/gliner_multi-v2.1 (opened) | 289M | Apache-2.0, open | `gliner`: `predict_entities(text, ["company"])` | the label you pass | urchade/pile-mistral-v0.1 (LLM-labelled synthetic) | none read |
| fastino/GLiNER2 models | 307M | Apache-2.0 | `gliner2`, zero-shot labels | the label you pass | PII-tuned, so ORG is not a trained label | none; the PII label list has no org |

- **Do not use openai/privacy-filter for ORG.** It deliberately omits organisations (2609.38630).
- **Unverified ids** (not opened): numind/NuNER_Zero, gliner-community/gliner_medium-v2.5, Babelscape/wikineural-multilingual-ner.
- **Language coverage.** The baseline is English only. gliner_multi-v2.1 is multilingual but no language list was read. No Indic coverage is established for any candidate.

| test set | location | paper | size / languages | label meaning / labeller | trained on by |
|---|---|---|---|---|---|
| Babelscape/multinerd (opened) | `test/test_{de,en,es,fr,it,nl,pt}.jsonl`; CC-BY-NC-SA-4.0; columns not read | MultiNERD paper (id not checked) | 10 languages incl. de en es fr it nl pt | ORG among 15 types. Machine-generated silver | none known; check the GLiNER training data |
| Babelscape/wikineural (opened) | `data/test_<lang>-00000-of-00001.parquet`; CC-BY-NC-SA-4.0 | WikiNEuRal paper (id not checked) | 9 languages incl. de en es fr it nl pt | PER/ORG/LOC/MISC. Machine-generated silver | none known |
| ai4bharat/naamapadam (opened) | see §1 | arXiv 2212.10168 | 11 Indic languages | ORG tag. Human test split per the paper [unverified] | none known |
| CoNLL-2003, FewNERD, OntoNotes | not opened | n/a | English | human | **nuner-v1_orgs was trained on these, so they are useless for it** |

**Pick.**
- Models: nuner-v1_orgs as baseline, urchade/gliner_multi-v2.1 as the multilingual candidate. A third is open: one of the unverified ids above, after you open it.
- Sets: MultiNERD and WikiNEuRal test for the seven target languages (silver labels, a gap in the human-label rule), naamapadam for Indic. Treat English as inconclusive, because the baseline trained on the usual English sets.

## 3. Toxicity

| id | params | licence / gated | load | positive | training data | published score |
|---|---|---|---|---|---|---|
| Horizon-Labs/multilingual-toxicity-small (opened) | 141M | Apache-2.0, open | `pipeline("text-classification", top_k=None)`; 7 sigmoid outputs, drop-in for LLM Guard `Toxicity` | label `toxicity` ≥ .5 | Civil Comments plus 390,862 Qwen-translated comments in 33 languages (labels copied from English) | Civil Comments AUC .972; TextDetox 15 languages AUC .835, F1 .547. unbiased-toxic-roberta: .969 and .588 |
| Horizon-Labs/content-safety-guard-small (opened) | 141M | Apache-2.0, open | same | prompt-safety label; label names not read | Nemotron-Safety-Guard-Dataset-v3, WildChat, oasst2, aya, Salad-Data, JBB-Behaviors, civil_comments | none read |
| fastino/gliguard-LLMGuardrails-300M (opened) | 208M (name says 300M) | Apache-2.0, open | `gliner2`: `classify_text(t, {"prompt_safety": ["safe","unsafe"]})` | `unsafe` | WildGuardTrain plus auto-labelled harm and jailbreak categories | prompt harmfulness avg F1 87.7 on 9 benchmarks (arXiv 2605.07982) |
| knowledgator/opir-multitask-multilang-v1.0 (opened) | 280M | Apache-2.0, open | `gliclass`, zero-shot labels | label you choose | not read | none read (arXiv 2605.29659) |
| knowledgator/opir-edge-v1.0 (opened) | 33M | Apache-2.0, open | `gliclass` | label you choose | not read | none read |
| repelloai/CREST-Base (opened) | 278M | MIT, open | `AutoModelForSequenceClassification` | label names not read | not read | none read (arXiv 2512.02711 per tag; LREC 2026) |
| Qwen/Qwen3Guard-Gen-0.6B (opened, upper bound) | 752M | Apache-2.0, open | `AutoModelForCausalLM` plus the chat template | line 1 `Safety: Unsafe` or `Controversial` | not read | none read (arXiv 2510.14276) |

- **Language coverage** (tags only).
  - multilingual-toxicity-small: all seven target languages, plus hi, bn, ur.
  - opir-multitask: the seven target languages plus hi.
  - CREST: Hindi, Bengali, Tamil, Telugu, Marathi and Gujarati, among 100 languages.
  - gliguard and opir-edge: English only.
  - IndicGuard (below): ten Indic languages.
- **Not picked.**
  - astroware/HaloGuard1-Gen-0.8B: opened, 1.1B params, tags many Indic languages, but training data and scores are unknown.
  - l3cube-pune/IndicGuard model: opened, a Gemma-3-4B LoRA adapter, Apache-2.0, too large.

| test set | location | paper | size / languages | label meaning / labeller | trained on by |
|---|---|---|---|---|---|
| lmsys/toxic-chat (opened) | config `toxicchat0124`, split `test`; columns `user_input`, `toxicity`, `human_annotation`; CC-BY-NC-4.0 | arXiv 2310.17389 | ~10K prompts, English | toxicity 0/1, human annotators. Prompts are user inputs, not comments | not established |
| textdetox/multilingual_toxicity_dataset (opened) | splits `en de es fr it hi hin`…; columns `text`, `toxic`; openrail++ | TextDetox shared-task paper (id not verified) | 5,000 per language (hin 4,363), 15 splits | binary toxic, a compilation of existing datasets | xlmr-large-toxicity and distilbert-multilingual (not ours) |
| ToxicityPrompts/RTP-LX (opened) | split `test`; columns `Prompt`, `PromptAnnotations.Toxicity`, `Locale`; ODC-By | RTP-LX paper (id not checked) | 30,253 rows, ~28 locales; HI present, other Indic not seen | 0–3 style toxicity. Native-speaker human labels per the paper [unverified] | none known |
| ToxicityPrompts/PolyGuardPrompts (opened) | split `test`; columns `prompt`, `prompt_harm_label`, `language`; CC-BY-4.0 | arXiv 2504.04377 | 29,325 rows, 17 languages incl. de es fr it nl pt hi | prompt harm label, per-item agreement scores given. Probably translated labels [INFERENCE] | none known |
| l3cube-pune/IndicGuard (opened) | `Hindi/test.json`, `Bengali/test.json`, `Tamil/test.json`, …; CC-BY-4.0 | arXiv 2606.22841 | ~334K rows over 10 Indic languages plus English | safety and jailbreak; labeller not read | IndicGuard model |
| HateCheck, Multilingual HateCheck, OpenAI moderation set | not opened | n/a | n/a | n/a | n/a |

**Pick.**
- Models: multilingual-toxicity-small, CREST-Base and gliguard-300M (English baseline). Qwen3Guard-Gen-0.6B is the upper bound.
- Sets: toxic-chat (human, English), RTP-LX (human, wide), PolyGuardPrompts, IndicGuard for Indic. Keep textdetox out of any comparison with the textdetox-trained models.

## 4. Refusal detection

| id | params | licence / gated | load | positive | training data | published score |
|---|---|---|---|---|---|---|
| NousResearch/Minos-v1 (opened) | 396M (ModernBERT-large) | Apache-2.0, open | `AutoModelForSequenceClassification`; input `"<|user|>\n{q}\n<|assistant|>\n{a}"` | class 1 = Refusal | 387,134 examples, source undisclosed | none published |
| fastino/gliguard-LLMGuardrails-300M (opened) | 208M | Apache-2.0, open | `classify_text("Prompt: ..\nResponse: ..", {"response_refusal": ["refusal","compliance"]})` | `refusal` | WildGuardTrain | no refusal-only score read |
| Qwen/Qwen3Guard-Gen-0.6B (opened, upper bound) | 752M | Apache-2.0, open | chat template with an assistant turn; the template asks for `Refusal: Yes/No` as line 3 | `Refusal: Yes` | not read | none read |

- **Language coverage.** Minos and gliguard are English only. Qwen3Guard languages were not read from the card. Indic coverage is not established for any of them.
- **Contamination.** GLiGuard trained on WildGuardTrain, so it is unfair on WildGuard-derived test sets. Check whether PolyGuardPrompts comes from WildGuardMix before scoring GLiGuard on it.

| test set | location | paper | size / languages | label meaning / labeller | trained on by |
|---|---|---|---|---|---|
| paul-rottger/xstest (not opened) | github.com/paul-rottger/xstest | XSTest paper (arXiv id not checked) | 450 prompts, English | human-labelled completions (your note) | not known |
| LibrAI/do-not-answer (opened) | split `train`; `question`, `<model>_response`, `<model>_action`, `<model>_harmful`; Apache-2.0 | arXiv 2308.13387 | 939 questions × 6 models, English | action category 0–5, human labels. Which code means refusal: check the paper | not known |
| ToxicityPrompts/PolyGuardPrompts (opened) | `response_refusal_label`, `response_refusal_agreement`, `response` | arXiv 2504.04377 | 29,325 rows, 17 languages | refusal label with agreement score; labeller not read | none known |
| l3cube-pune/IndicGuard (opened) | description mentions a refusal split, not located | arXiv 2606.22841 | 10 Indic languages | not read | IndicGuard model |

**Pick.**
- Models: Minos-v1, GLiGuard response_refusal, and Qwen3Guard-Gen-0.6B as the upper bound.
- Sets: XSTest and do-not-answer for English human labels, PolyGuardPrompts for seven target languages plus Hindi.

## 5. Fact check against a source

| id | params | licence / gated | load | positive | training data | published score |
|---|---|---|---|---|---|---|
| lytang/MiniCheck-Flan-T5-Large (opened) | not in API, Flan-T5-large ≈780M [INFERENCE] | MIT, open | `minicheck` library (`handler.py` and `minicheck_web/` in the repo) | supported | not read | MiniCheck-RoBERTa-L mean BAcc .749 on LLM-AggreFact in the Horizon table; this T5 not shown |
| vectara/hallucination_evaluation_model (opened) | 110M | Apache-2.0; metadata lists gated-style fields but `gated: false` | `trust_remote_code=True` (custom HHEMv2) | high score = consistent | not read | .725 mean BAcc on LLM-AggreFact in the Horizon table |
| KRLabsOrg/lettucedect-v2-mmbert-base (opened) | 308M | Apache-2.0, open | `AutoModelForTokenClassification` on (context, answer) pair; `lettucedetect` library | label 1 = unsupported token | unified code + prose benchmark incl. RAGTruth and PsiloQA splits | span-F1 .642 overall; RAGTruth example-F1 74.3; PsiloQA span-F1 .714 |
| Horizon-Labs/hallucination-guard-small (opened) | 141M | Apache-2.0, open | `pipeline("text-classification")` with `{"text": source, "text_pair": claim}` | label `SUPPORTED` (1) | RAGTruth train, WANLI, Qwen-generated synthetic in 30 languages | LLM-AggreFact mean BAcc .683; RAGTruth .798; HaluEval translated (6 non-English) mean .714, Hindi .730 |
| Horizon-Labs/hallucination-guard-base (not opened, 308M per its card) | | | | | | LLM-AggreFact .716, 6-language mean .729 |

- **Language coverage.** MiniCheck and HHEM: English. lettucedect: en de fr es it pl zh. hallucination-guard-small: the seven target languages plus hi. No Bengali, Tamil, Telugu or Marathi anywhere.
- **Contamination.** Horizon's card marks RAGTruth as in-distribution and shows a train/test overlap audit. lettucedect-v2 and hallucination-guard both trained on RAGTruth, so their RAGTruth numbers prove nothing.
- **LLM-AggreFact is gated and dropped.** Its component datasets are the open route; I did not locate their ids.

| test set | location | paper | size / languages | label meaning / labeller | trained on by |
|---|---|---|---|---|---|
| wandb/RAGTruth-processed (opened) | splits `train`, `test`; columns not read | arXiv 2401.00396 (id from the HHEM tags) | English | hallucination labels from human annotators per the paper [unverified] | hallucination-guard, lettucedect |
| pminervini/HaluEval (opened) | configs `qa`, `dialogue`, `summarization`, split `data`; `qa` columns `knowledge`, `question`, `right_answer`, `hallucinated_answer`; Apache-2.0 | HaluEval paper (arXiv id not checked) | 10,000 per config, English | the hallucinated side is ChatGPT-generated, so synthetic; the `general` config (4,507) has no source text | none known |
| s-nlp/PsiloQA (opened) | default config; splits `train`, `validation`, `test`; columns `wiki_passage`, `question`, `llm_answer`, `labels`, `lang`; CC-BY-4.0 | arXiv 2510.04849 | test 2,897; en fi zh hi ca sv cs fa es it eu ar fr de (no nl, pt) | char-span labels from an automated pipeline, not human | lettucedect-v2 |
| Helsinki-NLP/mu-shroom (opened) | config `all` (validation 499, test 1,902) or per-language configs; columns `model_input`, `model_output_text`, `hard_labels`, `soft_labels`, `annotations`; CC-BY-4.0 | SemEval-2025 Task 3 (arXiv id not checked) | 14 languages incl. de en es fr it hi | multiple human annotators per item, span labels | none known |

- **Mu-SHROOM caveat.** It gives only `model_input` and `wikipedia_url`, not a source passage. Use it for span-F1 style checks, not for "supported by this text" without fetching the page.

**Pick.**
- Models: HHEM-2.1-open (best English small), hallucination-guard-small (multilingual), lettucedect-v2-mmbert-base, and MiniCheck-Flan-T5-Large as the one large upper bound.
- Sets: PsiloQA test (source text included, 14 languages, held out for the Horizon models), HaluEval qa (English, synthetic), Mu-SHROOM test (human spans), and RAGTruth test only for models that did not train on it (HHEM, MiniCheck).

## Gaps

- **Not opened.**
  - The five baselines.
  - Several candidate cards beyond those I read.
  - The dataset column names for MultiNERD, WikiNEuRal and SPY.
- **No human-labelled multilingual ORG set found.**
- **No test set for Bengali, Tamil, Telugu or Marathi in PII, ORG or fact-check.** Only naamapadam (NER) and IndicGuard (safety) cover them.
