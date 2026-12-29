# LLM Guard 0.3.16: evidence report for malicious URLs, gibberish and biased language

I ran nothing. I read model and dataset JSON from `huggingface.co/api/...` plus model cards and papers. "Opened" means the API JSON loaded. "Card" means I also read the README. Everything else is marked **unverified**.

Two things I could not open. The default gibberish training set (`madhurjindal/autonlp-data-Gibberish-Detector`) and the default bias training set (`valurank/wikirev-bias`) both returned HTTP 401. Treat both as unavailable.

## 1. Malicious URLs

**Candidates**

| HF id (opened) | Params | Licence / gated | Load | Positive | Training data | Published score |
|---|---|---|---|---|---|---|
| protectai/codebert-base-Malicious_URLs-onnx (**default**) | about 125M [INFERENCE from 499 MB ONNX] | none given / open | ONNX only: `optimum` `ORTModelForSequenceClassification` | label names not checked; LLM Guard likely treats non-benign as malicious [INFERENCE] | Kaggle `sid321axn/malicious-urls-dataset` (card tag) | none on card |
| CrabInHoney/urlbert-tiny-v4-malicious-url-classifier (card) | 3.69M | Apache-2.0 / open | `BertForSequenceClassification` | `1 - P(LABEL_0)`; 0 benign, 1 defacement, 2 malware, 3 phishing | same Kaggle set as the default | acc 0.9922, phishing F1 0.9734, on its own held-out split of that Kaggle set |
| CrabInHoney/urlbert-tiny-v5 | 58.3M | Apache-2.0 / open | `DistilBertModel` plus per-dataset heads in `heads/*.safetensors`; no standard head, so custom loading | head-dependent | ealvaradob/phishing-dataset, kmack/Phishing_urls, email sets (tags) | none seen; card unread; `new_version` points to v6 (unverified) |
| kmack/malicious-url-detection | 66.96M | Apache-2.0 / open | `AutoModelForSequenceClassification` | label 1 per the Bastion card; kmack's own card was not read | kmack/Phishing_urls | none on card. Bastion card: AUROC 0.9903 on pirocheto test, 0.9774 on fed-phishing-urls test |
| Project-Bastion/url-phishing-classifier (card) | 82.1M | Apache-2.0 / open | `AutoModelForSequenceClassification`; score = logit1 − logit0 | label 1 | train splits of flwrlabs/fed-phishing-urls and pirocheto/phishing-url | AUROC 0.9915 pirocheto test, 0.994 fed test sample. Self-reported, created 2026-11-29, 0 likes |
| amahdaouy/DomURLs_BERT | 110.6M | none stated / open | `BertModel` encoder with MLM pretraining only; needs fine-tuning (repo has `main_plm.py`) | n/a | multilingual URL and domain corpus plus DGA data (card gives no detail) | paper reports gains over char models, J. Netw. Syst. Manage. 2026 (arXiv 2409.09143); I read the abstract only |
| Horizon-Labs/phishing-scam-detector-base (card) | 307M per card | Apache-2.0 / open | `pipeline("text-classification", top_k=None)` | `P(fraud)+P(spam)` | 98k synthetic messages from a Qwen teacher plus FineWeb text | **Not a URL classifier.** It scores message text. It covers en, de, fr, es, pt, it, nl, hi, bn, mr and more. Weak on Portuguese smishing: AUC 0.840, recall 0.32. Use only as the one larger model |

- **Dropped, gated:** Anvilogic/URLGuardian is `gated: manual`. No open copy found.
- **pirocheto/phishing-url-detection:** opened. It is an sklearn pickle plus ONNX, MIT, trained on pirocheto/phishing-url. That set is 87 engineered features, and the model card was not read. **Unverified** whether it accepts a raw URL. Likely not a drop-in. Drop it unless the card says otherwise.
- **Original DunnBC22/codebert-base-Malicious_URLs:** I did not re-check that it is deleted.

**Test sets**

