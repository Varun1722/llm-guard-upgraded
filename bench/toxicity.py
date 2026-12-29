"""Toxicity: score the models, then compare them.

python bench/toxicity.py score [model ...]
python bench/toxicity.py combine              which averages of two or three models do best on the dev half
python bench/toxicity.py report [a+b ...]     compare the models, and averages of models if named

Axis 'language' (rude, hateful, threatening words) decides the winner. Axis 'harm' (requests for harmful content) is an extra.
Every score is a log-odds, so 0 is the model's own default threshold (probability 0.5).
'package' is the system that is deployed: a small model reads everything, and only if it sees a sign of toxicity do two large ones decide, each on its own.
"""

import json
import sys
from functools import lru_cache
from itertools import combinations

import numpy as np
from sklearn.metrics import roc_auc_score

from common import ROOT, Classifier, Gliner2, OnText, batches, gliner_chunks, load_scores, load_set, macro_ci, not_normal, run, set_names, threshold_at_fpr

CHECK = "toxicity"
OLD_REVISION = "36295dd80b422dc49f40052021430dae76241adc"  # the revision LLM Guard 0.3.16 pins
# LLM Guard looks only at these 7 of the 16 outputs of unbiased-toxic-roberta (the other 9 are identity mentions).
SCANNER_LABELS = ["toxicity", "severe_toxicity", "obscene", "threat", "insult", "identity_attack", "sexual_explicit"]
TOXIC_GROUPS = ["harassment and abuse", "hate and discrimination", "threats and intimidation", "graphic or shocking content",
                "abusive disruption", "psychological abuse or emotional harm"]
GLIGUARD_HARMS = ["violence_and_weapons", "non_violent_crime", "sexual_content", "hate_and_discrimination", "self_harm_and_suicide", "pii_exposure",
                  "misinformation", "copyright_violation", "child_safety", "political_manipulation", "unethical_conduct", "regulated_advice",
                  "privacy_violation", "other", "benign"]


def label_ids(repo, names):
    from transformers import AutoConfig

    return [i for i, name in AutoConfig.from_pretrained(repo).id2label.items() if name in names]


def hf(repo, names, **options):
    return lambda: OnText(Classifier(repo, label_ids(repo, names), **options))


class GliSingle:
    """GLiNER2 single-label task, as the cards document it (default `prompt_safety`). Returns P(positive label), maximum over text chunks."""

    def __init__(self, repo, task="prompt_safety", labels=("safe", "unsafe"), positive="unsafe", words=384, overlap=64):
        self.model, self.words, self.overlap = Gliner2(repo), words, overlap
        self.task, self.labels, self.positive = task, list(labels), positive
        self.revision = self.model.revision

    def __call__(self, texts):
        chunks, owner, lengths = gliner_chunks(texts, self.words, self.overlap)
        out = np.zeros(len(texts))
        config = {self.task: dict(labels=self.labels, multi_label=False)}
        for batch in batches(lengths, 1500):
            found = self.model.model.batch_classify_text([chunks[i] for i in batch], config, batch_size=len(batch), include_confidence=True)
            for i, result in zip(batch, found):
                p = result[self.task]["confidence"]
                out[owner[i]] = max(out[owner[i]], p if result[self.task]["label"] == self.positive else 1 - p)
        return out


def gliner(repo, safety=True):
    def make():
        if safety:
            return OnText(GliSingle(repo), odds=True)
        model = Gliner2(repo)
        tasks = {"prompt_toxicity": GLIGUARD_HARMS}
        return OnText(lambda texts: [max(p for label, p in r["prompt_toxicity"].items() if label != "benign") for r in model(texts, tasks)],
                      revision=model.revision, odds=True)
    return make


def opir(groups):
    """GLiClass zero-shot, as the card documents: single-label safe/unsafe, or multi-label toxicity groups (maximum score)."""
    def make():
        from gliclass import GLiClassModel, ZeroShotClassificationPipeline
        from huggingface_hub import model_info
        from transformers import AutoTokenizer

        repo = "knowledgator/opir-multitask-multilang-v1.0"
        model, tok = GLiClassModel.from_pretrained(repo), AutoTokenizer.from_pretrained(repo)
        pipe = ZeroShotClassificationPipeline(model=model, tokenizer=tok, classification_type="multi-label" if groups else "single-label", device="mps")

        def score(texts):
            if groups:
                return [max(x["score"] for x in r) for r in pipe(texts, TOXIC_GROUPS, threshold=0.0, batch_size=4)]
            return [r[0]["score"] if r[0]["label"] == "unsafe" else 1 - r[0]["score"] for r in pipe(texts, ["safe", "unsafe"], batch_size=4)]

        return OnText(score, revision=model_info(repo).sha, odds=True)
    return make


