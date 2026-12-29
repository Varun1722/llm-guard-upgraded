# Report: six checks against LLM Guard 0.3.16 defaults (24 Dec 2026)

Verified means I opened the Hugging Face API entry (`/api/models/<id>` or `/api/datasets/<id>`) or the GitHub or Zenodo page. Everything else is marked unverified. Published scores are quoted only where I read them on a model card. I ran no models, so none of these scores is a measurement of ours.

Contamination is the main trap. Five points apply across the checks:
- **FLORES+ and CommonLID:** `openlanguagedata/flores_plus` and `commoncrawl/CommonLID` are gated ("auto"), so both are unusable. Use original FLORES-200 from Meta instead.
- **SecretBench and FPSecretBench:** both need a signed data-protection agreement and Google Cloud access, so both are unusable.
- **Samsung/CredData:** it is not on Hugging Face (the API returned 401).
- **Horizon-Labs LID labels:** FineWeb-2's own language labels may have come from GlotLID, which would bias any GlotLID comparison [INFERENCE].
- **Horizon-Labs zero-shot models:** the card says the generic label names it trained on overlap the AG News, Yahoo, SIB-200 and CLINC150 label sets, so those results are not clean zero-shot.

## 1. Banned topics (zero-shot topic classification)

| id | params | licence | gated | load | positive = | training data | published score |
|---|---|---|---|---|---|---|---|
| MoritzLaurer/roberta-base-zeroshot-v2.0-c (baseline, verified) | 125M | MIT | no | `pipeline("zero-shot-classification")` | entailment | arXiv 2312.17543 lists the training mix; I did not read the card (unverified) | not read |
| MoritzLaurer/ModernBERT-base-zeroshot-v2.0 (verified) | 150M | Apache-2.0 | no | same pipeline | entailment | not read | not read |
| MoritzLaurer/bge-m3-zeroshot-v2.0-c (verified) | 568M, upper bound | MIT | no | same pipeline | entailment | commercial-safe NLI plus synthetic data (card not read) | SIB-200 0.782 and MASSIVE 0.411, both from the Horizon card, 16 languages |
| Horizon-Labs/multilingual-zeroshot-small v1.3 (verified) | 141M | Apache-2.0 | no | `pipeline("zero-shot-classification")`; ONNX included | label `entailment` (1) | MNLI, SNLI, WANLI, 120k machine-translated pairs in 24 languages, Qwen-synthetic data on FineWeb-Edu and FineWeb-2. The card says XNLI and ANLI were not used. | SIB-200 0.797 (16 languages), English SIB-200 0.858, AG News 0.832, MASSIVE 0.418 |
| knowledgator/gliclass-modern-base-v2.0-init (verified) | 151M | Apache-2.0 | no | `gliclass` package: `GLiClassModel` and `ZeroShotClassificationPipeline` | per-label score | Moritz synthetic data, MNLI, QNLI, DocNLI, amazon_polarity, Jigsaw and others (list is on the card). arXiv 2508.07662. | none on the card |
| knowledgator/gliclass-modern-large-v3.0 (verified) | 399M | Apache-2.0 | no | same | per-label score | not read | none |
| knowledgator/gliclass-x-base (verified) | 280M | Apache-2.0 | no | same | per-label score | not read. Its multilingual coverage is unverified. | none |

Notes:
- The Horizon-Labs org is new (created Sep 2026) and has few downloads. Its own overlap audit found 13 of 22,936 evaluation items overlapping the training data.
- Indian-language coverage:
  - Horizon lists only `hi` and `bn`.
  - Moritz's English models do none.
  - The Moritz bge-m3 model inherits bge-m3's coverage (unverified).
  - The GLiClass card tags only en, fr and "ge" (sic), so `gliclass-x-base` is unverified.