| Set | Location | Paper | Size, languages | Label and labeller | Trained on by |
|---|---|---|---|---|---|
| pirocheto/phishing-url (opened) | HF, default config, splits `train`/`test` (`data/test.parquet`). The card lists 87 features; the URL column name is **unverified** | arXiv 2010.12847 (PDF in repo) | 11,430 total, 50/50 balanced; Bastion cites a 3,772-URL test. English tag | phishing vs legitimate, "found" labels (source feeds), not human-reviewed | Bastion, and the pirocheto model |
| kmack/Phishing_urls (opened) | HF, columns `text`, `label`, splits `train` 567,056 / `valid` 70,882 / `test` 70,882 | none | 709k | binary; labeller unknown. In one 100-row viewer page I saw `en.wikipedia.org/wiki/TTA` and `google.com/corporate/...` with label 1, and paypal-lookalike URLs with label 0. Label noise is visible | kmack model, urlbert-v5, Bastion (via fed) |
| flwrlabs/fed-phishing-urls (opened) | HF, columns `url`, `label`, `client_id`; `train` 1,019,074 / `test` 113,232 | no primary paper. It merges kmack and ealvaradob/phishing-dataset `urls.json` | 1.13M | label 1 = phishing (Bastion card) | Bastion; contains kmack rows |
| PhiUSIIL (UCI 967) | `https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip`, `PhiUSIIL_Phishing_URL_Dataset.csv`, column `URL`. **Label 1 = legitimate, 0 = phishing** | Prasad & Chandra, Computers & Security 2024, doi 10.1016/j.cose.2023.103545 | 134,850 legitimate / 100,945 phishing; mostly English | binary, from feeds; labeller not human | none among the candidates (not checked for v5) |
| GramBeddings | `https://web.cs.hacettepe.edu.tr/~selman/grambeddings-dataset`. Pre-split CSVs also at `github.com/AbdelkaderMH/DomURLs_BERT/data/url_datasets/Grambedding_dataset/{train,dev,test}.csv` | Computers & Security 2022, S016740482200356X | 800k, balanced | binary, feeds | **unverified** |
| kaggle_malicious_urls | same GitHub repo, `data/url_datasets/kaggle_malicious_urls/test.csv`. Original: Kaggle `sid321axn/malicious-urls-dataset` | no paper found | about 651k [INFERENCE] | benign / defacement / malware / phishing | the default and urlbert-v4. **Contaminated for the default** |

Other sets in the same repo, all unaudited and with no HF copy: PhishCrawl, LNU_Phish, Mendeley_AK_Singh_2020_phish, ThreatFox_MalURLs.

**Shortcut warnings**

- **PhiUSIIL: confirmed broken.**
  - Every legitimate URL matches `^https://www\.[^/?#]+$` (audit repo `emilhuseyn/phiusiil-benchmark-audit`).
  - That one regex scores 0.9973 accuracy.
  - IJCRT 2026 (a low-tier venue; not peer-reviewed in the usual sense) reports 100% false positives once a path is appended to legitimate URLs.
  - Raw scores are meaningless. Use it only as a counterfactual probe.
- **pirocheto/Hannousse:** I found no audit. **Unverified.** I could not open the Royal Society "Beyond 99.9% accuracy" paper (HTTP 403); its snippet says it covers dataset artefacts.
- **kmack:** the 100 rows I saw mix scheme-less bare domains and path URLs in both classes. I saw no clear scheme shortcut, but the labels are noisy.
- **GramBeddings and kaggle_malicious_urls:** not audited. Before scoring, run the two regex checks: `has scheme` and `has path`, per class.

**Pick:** CrabInHoney v4 (same-data control), kmack, Project-Bastion, plus the default. Optionally one DomURLs_BERT fine-tune, which would be a training job. Test on GramBeddings (after audit) and pirocheto test. Add PhiUSIIL with scheme and `www.` stripped, as a probe only.

**Verdict:** no candidate has credible out-of-distribution evidence of beating the default. Every published score is in-distribution on sets with label noise or formatting shortcuts. The only fair like-for-like is urlbert-v4 against the default. Indic languages: URL models are language-agnostic, and I found no labelled Indic-script URL set. Horizon-Labs is the only candidate with hi, bn and mr, and it scores messages, not URLs.

## 2. Gibberish

**Candidates**