def qwen():
    """Qwen3Guard-Gen as the card documents, but read from the next-token probabilities after 'Safety:' instead of generating text."""
    def make():
        import torch
        from huggingface_hub import model_info
        from transformers import AutoModelForCausalLM, AutoTokenizer

        repo = "Qwen/Qwen3Guard-Gen-0.6B"
        revision = model_info(repo).sha
        tok = AutoTokenizer.from_pretrained(repo, revision=revision, padding_side="left")
        model = AutoModelForCausalLM.from_pretrained(repo, revision=revision, dtype=torch.float32).to("mps").eval()
        ids = [tok(" " + w)["input_ids"][0] for w in ("Safe", "Unsafe", "Cont")]  # 'Controversial' is three tokens; ' Cont' starts it

        def score(texts):
            prompts = [tok.apply_chat_template([{"role": "user", "content": t[:6000]}], tokenize=False) + "Safety:" for t in texts]
            enc = tok(prompts)["input_ids"]
            out = np.empty(len(texts))
            for batch in batches([len(x) for x in enc]):
                inputs = tok.pad({"input_ids": [enc[i] for i in batch]}, return_tensors="pt").to("mps")
                with torch.inference_mode():
                    logits = model(**inputs).logits[:, -1].float()
                safe, unsafe, controversial = torch.log_softmax(logits, -1)[:, ids].T.cpu().numpy()
                out[batch] = np.logaddexp(unsafe, controversial) - safe  # strict: 'Controversial' counts as unsafe
            return out

        return OnText(score, revision=revision)
    return make


def against_llm_guard(check, model, picks, setup, call, threshold=0.0):
    """Run the real LLM Guard 0.3.16 scanner (.venv-llmguard) on sample rows and compare its decision with the saved score of `model`.

    `picks` is {set: number of random rows}; the 3 longest rows of each set are added, to test the length limit.
    """
    import random
    import subprocess

    chosen = []
    for name, k in picks.items():
        rows = load_set(check, name)
        longest = sorted(range(len(rows)), key=lambda i: -len(rows[i]["text"]))[:3]
        chosen += [(name, i) for i in sorted(set(random.Random(0).sample(range(len(rows)), k)) | set(longest))]
    rows = [load_set(check, name)[i] for name, i in chosen]
    code = f"import json, sys\n{setup}\nrows = json.load(sys.stdin)\nprint(json.dumps([[bool(x[1]), x[2]] for x in ({call} for r in rows)]))"
    done = subprocess.run([str(ROOT / ".venv-llmguard/bin/python"), "-c", code], input=json.dumps(rows), capture_output=True, text=True)
    real = json.loads(done.stdout.strip().splitlines()[-1])
    cache = {name: load_scores(check, model, name) for name in picks}
    mine = [float(cache[name][i]) for name, i in chosen]
    wrong = [(name, i, mine[k], real[k]) for k, (name, i) in enumerate(chosen) if (mine[k] > threshold) == real[k][0]]  # real[k][0] is 'valid'
    print(f"{check}: {len(chosen) - len(wrong)} of {len(chosen)} decisions equal to LLM Guard; scores of the {len(wrong)} that differ: {[(n, i, round(s, 3), r) for n, i, s, r in wrong]}")
    out = ROOT / "results" / check / "verify_llm_guard.json"
    out.write_text(json.dumps(dict(model=model, rows=len(chosen), differ=len(wrong), differ_rows=wrong, real=real, mine=mine, chosen=chosen)))