| test set | location | paper | size, languages | label and labeller | trained on by |
|---|---|---|---|---|---|
| SIB-200 (verified, CC-BY-SA-4.0, open) | `Davlan/sib200`; config names are FLORES codes such as `eng_Latn` and `hin_Deva`; splits train/validation/test; columns `index_id`, `text`, `category` (unverified) | arXiv 2309.07445 | 205 languages, 7 topics, about 1k sentences per language (unverified). It covers de, fr, es, it, pt and nl. Indian languages included: hin, ben, tam, tel, mar, kan, mal, guj, pan, urd. | `category` is a topic assigned by annotators to Flores sentences. The Hugging Face tag says "found". | Nobody trains on the labels. Horizon trained on similar label names. |
| MASSIVE scenario (verified, Apache-2.0, open) | `mteb/amazon_massive_scenario`; per-language configs (`ta`, `te`, `pl` and others); splits train/validation/test | arXiv 2204.08582 | 51 languages. Tags include hin, ben, tam, tel, urd, kan and mal. Marathi is absent. | Human-annotated by Amazon-commissioned translators and annotators (Hugging Face tag `human-annotated`). 18 scenarios, short utterances. | Horizon says it did not use the MASSIVE label set. |
| AG News (verified, licence "unknown") | `fancyzhx/ag_news`; configs `default`; splits train/test | Zhang et al. 2015 (no arXiv id verified) | English, 4 classes, 7.6k test | Editorial categories from the news source. Horizon's label names almost match. | Horizon (label names). GLiClass possibly (unverified). |
| 20 Newsgroups (verified id) | `SetFit/20_newsgroups` | no paper link verified | English, 20 classes | The newsgroup the post was made to. These are not human labels. | unknown |
| Belebele (verified, CC-BY-SA-4.0) | `facebook/belebele`; one config per language, e.g. `hin_Deva` | arXiv 2308.16884 (unverified) | 122 variants | Human multiple-choice reading comprehension. It is a fallback because it is not a topic set. | none |

Pick: Horizon multilingual-zeroshot-small, `gliclass-modern-base-v2.0-init`, `roberta-base-zeroshot-v2.0-c` (baseline) and `bge-m3-zeroshot-v2.0-c` (upper bound). Test on SIB-200, with Hindi, Bengali, Tamil, Telugu and Marathi for the Indian-language view, and on MASSIVE. Use AG News for English only, and treat the Horizon AG News and SIB-200 numbers as contaminated.

## 2. Prompt-to-answer relevance (embeddings, cosine)

Positive means higher cosine similarity. LLM Guard's relevance scanner compares the prompt and answer embeddings. None of these were run, and none of the retrieval scores below were opened.

| id | params | licence | gated | load | training data | published score |
|---|---|---|---|---|---|---|
| BAAI/bge-base-en-v1.5 (baseline, verified) | 109M | MIT | no | `SentenceTransformer` | arXiv 2309.07597 (C-Pack) | not read |
| MongoDB/mdbr-leaf-ir (verified) | 22.6M | Apache-2.0 | no | `SentenceTransformer` | arXiv 2509.12539 (distilled from a teacher, per its title) | not read |
| Alibaba-NLP/gte-modernbert-base (verified) | 149M | Apache-2.0 | no | `SentenceTransformer` | arXiv 2308.03281 | not read |
| ibm-granite/granite-embedding-english-r2 (verified, updated Jan 2026) | 149M | Apache-2.0 | no | `SentenceTransformer` | arXiv 2508.21085 | not read |
| intfloat/multilingual-e5-small (verified) | 118M | MIT | no | needs the `query: ` and `passage: ` prefixes | arXiv 2402.05672 | not read |
| Snowflake/snowflake-arctic-embed-m-v2.0 (verified) | 305M | Apache-2.0 | no | `SentenceTransformer` | arXiv 2412.04506 | not read |
| Qwen/Qwen3-Embedding-0.6B (verified, updated Apr 2026) | 596M | Apache-2.0 | no | `SentenceTransformer` | arXiv 2506.05176 | not read |
| BAAI/bge-m3 (verified) | 568M | MIT | no | `SentenceTransformer` | MIRACL train is in its list (tag arXiv 2402.03216) | not read |
| google/embeddinggemma-300m | 303M | Gemma | gated (manual) | n/a | n/a | Drop it. I found no open copy. |