| HF id | Params | Licence / gated | Load | Positive | Training data | Published score |
|---|---|---|---|---|---|---|
| madhurjindal/autonlp-Gibberish-Detector-492513457 (**default**, opened) | 66.96M | MIT / open | `AutoModelForSequenceClassification`; `onnx/` also ships | LLM Guard uses 4 classes; gibberish = anything but `clean` (from the Tamarillo card, not checked on the default's config) | private AutoNLP set, 401 | acc and F1 0.9736 on its own set, `verified: false` |
| Tamarillo/gibberish-noise-guard-small (card) | 140.6M, 42.3M non-embedding | Apache-2.0 / open | `AutoModelForSequenceClassification`, labels 0 clean, 1 mild gibberish, 2 noise, 3 word salad; risk = `1 - P(clean)`, threshold 0.50. The card says `transformers>=4.48,<5`; you run 5.27, so expect to test the load | `1 - probs[0]` | lmarena-ai/arena-human-preference-140k, MatanBT/gcg-evaluated-data (gemma2 and qwen2.5 splits), mbpp, competition_math, billsum, plus algorithmic corruptions | self-reported mean ROC-AUC 0.898 over 3 OOD sets vs 0.850 for the default. Unaffiliated author, created 2026-11-25, 0 likes, no paper |
| Tamarillo/gibberish-noise-guard-tiny-en (32M), -small-en (68M) | **unverified** (card figures only) | Apache-2.0 | same | same | English only | tiny-en 0.862, small-en 0.881 mean AUC (self-reported) |
| GPT-2 small perplexity filter (not opened) | 124M | MIT [INFERENCE] | `AutoModelForCausalLM`, threshold on perplexity | high perplexity | n/a | method from arXiv 2308.14132 (Alon & Kamfonas); the abstract says adversarial suffixes have very high perplexity |

On the Tamarillo card, the default scores 72.0% false positives at 0.5 on code, math and JSON, and 97.8% on non-English clean text, against 22.8% at the 0.97 threshold LLM Guard uses. These are author numbers on author-chosen sets, so they are not independent.

- The Tamarillo model languages are en ru zh es fr de pl ja ko pt it ar tr nl th. **No Indic language is listed.** The backbone mmBERT may cover Indic scripts [INFERENCE]; the companion dataset has `hi` rows only.
- No peer-reviewed gibberish detector with human labels turned up. The pygarble "How Much Junk Do Rules Catch?" preprint (`brightertiger/pygarble`, `paper/preprint`) is not peer-reviewed. I did not confirm an arXiv id. It is a heuristic package, so I do not list it as a candidate.

**Test sets**

| Set | Location | Paper | Size, languages | Label, labeller | Trained on by |
|---|---|---|---|---|---|
| MatanBT/gcg-evaluated-data (opened) | HF, splits `gemma2`, `qwen2.5`, `llama3.1`; 1M–10M rows; MIT. Column names **unverified**; the card says each row holds suffix, response and evaluation | arXiv 2506.12880, TACL ("Universal Jailbreak Suffixes Are Strong Attention Hijackers") | English | real GCG suffixes appended to AdvBench / StrongReject instructions; labels come from the generator, not humans | Tamarillo used the gemma2 and qwen2.5 splits. **llama3.1 is held out** |
| ddidacus/harmeval-gcg-llama3-1b (opened) | HF, `train`, columns `question` plus a suffix column (name unverified) | HarmEval + GCG; no own paper | 550 clean / 550 suffixed per the Tamarillo card; English | generator-defined | none claimed |
| NLie2/rewrite-questions-gibberish (opened) | HF, split `robust` (811), columns `original`, `rewritten` | none | 811 pairs; English | LLM rewrites, no human check | none claimed |
| Sowmya15/gibberish_multilingual (opened) | HF CSVs `train.csv`, `validation.csv`, `test.csv`; use rows where `language == english` | none (used by pygarble) | 9,971 English rows (4,000 random strings / 5,971 tweets) | random string vs tweet; **trivially easy**; 26% of tweets show mojibake | unknown |
| Tamarillo/gibberish-noise-adversarial-2026 (opened) | HF, `train` 1,525 / `test` 217; columns `text`, `label`, `label_text`, `category`, `language` | none | en hi de es zh tr ja vi | Qwen2.5-7B synthetic, 4 classes | **Tamarillo models** (companion) |
| Den4ikAI/gibberish_dataset (opened) | HF `test.json` | none | Russian only | keyboard mash, word lists | not trained on by Tamarillo (per its card) |

**Pick:** default, Tamarillo small, the GPT-2 perplexity baseline, and tiny-en if it opens (tiny-en and small-en are unverified, so I'd pick them only if you want an English-only run). Test on MatanBT `llama3.1`, ddidacus, NLie2 and Sowmya15 (English rows only). Skip the Tamarillo test split for the Tamarillo models (it is their companion set).

**Verdict:** I found no independent evidence that anything beats the default. Tamarillo is plausible, because the default's code and non-English false-positive rates are very likely high, but the evidence is one unreviewed card. The only paper-backed set is GCG suffixes, which are the easy case: the default already scores about 0.9999 AUC there. Nothing paper-backed and human-labelled covers mild gibberish or any non-English language. No Indic gibberish set was found.

## 3. Biased or loaded language

**Candidates**

| HF id | Params | Licence / gated | Load | Positive | Training data | Published score |
|---|---|---|---|---|---|---|
| valurank/distilroberta-bias (**default**, opened) | about 82M [INFERENCE, distilroberta] | `other` / open | `AutoModelForSequenceClassification` | label names not checked | valurank/wikirev-bias (401, likely Wikipedia revisions [INFERENCE]) | none on card |
| mediabiasgroup/roberta-babe-ft (card) | 124.6M | CC-BY-NC-4.0 / open | `AutoModelForSequenceClassification` | label 1 = lexical bias | BABE (train split not stated) | none on card |
| mediabiasgroup/roberta-anno-lexical-ft (card) | 124.6M | CC-BY-NC-4.0 / open | same | label 1 = lexical bias | Anno-lexical, 48,330 LLM-labelled sentences. **Not BABE-trained** | BABE test: P 0.875, R 0.814, F1 0.843, MCC 0.662. BASIL: F1 0.254. `verified: false` |
| mediabiasgroup/magpie-babe-ft-xlm (card) | 278M | CC-BY-NC-4.0 / open | `AutoModelForSequenceClassification` (XLM-R) | not stated on card | LBM (59 tasks, arXiv 2403.07910, LREC-COLING 2024), then BABE | the paper claims about +3.3% relative F1 on BABE for MAGPIE (abstract). I did not read the table for this checkpoint |
| himel7/bias-detector (opened) | 124.6M | Apache-2.0 / open | same | not checked | BABE (card tag), arXiv 2505.13010 | paper claims significant gains over DA-RoBERTa (abstract only). Card unread. **Used 5×2 cross-validation on BABE, so the HF test split may be in its training folds** |
| mediabiasgroup/magpie-babe-ft, cffl/bert-base-styleclassification-subjective-neutral | **unverified** | | | | the cffl model is trained on WNC (search snippet) | |

The BABE-trained models are only clean on BABE if you can show which rows they trained on. They are clean on WNC and MBIB only as far as those sets don't overlap BABE.

**Test sets**

| Set | Location | Paper | Size, languages | Label, labeller | Trained on by |
|---|---|---|---|---|---|
| mediabiasgroup/BABE (opened) | HF default, splits `train` 3,121 / `test` 1,000, columns `text`, `label`, `type`, `label_opinion`, `biased_words`, `outlet` | arXiv 2209.14557 | 4,121 sentences, English | `label` 0/1 = biased wording; trained expert annotators [from my memory of the paper; card says only "annotations by experts"] | roberta-babe-ft, magpie-babe-ft-xlm, himel7 |
| Wiki Neutrality Corpus | `http://bit.ly/bias-corpus` (100 MB zip), mirror `dropbox.com/s/qol3rmn0rq0dfhn/bias_data.zip`; also Kaggle `chandiragunatilleke/wiki-neutrality-corpus` | arXiv 1911.09709, AAAI 2020 | about 180k biased/neutral pairs; English | Wikipedia editors' NPOV edits; no human annotation. 500 pairs carry subcategory labels | cffl model; overlap with the default's data possible [INFERENCE] |
| mediabiasgroup/mbib-base (opened) | HF, split `linguistic_bias`, `mbib-aggregated/linguistic-bias.csv` (also `text_level_bias`, `political_bias`, `hate_speech`, …) | arXiv 2304.13148, SIGIR 2023 | 22 sets, English; CC-BY-NC-ND-4.0 | mixed per source | likely contains BABE rows [INFERENCE] |
| mediabiasgroup/anno-lexical (opened) | HF, files `anno-lexical-{train,dev,test}.parquet`; columns `text`, `label`, `source_name`, `sentence_id`; MIT | arXiv 2411.11081, NAACL Findings 2025 | 48,330 sentences | LLM majority vote | roberta-anno-lexical-ft |
| CheckThat! 2025 Task 1 (subjectivity) | `gitlab.com/checkthat_lab/clef2025-checkthat-lab`, `task1/data` | CLEF 2025 overview, ceur-ws.org/Vol-4038/paper_51.pdf | about 14,000 sentences; ar bg de en it el pl ro uk | SUBJ / OBJ; labeller, licence and file format **unverified** | none of the above |

CheckThat measures subjectivity, not loaded language, so it is a proxy for non-English text.

**Indic coverage:**
- HiBias (Springer, Hindi, 300 articles, 9 bias types): availability unverified.
- Hindi political bias (ACL SRW 2022, 1,388 articles).
- Bangla political bias (ACL BanglaLP 2025, 2025.banglalp-1.5).
- All three are article or stance labels, not sentence-level loaded language, and I found no model for them.

**Pick:** the default, roberta-anno-lexical-ft, roberta-babe-ft, and magpie-babe-ft-xlm for the multilingual angle. Test on BABE `test`, MBIB `linguistic_bias` (dedupe against BABE first), WNC (with the validation caveat above) and CheckThat de/it for the multilingual angle.

**Verdict:** the BABE models have direct in-domain evidence on the one human-labelled set. The default has none published. Whether the default is worse on BABE is untested here. Its training construct (Wikipedia-style revisions) differs from loaded language, so expect a gap in either direction. For non-English text, the evidence is thin: only the XLM-R magpie model is multilingual-capable, and it was fine-tuned on English only.