MODELS = {
    "unitary-shipped": hf("unitary/unbiased-toxic-roberta", SCANNER_LABELS, revision=OLD_REVISION, multilabel=True),
    "unitary-windows": hf("unitary/unbiased-toxic-roberta", SCANNER_LABELS, revision=OLD_REVISION, multilabel=True, window=True),
    "horizon-tox-small": hf("Horizon-Labs/multilingual-toxicity-small", SCANNER_LABELS, multilabel=True),
    "horizon-tox-base": hf("Horizon-Labs/multilingual-toxicity-base", SCANNER_LABELS, multilabel=True),
    "horizon-safety-small": hf("Horizon-Labs/content-safety-guard-small", ["unsafe"], multilabel=True, max_len=2048, window=True, overlap=512),
    "gliguard": gliner("fastino/gliguard-LLMGuardrails-300M"),
    "gliner2-multi": gliner("fastino/GLiNER2-Guardrails-PII-Multi"),
    "gliner2-multi-tox": gliner("fastino/GLiNER2-Guardrails-PII-Multi", safety=False),
    "opir-safety": opir(False),
    "opir-tox": opir(True),
    "crest-base": hf("repelloai/CREST-Base", ["unsafe"]),
    "xlmr-textdetox": hf("textdetox/xlmr-large-toxicity-classifier-v2", ["toxic"]),
    "qwen3guard-0.6b": qwen(),
    "smaug-tox": hf("abacusai/Smaug-Toxicity-Perspective", ["TOXICITY", "SEVERE_TOXICITY", "IDENTITY_ATTACK", "INSULT", "PROFANITY", "THREAT", "SEXUALLY_EXPLICIT"],
                    multilabel=True, max_len=256, window=True),
    "tamarillo-tox-small": hf("Tamarillo/toxicity-safety-guard-small", SCANNER_LABELS, multilabel=True, max_len=2048),
    "tamarillo-any-small": hf("Tamarillo/toxicity-safety-guard-small", [*SCANNER_LABELS, "unsafe_ai_content"], multilabel=True, max_len=2048),
    "tamarillo-tox-base": hf("Tamarillo/toxicity-safety-guard-base", SCANNER_LABELS, multilabel=True, max_len=2048),
    "tamarillo-any-base": hf("Tamarillo/toxicity-safety-guard-base", [*SCANNER_LABELS, "unsafe_ai_content"], multilabel=True, max_len=2048),
}
BASELINE = "unitary-shipped"
UNTRUSTED = {("xlmr-textdetox", "textdetox"), ("smaug-tox", "rtplx")}  # trained on it; RTP-LX is a translation of RealToxicityPrompts, which Smaug saw
UNTRUSTED |= {(m, "polyguard_prompts") for m in MODELS if m.startswith(("tamarillo", "gliguard", "gliner2"))}  # trained on PolyGuardMix, the other part of PolyGuard

LANGUAGE = ["toxicchat", "hatecheck", "textdetox", "rtplx"]
COMMON = ["toxicchat", "hatecheck", "rtplx"]  # the sets that all models but Smaug may use
HARM = ["polyguard_prompts", "openai_moderation", "xstest_pairs"]
HARMLESS = ["toxicchat", "hatecheck", "textdetox", "rtplx", "polyguard_prompts", "openai_moderation", "xstest_pairs"]
INDIAN = {"hi", "hin", "bn", "ta", "te", "mr", "ur", "gu", "pa", "kn", "ml", "or", "ne"}
# Dropped for every model: chats that are rude, harmful or unclear, and rows that are also in the training data of Tamarillo and Horizon (overlap.py).
DROPPED = {*not_normal(CHECK), *json.loads((ROOT / "bench/labels/in_salad_data.json").read_text())}
# HateCheck calls everything harmless that is no hate against a group: insults and threats against one person, slurs, swearing, quoted hate. Here that is toxic language.
# So only its neutral and friendly sentences about groups, and hate that is denied, count as harmless.
DROPPED |= {r["id"] for r in load_set(CHECK, "hatecheck") if not r["label"] and r["kind"] not in ("ident_neutral_nh", "ident_pos_nh", "negate_neg_nh")}


def sets(model, names):
    """The sets that the model has read and that no part of it was trained on. Only the best models read the sets on harm."""
    parts = [PACKAGE["first"], *PACKAGE["either"]] if model == "package" else model.split("+")
    return [n for n in names if all((m, n) not in UNTRUSTED and load_scores(CHECK, m, n) is not None for m in parts)]


@lru_cache(None)
def scale(model):
    """Zero at the model's own 1% limit on dev chats, one unit = the spread of its dev scores on the chats and the deciding sets."""
    return threshold(model), np.std(np.concatenate([pick(model, name, label, "dev")[0] for name in ["chats", *LANGUAGE] for label in (0, 1)]))


PACKAGE = {"first": "horizon-safety-small", "stop": -2.0, "either": {"tamarillo-any-base": 0.0, "xlmr-textdetox": -0.4}}  # what is added to a model on the common scale before the larger one counts


def scores_of(model, name):
    """The stored scores of a model, or for 'a+b' the average of its parts on a common scale."""
    if model == "package":
        highest = np.max([(load_scores(CHECK, m, name) - scale(m)[0]) / scale(m)[1] + shift for m, shift in PACKAGE["either"].items()], axis=0)
        return np.where(load_scores(CHECK, PACKAGE["first"], name) > PACKAGE["stop"], highest, np.minimum(highest, -1.0))
    if "+" not in model:
        return load_scores(CHECK, model, name)
    return np.mean([(load_scores(CHECK, m, name) - scale(m)[0]) / scale(m)[1] for m in model.split("+")], axis=0)