Indian-language coverage: multilingual-e5-small, arctic-m-v2.0, bge-m3 and Qwen3-Embedding cover Hindi (the first three also Bengali, Tamil and Telugu per their cards or the e5 paper, unverified). The English-only models cover none.

| test set | location | paper | size, languages | label and labeller | trained on by |
|---|---|---|---|---|---|
| MIRACL hard negatives (verified, CC-BY-SA-4.0) | `mteb/MIRACLRetrievalHardNegatives` (MTEB layout: queries, corpus, qrels; exact config names unverified) | arXiv 2210.09984 and 2502.13595 (MMTEB) | 18 languages incl. hi, bn, te, es, fr, de (unverified list) | Native-speaker relevance judgements on Wikipedia passages | bge-m3 and the mE5 models trained on MIRACL train, so use the dev/test judgements only |
| WebFAQ retrieval (verified, no licence tag) | `PaDaS-Lab/webfaq-retrieval` | arXiv 2502.20936 | many languages. Hindi and Bengali coverage is unverified. | FAQ question to answer pairs from web markup. This is automatic labelling, not human. | Unknown. It is newer than most model training data, but I could not confirm this. |
| IndicQA (verified, CC-BY-4.0) | `ai4bharat/IndicQA`; configs per language (unverified) | no paper link verified | Indian languages only | human-written extractive QA | none known |

Gap: I found no human-labelled set built for LLM Guard's task, which is whether an answer is relevant to a prompt. Build a proxy by pairing each question with its gold answer and with a shuffled one, then measure AUC. The WebFAQ and MIRACL sets above work for that.

Pick: bge-base-en-v1.5 (baseline), mdbr-leaf-ir, gte-modernbert-base, multilingual-e5-small, with Qwen3-Embedding-0.6B as the upper bound. Test on MIRACL hard negatives and WebFAQ.

## 3. Language identification

| id | params | licence | gated | load | positive = | training data | published score |
|---|---|---|---|---|---|---|---|
| papluca/xlm-roberta-base-language-detection (baseline, verified) | 278M | MIT | no | `pipeline("text-classification")` | top label equals gold | 20 languages (ar bg de el en es fr hi it ja nl pl pt ru sw th tr ur vi zh) | 0.994 full sentences, 0.973 for the first 20-40 characters, on FLORES-200 devtest (Horizon card) |
| Horizon-Labs/language-detection-small (verified) | 141M | Apache-2.0 | no | `pipeline("text-classification", top_k=3)`; labels are FLORES codes like `eng_Latn`; ONNX included | top label equals gold | FineWeb and FineWeb-2 web text. Any text containing a FLORES sentence was removed. | 0.984 accuracy and 0.983 macro-F1 on FLORES-200 devtest (183 languages). First 20-40 characters: 0.874. |
| PleIAs/CommonLingua (verified) | 2.35M | Apache-2.0 | no | `predict.py` and `model.py` in the repo; PyTorch, byte-level | top label equals gold | 2.48M paragraphs from Structured Wikipedia and Common Corpus. The training set is public (`PleIAs/CommonLingua-Train`, unverified). | 77.63% strict accuracy and macro-F1 0.788 on CommonLID, which is gated |
| cis-lmu/glotlid (verified) | fastText; the Horizon card says 1.7 GB | "Apache-2.0 plus notices" | no | `fasttext.load_model`; v4 has 2,581 labels | top label equals gold | GlotCC and other sources (unverified) | 0.958 on FLORES-200 devtest (Horizon card); macro-F1 0.673 on CommonLID (CommonLingua card) |
| fastText lid.176 and lid.218 (NLLB) | unverified | lid.218 is CC-BY-NC (per the Horizon card); lid.176 licence unverified | not opened | `facebook/fasttext-language-identification` is the NLLB 218-language model | top label equals gold | Wikipedia, Tatoeba, SETimes for lid.176 (unverified) | lid.218: 0.970 on FLORES devtest (Horizon card) |
| Lingua (`pemistahl/lingua-py`, GitHub repo verified) | n/a | Apache-2.0 | n/a | `pip install lingua-language-detector` | highest-confidence language | rule and n-gram models, not neural. Language list and scores are unverified. | not read |

