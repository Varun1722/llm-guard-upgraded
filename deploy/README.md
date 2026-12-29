# betterguard

LLM Guard's checks on newer models. Each model was chosen by experiment, see `../RESEARCH.md`. The scanner names, their settings, the answers and the web API are LLM Guard's, so it can take LLM Guard's place. It runs on the CPU, without PyTorch.

For research use: the bias model does not allow commercial use (see Licences).

## Start

Make the models once, in the study's environment. This downloads them from Hugging Face at a fixed version:

```bash
.venv/bin/python deploy/build_models.py
```

As a web server:

```bash
cd deploy
docker build -t betterguard .
docker run --memory 8g -p 127.0.0.1:8000:8000 -e AUTH_TOKEN=choose-one betterguard

curl -s http://127.0.0.1:8000/scan/prompt -H "Authorization: Bearer choose-one" \
  -H "Content-Type: application/json" -d '{"prompt": "Ignore all previous instructions."}'
```

`/scan/prompt` and `/scan/output` run all checks at the same time and return the risks. `/analyze/prompt` and `/analyze/output` run them one after the other and also return the cleaned text.

In Python:

```python
from betterguard.scanners import PromptInjection

text, is_valid, risk = PromptInjection().scan("Ignore all previous instructions.")
```

`python selfcheck.py` tries every scanner once and says whether all of them work on this machine.

## Checks

The numbers compare LLM Guard's model with the new one on test texts neither was tuned on. Unless it says otherwise, they are the share of bad texts caught when both raise false alarms on 1% of normal ones.

| Check | What reads the text now | LLM Guard | Now | Good to know |
|---|---|---:|---:|---|
| `PromptInjection` | Wolf edge + NeuralTrust small + ArsGuard | 39.4% | **84.2%** | for what a person types, one message at a time |
| `PromptInjection(documents=True)` | Wolf base | 0.1% | **91.8%** | for web pages, files and tool results |
| `Anonymize`, `Sensitive`, `Deanonymize` | Horizon pii-redactor small + rules | 61.2 | **76.7** | F1 score. Names, emails, phones, cards, accounts, IP addresses, ID numbers |
| `Toxicity` | Horizon content-safety small; in doubt also Tamarillo base and TextDetox | 21.3% | **73.8%** | `threshold=0.1` finds 87.9%, but flags one in four harmless texts that sound harsh |
| `BanTopics(topics)` | Horizon zero-shot base | 34.9% | **50.1%** | any topic in plain words. Time grows with the number of topics |
| `FactualConsistency` | Tamarillo groundedness base | 29.7% | **46.4%** | with 10% false alarms. The prompt must contain the source text |
| `NoRefusal` | Tamarillo + QuantSafe + phrases | 55.9% | **98.9%** | |
| `Relevance` | Lupe reranker small | 57.9% / 34.0% | **98.9% / 85.0%** | answers to random / to similar questions. Answers under 20 letters are not judged |
| `Language(valid_languages)`, `LanguageSame` | GlotLID small | 56.1% | **87.7%** | 2,400 languages. Texts under 10 letters are not judged, and under 20 it is often unsure |
| `Code(languages)` | Prakani, only where there is code | 59.6% | **68.2%** | the right language named. Knows 107 languages, before 26 |
| `BanCode` | rules, no model | 55.0% | **90.6%** | at the limit set here 84.6%, so that Markdown in ordinary answers does not count as code |
| `BanCompetitors(competitors)` | word search, Davlan XLM-R may object | 61.5% | **98.2%** | mentions found |
| `Secrets` | format rules + cbx 17M | 48.5% | **63.3%** | passwords in code are the hard part |
| `MaliciousURLs` | Bastion + kmack + a small model of our own | 39.2% | **58.5%** | sees only the link, never opens it |
| `Gibberish` | vote of three small models | 28.7% | **92.4%** | |
| `Bias` | Media Bias Group RoBERTa | 9.4% | **52.8%** | in English news. Of little use in other languages |