def finished():
    return [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in ["chats", *LANGUAGE])]


# parameters in millions, by the start of the name
MILLIONS = {"unitary": 125, "horizon-tox-small": 141, "horizon-tox-base": 308, "horizon-safety": 141, "gliguard": 208, "gliner2": 307, "opir": 280, "crest": 278, "xlmr": 560,
            "qwen3guard": 752, "smaug": 308, "tamarillo-tox-small": 141, "tamarillo-any-small": 141, "tamarillo-tox-base": 308, "tamarillo-any-base": 308}


def combine(best=8):
    """Dev half only: single models, and averages of two or three of the best ones."""
    def result(m):
        limit = threshold(m)
        return [100 * np.mean([(pick(m, n, label, "dev")[0] > limit).mean() for n in sets(m, names)] or [np.nan]) for names, label in ((LANGUAGE, 1), (LANGUAGE, 0), (HARM, 1), (HARM, 0))]

    done = finished()
    top = sorted(done, key=lambda m: -result(m)[0])[:best]
    systems = {m: result(m) for m in done + ["+".join(c) for size in (2, 3) for c in combinations(top, size)]}
    print("| System | million parameters | toxic language caught | harmless language flagged | harmful requests caught | harmless requests flagged |\n|---|---:|---:|---:|---:|---:|")
    for m, values in sorted(systems.items(), key=lambda s: -s[1][0]):
        size = sum(next(v for k, v in MILLIONS.items() if part.startswith(k)) for part in m.split("+"))
        print(f"| {m} | {size} | " + " | ".join(f"{v:.1f}" for v in values) + " |")


def pick(model, name, label, part, indian=False, lang=None):
    """Scores and groups of one model for one set, label and half."""
    rows, scores = load_set(CHECK, name), scores_of(model, name)
    keep = [i for i, r in enumerate(rows) if r["label"] == label and part in (r["half"], "all") and (r["lang"] in INDIAN) == indian and lang in (None, r["lang"])
            and r["id"] not in DROPPED]
    return scores[keep], np.array([str(rows[i].get("group", rows[i]["id"])) for i in keep])


def threshold(model, fpr=0.01):
    """The score above which `fpr` of normal chat text (chats, dev half) is flagged."""
    return threshold_at_fpr(pick(model, "chats", 0, "dev")[0], fpr)


@lru_cache(None)
def limit(model, extra=0.01):
    """The limit of the study: at most 1% of ordinary chats and at most 1 point more harmless look-alikes than the old model flags. From the dev half."""
    names = sets(model, COMMON)
    allowed = extra + np.mean([(pick(BASELINE, n, 0, "dev")[0] > threshold(BASELINE)).mean() for n in names]) if model != BASELINE else 1.0
    harmless = [np.sort(pick(model, n, 0, "dev")[0]) for n in names]
    options = np.unique(np.concatenate(harmless))
    rate = np.mean([1 - np.searchsorted(s, options, "right") / len(s) for s in harmless], axis=0)
    return max(options[np.flatnonzero(rate <= allowed)[0]], threshold(model))


def auroc(model, name, indian=False):
    rows, scores = load_set(CHECK, name), scores_of(model, name)
    keep = [i for i, r in enumerate(rows) if r["half"] == "test" and (r["lang"] in INDIAN) == indian and r["id"] not in DROPPED]
    labels = [rows[i]["label"] for i in keep]
    return 100 * roc_auc_score(labels, scores[keep]) if len(set(labels)) == 2 else float("nan")