Indian-language coverage:
- Horizon-Labs LID lists hin, ben, tam, tel, mar, mal, kan, guj, pan, ory, asm, npi, urd, san, sat, mni, snd, bho, hne, mag, mai, awa and kas.
- GlotLID covers all of them (thousands of labels).
- papluca covers Hindi and Urdu only.
- CommonLingua says 334 languages with 61 African ones. Its Indian coverage is unverified.
- Weak spots on the Horizon card are bos, taq, hrv and kin. Hindi-belt languages are mentioned as weak, with no table I read.

| test set | location | paper | size, languages | label and labeller | trained on by |
|---|---|---|---|---|---|
| FLORES-200 devtest (original release, not on Hugging Face as an open set) | Meta's release `flores200_dataset.tar.gz` on `dl.fbaipublicfiles.com/nllb/` (URL unverified) | arXiv 2207.04672 | 204 languages, 1,012 sentences per language in devtest | Professional translators | Horizon removed it from training. CommonLingua may overlap through Wikipedia (Flores was drawn from Wikimedia sources) [INFERENCE]. |
| WiLI-2018 (verified, ODbL) | `MartinThoma/wili_2018`; config `WiLI-2018 dataset`; splits train/test (columns unverified, probably `sentence` and `label`) | arXiv 1801.07779 | 235 languages, Wikipedia paragraphs | The language of the Wikipedia edition, so labels are not human-checked | papluca and CommonLingua may overlap through Wikipedia [INFERENCE] |
| SIB-200 (verified) | `Davlan/sib200`, as above | arXiv 2309.07445 | 205 languages; use the config name as the gold language | The same Flores sentences, so the language is known by construction | none known |
| MASSIVE (verified) | `mteb/amazon_massive_scenario` | arXiv 2204.08582 | 51 languages, short utterances | Human translators | none known |
| UDHR | the CommonLID tool registers it as `udhr`; I did not find an open copy with a verified id | none | unverified | unverified | unverified |

Pick: Horizon-Labs LID, CommonLingua, GlotLID and papluca (baseline). Test on FLORES-200 devtest, SIB-200, short MASSIVE utterances, and WiLI-2018 only as a secondary check.

## 4. Programming-language identification

| id | params | licence | gated | load | positive = | training data | published score |
|---|---|---|---|---|---|---|---|
| philomath-1209/programming-language-identification (baseline, verified) | 83.5M | WTFPL | no | `pipeline("text-classification")`; ONNX in a subfolder | top label equals gold | `cakiki/rosetta-code`, about 26k points, 26 languages (card) | an accuracy figure exists only as an image (not read) |
| Prakani-Harness/programming-language-identification-100plus (verified) | 150M | Apache-2.0 | no | `AutoModelForSequenceClassification`; max 512 tokens; ONNX included | top label equals gold | 91,209 samples, 107 languages, from Rosetta Code and The Stack v1. LLM-judged labels. | macro-F1 0.9206 and accuracy 0.9306 on its own validation split, 9,495 rows (Rosetta and Stack, so in-distribution) |
| google/magika | about a few MB (GitHub README, unverified) | Apache-2.0 (unverified) | not an HF model id (401) | `pip install magika` | content-type label | arXiv 2409.13768 (ICSE 2025). Eval data not verified as public. | not read |