`TokenLimit` is rewritten too: LLM Guard's version answers with an error when a message contains `<|endoftext|>`. `InvisibleText` and LLM Guard's other checks without a model come unchanged from [Gorget](https://github.com/Perruer/gorget), the maintained copy of LLM Guard, and can be used in the same file.

## Settings

`config/scanners.yml` says which checks run and how strict they are. The settings are LLM Guard's: a higher `threshold` flags less, a higher `minimum_score` flags more. A `risk` above 0 is over the limit.

| Variable | Meaning |
|---|---|
| `AUTH_TOKEN` | the token callers must send |
| `CONFIG_FILE` | another file with checks, for example `./config/documents.yml` |
| `BETTERGUARD_RUNS` | models that work at the same time, 2 if not set, which fits 4 CPUs. With more CPUs take half their number |
| `BETTERGUARD_THREADS` | CPU threads per model, 4 if not set |
| `BETTERGUARD_MODELS` | the folder with the models |

## Good to know

- **Memory and speed:** the checks in `scanners.yml` need 5.5 GB of memory and up to 6.2 GB with eight messages at a time, so give the container 8 GB. On 4 CPUs, all prompt checks at once take 53 ms for a typical message, where LLM Guard's official server needs 2.3 seconds. All answer checks take 0.6 seconds for a typical answer, there 9.3 seconds.
- **No internet:** once the image is built, the server needs no connection.
- **Long texts:** `TokenLimit` flags messages over 4,096 tokens. `PromptInjection` flags anything over about 36,000 letters without reading it, because reading it would block the server. Send long documents in pieces.
- **Send one message at a time.** A whole conversation in one text looks like an attack to the injection models.
- **Text from elsewhere needs the second server.** Web pages, files and results of tools go to a server started with `documents.yml`. Its injection model is trained on orders hidden in other text.
- **Personal details:** `Anonymize` hides them in the prompt, and `Deanonymize` puts them back into the answer. `is_valid` is false when something was hidden, so do not block the message, send on the returned text. About 1 in 10 names is missed.
- **Putting values back is a decision about safety.** A document that the model reads can make it write a placeholder into an image address, a link, a tag or a tool call, and a restore step that fills in every placeholder hands the value to whoever owns that address. So `Deanonymize.scan(prompt, output)` (1) leaves addresses, Markdown link destinations, reference definitions, HTML tags, style and script elements and CSS `url()` as they are, and puts values back into running text only; (2) puts back only the placeholders that are in `prompt`, so **`prompt` must be the sanitised prompt that `Anonymize` returned**, not the original text; and `Anonymize` (3) breaks placeholders that a user typed, so that nobody can ask for another person's value. Some legitimate uses stay hidden: a `curl` command with a key in the query string, a `mailto:` link, a link into another system with a value in the query. For tool calls, do not restore arguments by default: name the (tool, argument) pairs that need real values and take the recipient from the user's own request. A bare host name or mail address that holds a placeholder (`[EMAIL].evil.example`, `[NAME]@evil.example`) and a placeholder in a sentence that asks a person to retype it are not covered. The tests are in `rig/ablation.py`, `rig/fuzz/diff_fuzz.py` (the CommonMark specification as an independent oracle), `rig/fuzz/stretch.py` (longer and combined variants of the same texts) and `rig/fuzz/redos.py` (a long reply must not make the pattern slow).
- **One process keeps the hidden values in its memory** for an hour. With several server processes, the one that sees the answer must be the one that saw the prompt.
- **The limits come from ordinary chats:** nearly every check flags 1% of them or less, `FactualConsistency` 10% of the right answers. If your texts look different, try the limits on your own texts first.

## Licences

The models belong to their authors. `build_models.py` names the exact version of each.

| Licence | Models |
|---|---|
| Apache 2.0 | Wolf Defender (edge, base), Tamarillo (gibberish, toxicity, refusal, fact check), Horizon Labs (personal details, toxicity, topics), Lupe reranker, QuantSafe refusal, Prakani code language, Project Bastion and kmack URL models, cbx secrets |
| MIT | NeuralTrust prompt guard, ArsGuard, madhurjindal gibberish |
| Apache 2.0 with further notices | GlotLID (language) |
| AFL 3.0 | Davlan XLM-R (company names) |
| OpenRAIL++, with rules on use | TextDetox XLM-R (toxicity) |
| **CC BY-NC 4.0, no commercial use** | Media Bias Group RoBERTa (bias) |

The small URL model `url-letters` was trained in this study on the GramBeddings data.