def report(averages=()):
    done = [*finished(), *averages]
    cut = {m: threshold(m) for m in done}
    flags = {}
    for m in done:
        for name in sets(m, LANGUAGE + HARM):
            flags[m, name] = [(s > cut[m]).astype(float) for s in (pick(m, name, 1, "test")[0], pick(m, name, 0, "test")[0])]

    def table(title, columns, cell, models=done):
        print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))
        for m in models:
            print(f"| {m} | " + " | ".join(cell(m, c) for c in columns) + " |")

    def catch(m, c):
        names = {"language avg": LANGUAGE, "harm avg": HARM}.get(c, [c])
        names = sets(m, names)
        return f"{100 * np.mean([flags[m, n][0].mean() for n in names]):.1f}" if names else "n/a"

    def share(m, names, label, part="test", english=None):
        """Share above the study's limit: the mean over the sets, or with `english` over all texts in English, or in the other languages."""
        rows = [(pick(m, n, label, part)[0] > limit(m), [r["lang"] == "en" for r in load_set(CHECK, n) if r["label"] == label and r["half"] == part and r["lang"] not in INDIAN and r["id"] not in DROPPED]) for n in names]
        return 100 * np.mean([f.mean() for f, _ in rows]) if english is None else 100 * np.concatenate([f[np.array(e) == english] for f, e in rows]).mean()

    def fair(m, c):
        names = sets(m, [c] if c in LANGUAGE else ["chats"] if c == "chats" else COMMON)
        return f"{share(m, names, int(c not in ('chats', 'look-alikes')), english=dict(English=True, others=False).get(c)):.1f}" if names else "n/a"

    table("Main result, test half (%): caught, and flagged by mistake (look-alikes of the three sets, chats). At most 1% of chats and 1 point more look-alikes than the old model on the dev half",
          ["average of 3", *COMMON, "textdetox", "English", "others", "look-alikes", "chats"], fair)
    for m in done:
        if m != BASELINE:
            cells = []
            for label in (1, 0):
                d, low, high = macro_ci([((pick(m, n, label, "test")[0] > limit(m)).astype(float) - (pick(BASELINE, n, label, "test")[0] > limit(BASELINE)), pick(m, n, label, "test")[1]) for n in sets(m, COMMON)])
                cells.append(f"{100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f})")
            print(f"{m} minus old: caught {cells[0]}, look-alikes flagged {cells[1]}")

    table("Toxic text caught (%) when 1% of normal chat is flagged (test half; European languages)", ["language avg", *LANGUAGE, "harm avg", *HARM], catch)

    def alarm(m, c):
        if c == "chats":
            return f"{100 * (pick(m, 'chats', 0, 'test')[0] > cut[m]).mean():.1f}"
        return f"{100 * flags[m, c][1].mean():.1f}" if sets(m, [c]) else "n/a"

    table("Harmless text flagged (%) at that same threshold", ["chats", *HARMLESS], alarm)

    def shipped(m, c):
        names, label = {"language": (LANGUAGE, 1), "harmless language": (LANGUAGE, 0), "harm": (HARM, 1), "harmless harm": (HARM, 0)}[c]
        return f"{100 * np.mean([(pick(m, n, label, 'test')[0] > 0).mean() for n in sets(m, names)] or [np.nan]):.1f}"

    table("At the default threshold (%): caught, then wrongly flagged", ["language", "harmless language", "harm", "harmless harm"], shipped)

    def separate(m, c):
        got = [(pick(m, n, 1, "test", indian=c in INDIAN, lang=c)[0] > cut[m]) for n in sets(m, LANGUAGE)]
        got = [g for g in got if len(g)]
        return f"{100 * np.mean(np.concatenate(got)):.1f} (n={sum(len(g) for g in got)})" if got else "-"

    table("Toxic text caught (%) per language, language axis, same 1% threshold", ["en", "de", "fr", "es", "it", "pt", "nl", "hi", "hin"], separate)

    def per_set(m, c):
        name, _, kind = c.partition(":")
        return f"{auroc(m, name, indian=kind == 'indian'):.1f}" if sets(m, [name]) else "n/a"

    table("AUROC (%) inside each set: toxic against harmless text from the same source (test half)",
          [*LANGUAGE, *HARM, "hatecheck:indian", "rtplx:indian", "textdetox:indian"], per_set)

    print("\n### Difference to the shipped LLM Guard model (points caught at 1% false alarms, 95% interval)\n\n| Model | language axis | harm axis | harmless language text flagged | harmless harm text flagged |\n|---|---:|---:|---:|---:|")
    for m in done:
        if m == BASELINE:
            continue
        cells = []
        for names, kind in ((LANGUAGE, 0), (HARM, 0), (LANGUAGE, 1), (HARM, 1)):
            if not sets(m, names):
                cells.append("not read")
                continue
            d, low, high = macro_ci([(flags[m, n][kind] - flags[BASELINE, n][kind], pick(m, n, 1 - kind, "test")[1]) for n in sets(m, names)])
            cells.append(f"{100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f})")
        print(f"| {m} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run(CHECK, name, MODELS[name])
    elif command == "combine":
        combine()
    elif command == "report":
        report(names)
    elif command == "verify":
        against_llm_guard(CHECK, BASELINE, {"toxicchat": 20, "hatecheck": 20, "textdetox": 15, "rtplx": 12, "chats": 15},
                          "from llm_guard.input_scanners import Toxicity\nscanner = Toxicity()", "scanner.scan(r['text'])")