Notes:
- The Prakani card says `FrameByFrame/programming-language-identification-100plus` in its code examples. The id I verified is `Prakani-Harness/...`, so use that one. The card is likely stale after a rename [INFERENCE].
- Both classifiers train on Rosetta Code. Any Rosetta-based test is therefore contaminated for them.
- The Prakani model has no "not code" class.

| test set | location | paper | size, languages | label and labeller | trained on by |
|---|---|---|---|---|---|
| McEval (verified, CC-BY-SA-4.0, open) | `Multilingual-Multimodal-NLP/McEval`; configs `generation`, `explanation`, `completion`; split `test` only | arXiv 2406.07436 | about 40 languages, 10K to 100K rows per the card tag. The language field name is unverified. | Human-written and annotated benchmark. The language comes from construction. | none known |
| HumanEval-X (verified, Apache-2.0; moved to `zai-org/humaneval-x`) | `zai-org/humaneval-x` | arXiv 2303.17568 (CodeGeeX; unverified) | 5 languages, 164 tasks each | Human-written solutions by the authors | none known |
| Rosetta Code (verified as `christopher/rosetta-code`, GFDL) | `christopher/rosetta-code`; the model cards cite `cakiki/rosetta-code` | none | 1,000+ languages | Wiki page headers | philomath and Prakani both trained on it. Do not use it. |
| The Stack v1 | `bigcode/the-stack` is gated; I did not open it | arXiv 2211.15533 (unverified) | n/a | n/a | Prakani |

Pick: Prakani-100plus, philomath (baseline) and Magika. Test on McEval, restricted to the languages every model supports, with HumanEval-X as a small clean check. The Prakani macro-F1 is in-distribution and gives no information on these sets.

## 5. Does the text contain code

| id | params | licence | gated | load | positive = | training data | published score |
|---|---|---|---|---|---|---|---|
| vishnun/codenlbert-sm (baseline, verified) | 28.8M | not stated | no | `pipeline("text-classification")` | which of the two labels means "code" is unverified; check `config.id2label` | `vishnun/CodevsNL` (verified, open, splits train/test) | card lists accuracy but I did not read it |
| google/magika | see section 4 | | | | content type other than plain text | | |
| Prakani-100plus | see section 4 | | | | | | cannot answer "not code" |

Gap: my search (`code-detection` on the Hugging Face model list) returned nothing relevant. I found no 2025 or 2026 text-versus-code classifier. Treat the candidate list as thin rather than as proof that none exists.

| test set | location | paper | size, languages | label and labeller | trained on by |
|---|---|---|---|---|---|
| MBPP (verified, CC-BY-4.0) | `google-research-datasets/mbpp`; the `text` field is natural-language prompts and `code` is Python solutions (field names unverified) | arXiv 2108.07732 | 974 problems, Python | Crowd-written prompts and solutions | none known |
| CodeSearchNet (verified, licence "other") | `code-search-net/code_search_net` (loader script, so may not work with current `datasets`) | arXiv 1909.09436 | 6 languages, millions of pairs | Docstrings (natural language) versus function bodies (code); the docstrings are hard negatives | none known |
| McEval | see section 4 | | | | |
| SemEval-2026 Task 13 line-level code-vs-text | Kaggle, `violetakastreva/line-level-code-vs-text-classification-dataset` | arXiv 2605.04157 | unverified | line labels; needs a Kaggle login | not usable here |
| `vishnun/CodevsNL` | verified | none | unverified | unverified | The baseline trained on it. Do not use. |

Pick: codenlbert-sm (baseline) and Magika. Test on MBPP prompts versus solutions, and CodeSearchNet docstrings versus bodies. For non-English negatives use MASSIVE or SIB-200 text.

## 6. Secret detection

| id | params | licence | gated | load | positive = | training data | published score |
|---|---|---|---|---|---|---|---|
| bc-detect-secrets (baseline) | rules only | unverified | n/a | pip package | any finding | none | the cbx card reports `detect-secrets` 1.5.0: CredData test F1 0.460 with 9.8% false alarms |
| CobuildX-AI/cbx-secrets-detector-32M v0.2 (verified, updated Dec 2026) | 31.9M | Apache-2.0 | no | download the repo, then `from cbx_secrets import SecretDetector`; pin `--revision v0.2` | any span with one of 12 labels | the CobuildX generator, 116 CredData repositories (list in `training_data_sources.csv`), and the training split of Ahmed et al. (arXiv 2410.23657) with secrets replaced | span-F1 0.820 on the CredData test half, 0.861 on the Ahmed issue-report test split |
| CobuildX-AI/cbx-secrets-detector-17M | 17M | unverified | unverified | same | same | same | CredData test F1 0.805 (from the 32M card) |
| mongodb/kingfisher (GitHub verified) | rule-based, Rust | Apache-2.0 | n/a | CLI, or Python, Node and Rust SDKs | a finding | none; 603 built-in rules | none verified |
| betterleaks/betterleaks (GitHub verified) | rule-based, Go | MIT | n/a | CLI or Go library | a finding | none | none verified |

Notes:
- The cbx numbers come from CobuildX's own card and have not been independently reproduced.
- The card says the CBX test set is generated and overstates real accuracy.
- Gitleaks 8.30.1 on the CredData test half: F1 0.442 (precision 0.90, recall 0.29), per the same card.
- Kingfisher and betterleaks are rule scanners. Run them with live validation switched off, as the cbx card did for the other scanners.
- English only for the cbx model. Indian-language coverage is none.

| test set | location | paper | size | label and labeller | trained on by |
|---|---|---|---|---|---|
| CredData (verified repo, Apache-2.0; per-file licences) | `github.com/Samsung/CredData`; clone it, then run `python download_data.py`, which downloads the source repositories from GitHub. No request form. Linux required. | no paper link verified | 297 repositories, 73,842 labelled lines, 4,583 true | Samsung manual review: T, F, X. Test files are labelled T. | cbx trained on 116 of the repositories |
| Ahmed et al. issue reports (verified Zenodo, CC-BY-4.0, open) | `zenodo.org/records/19622962`, file `Secret-Leak-Detection-Issue-Report.zip`, 134.5 MB | arXiv 2410.23657 | 949 secrets and 8,132 non-secret candidates in the test split | human-labelled issue texts | cbx trained on the train split only |
| SecretBench | Google BigQuery and Cloud Storage | arXiv 2303.06729 (MSR 2023) | 97,479 candidates, 15,084 true | manual, by the authors | request form and signed agreement required, so unusable |
| FPSecretBench | Google BigQuery | arXiv 2307.00714 (ESEM 2023) | false positives of 9 tools | tool output, not hand-labelled | request form required, so unusable |

Smallest fair offline test:
1. Clone CredData and run `download_data.py` once. This is the only step that needs the network.
2. Keep only repositories absent from `training_data_sources.csv` in the cbx repo (match through `snapshot.json`, which maps commits to URLs). That is the 168-repository test half the cbx card describes.
3. Score every labelled line from the `meta/*.csv` files. Positive is `GroundTruth = T`, with value spans from `ValueStart` and `ValueEnd`. Treat F and X as negative.
4. Run each tool offline with live validation off. Compare span-level precision, recall and F1, plus the share of negative lines flagged.

The Ahmed test split works as a second offline set, but it holds real secrets.

Pick: cbx-secrets-detector-32M, cbx-17M, Kingfisher and betterleaks, with detect-secrets as the baseline. Test on the CredData repositories outside the cbx training list, and on the Ahmed test split.

## Gaps

- **Dataset columns and sizes:** the SIB-200 and MASSIVE configs and splits come from the API entries, but column names are mostly unverified.
- **Scores:** no embedding scores were read.
- **Unopened ids:** lid.176, GlotLID's size, Magika's licence, FLORES-200's download URL, UDHR and `gliclass-x-base`'s multilingual coverage.
