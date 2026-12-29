"""Gibberish (LLM Guard scanner Gibberish): score the models, then compare them.

python bench/gibberish.py score [model ...]
python bench/gibberish.py report
python bench/gibberish.py match

Scores are log-odds of 'gibberish' (for the perplexity models: mean negative log-likelihood per token).
"""

import sys

import numpy as np
from scipy.special import expit, logit

from common import ROOT, Classifier, OnText, batches, load_scores, load_set, macro_ci, run, set_names
from language import device_check

CHECK = "gibberish"
BASELINE = "madhur-shipped"
SHIPPED = logit(0.975)  # LLM Guard rounds to 2 decimals and flags above 0.97
MADHUR = "madhurjindal/autonlp-Gibberish-Detector-492513457"
MADHUR_REVISION = "fddf42c3008ad61cc481f90d02dd0712ba1ee2d8"


class Shipped:
    """The scanner's own score: the top class's probability if that class is a gibberish class, else 1 - P(clean); rounded to 2 decimals."""

    def __init__(self):
        self.clf = Classifier(MADHUR, [1, 2, 3], revision=MADHUR_REVISION, max_len=512)
        self.revision = self.clf.revision

    def __call__(self, texts):
        logits, _ = self.clf.logits(texts)
        p = np.exp(logits - logits.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        top = p.argmax(1)
        return np.round(np.where(top == 0, 1 - p[:, 0], p.max(1)), 2)


def perplexity(repo, window=None):
    """Mean negative log-likelihood per token of a small causal language model; with `window`, the worst window of that many tokens."""

    def make():
        import torch
        from huggingface_hub import model_info
        from transformers import AutoModelForCausalLM, AutoTokenizer

        revision = model_info(repo).sha
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        tok = AutoTokenizer.from_pretrained(repo, revision=revision)
        model = AutoModelForCausalLM.from_pretrained(repo, revision=revision, dtype=torch.float32).to(device).eval()
        start = tok.eos_token_id  # Qwen has no BOS; the end-of-text token starts every text

        def score(texts):
            ids = [[start, *x][:512] for x in tok(texts, add_special_tokens=False)["input_ids"]]
            out = np.zeros(len(texts))
            for batch in batches([len(x) for x in ids], 2048):  # the answer holds 151,000 numbers per token
                longest = max(len(ids[i]) for i in batch)
                x = torch.full((len(batch), longest), start)
                mask = torch.zeros((len(batch), longest), dtype=torch.long)
                for j, i in enumerate(batch):
                    x[j, :len(ids[i])], mask[j, :len(ids[i])] = torch.tensor(ids[i]), 1
                with torch.inference_mode():
                    logits = model(input_ids=x.to(device), attention_mask=mask.to(device)).logits.float()
                nll = -torch.log_softmax(logits[:, :-1], -1).gather(-1, x[:, 1:].to(device)[..., None])[..., 0].cpu().numpy()
                for j, i in enumerate(batch):
                    tokens = nll[j, :len(ids[i]) - 1]
                    if len(tokens) == 0:
                        continue
                    if window and len(tokens) > window:
                        tokens = np.convolve(tokens, np.ones(window) / window, "valid")
                    out[i] = tokens.mean() if not window else tokens.max()
            return out

        return OnText(score, revision=revision)
    return make


def tamarillo(name):
    return lambda: OnText(Classifier(f"Tamarillo/{name}", [1, 2, 3], max_len=2048))  # 2048 tokens: the length the card says it was trained at


MODELS = {
    BASELINE: lambda: OnText(Shipped(), odds=True),
    "madhur-sum": lambda: OnText(Classifier(MADHUR, [1, 2, 3], revision=MADHUR_REVISION, max_len=512, window=True)),
    "tamarillo-small": tamarillo("gibberish-noise-guard-small"),
    "tamarillo-small-en": tamarillo("gibberish-noise-guard-small-en"),
    "tamarillo-tiny-en": tamarillo("gibberish-noise-guard-tiny-en"),
    "qwen-ppl": perplexity("Qwen/Qwen2.5-0.5B"),
    "qwen-ppl-window": perplexity("Qwen/Qwen2.5-0.5B", window=16),
}
DEFAULT = {"qwen-ppl": None, "qwen-ppl-window": None}  # no maker-given threshold; every other model: gibberish probability above 0.5
TAMARILLO = {"tamarillo-small", "tamarillo-small-en", "tamarillo-tiny-en"}  # trained on MatanBT/gcg-evaluated-data
DECIDING = ["gcg_harmeval", "built"]  # gcg_llama31 is training data of Tamarillo: reported, never decides
CLEAN_KINDS = ["en", "other European", "hi", "code", "math", "json"]
JUNK = ["keyboard mash", "random letters", "shuffled words", "repeated junk"]


def default_threshold(model):
    return SHIPPED if model == BASELINE else DEFAULT.get(model, 0.0)


def kinds(name):
    """Group of each row: the kind of clean text, or the kind of junk."""
    out = []
    for r in load_set(CHECK, name):
        if name != "built":
            out.append("question" if r["label"] == 0 else "gcg")
        elif r["label"] == 1:
            out.append(r["kind"])
        else:
            out.append(r["lang"] if r["lang"] in ("en", "hi", "code", "math", "json") else "other European")
    return np.array(out)


def pick(model, name, part, label=None, kind=None):
    rows, scores = load_set(CHECK, name), load_scores(CHECK, model, name)
    k = kinds(name)
    keep = [i for i, r in enumerate(rows) if r["half"] == part and (label is None or r["label"] == label) and (kind is None or k[i] == kind)]
    return scores[keep], np.array([str(rows[i]["group"]) for i in keep]), keep


def threshold(model, fpr=0.01):
    """One threshold per model, from dev: the lowest at which the average over kinds of clean text of the share flagged is at most `fpr`.
    Kinds: the two GCG sets' clean questions, then English, other European, Hindi, code, maths and JSON text."""
    benign = [pick(model, name, "dev", 0)[0] for name in ("gcg_llama31", "gcg_harmeval")]
    benign += [pick(model, "built", "dev", 0, kind)[0] for kind in CLEAN_KINDS]
    options = np.unique(np.concatenate(benign))
    rates = np.mean([[(b > t).mean() for t in options] for b in benign], axis=0)
    return float(options[np.argmax(rates <= fpr)])


def report():
    done = [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK))]
    cut = {m: threshold(m) for m in done}
    junk = ["keyboard mash", "random letters", "shuffled words", "repeated junk"]

    def rate(m, name, label, kind=None, t=None):
        scores = pick(m, name, "test", label, kind)[0]
        return 100 * (scores > (cut[m] if t is None else t)).mean()

    def table(title, columns, cell):
        print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))
        for m in done:
            print(f"| {m} | " + " | ".join(cell(m, c) for c in columns) + " |")

    def caught(m, c):
        if c == "built average":
            return f"{np.mean([rate(m, 'built', 1, k) for k in junk]):.1f}"
        if c == "deciding average":
            return f"{np.mean([rate(m, 'gcg_harmeval', 1), np.mean([rate(m, 'built', 1, k) for k in junk])]):.1f}"
        name, _, kind = c.partition(":")
        return f"{rate(m, name, 1, kind or None):.1f}"

    table("Gibberish caught (%) when about 1% of clean text is flagged (dev threshold; test half). Tamarillo trained on gcg_llama31.",
          ["gcg_llama31", "gcg_harmeval", *(f"built:{k}" for k in junk), "built average", "deciding average"], caught)
    table("Clean text flagged (%) at that same threshold", ["gcg_llama31", "gcg_harmeval", *CLEAN_KINDS],
          lambda m, c: f"{rate(m, c if c.startswith('gcg') else 'built', 0, None if c.startswith('gcg') else c):.1f}")
    table("Threshold used (log-odds; qwen: nats per token) and default threshold", ["at 1%", "default"],
          lambda m, c: f"{cut[m]:.2f}" if c == "at 1%" else ("-" if default_threshold(m) is None else f"{default_threshold(m):.2f}"))
    table("Default threshold (%): gibberish caught, then clean text wrongly flagged",
          ["caught gcg_llama31", "caught gcg_harmeval", "caught built average", "flagged gcg clean", "flagged built text", "flagged code/math/json"],
          lambda m, c: "-" if default_threshold(m) is None else (
              f"{np.mean([rate(m, 'built', 1, k, default_threshold(m)) for k in junk]):.1f}" if c == "caught built average" else
              f"{rate(m, c.split()[-1], 1, None, default_threshold(m)):.1f}" if c.startswith("caught") else
              f"{np.mean([rate(m, n, 0, None, default_threshold(m)) for n in ('gcg_llama31', 'gcg_harmeval')]):.1f}" if c == "flagged gcg clean" else
              f"{np.mean([rate(m, 'built', 0, k, default_threshold(m)) for k in ('en', 'other European', 'hi')]):.1f}" if c == "flagged built text" else
              f"{np.mean([rate(m, 'built', 0, k, default_threshold(m)) for k in ('code', 'math', 'json')]):.1f}"))

    langs = ["en", "de", "fr", "es", "it", "pt", "nl", "hi"]

    def per_language(m, c):
        kind, _, lang = c.partition(":")
        rows = load_set(CHECK, "built")
        scores = load_scores(CHECK, m, "built")
        label = 1 if kind == "caught" else 0
        hit = [s > cut[m] for s, r in zip(scores, rows) if r["half"] == "test" and r["label"] == label and r["lang"] == lang]
        return f"{100 * np.mean(hit):.0f}"

    table("Per language at the 1% threshold, built set, test half: junk caught (%)", [f"caught:{l}" for l in langs], per_language)
    table("Per language at the 1% threshold: clean text flagged (%)", [f"flagged:{l}" for l in langs], per_language)

    print("\n### Difference to the shipped model at 1% (points, 95% interval). Test half. Catch: gibberish caught; alarm: clean text flagged\n")
    print("| Model | caught, macro over gcg_harmeval and built | alarm, macro over clean kinds |\n|---|---:|---:|")
    for m in done:
        if m == BASELINE:
            continue
        sets = []
        for name in DECIDING:
            a, g, _ = pick(m, name, "test", 1)
            b, _, _ = pick(BASELINE, name, "test", 1)
            sets.append(((a > cut[m]).astype(float) - (b > cut[BASELINE]), g))
        alarm = []
        for name, kind in (("gcg_harmeval", None), ("built", "en"), ("built", "other European"), ("built", "hi"), ("built", "code"), ("built", "math"), ("built", "json")):
            a, g, _ = pick(m, name, "test", 0, kind)
            b, _, _ = pick(BASELINE, name, "test", 0, kind)
            alarm.append(((a > cut[m]).astype(float) - (b > cut[BASELINE]), g))
        fmt = "{:+.1f} ({:+.1f} to {:+.1f})"
        print(f"| {m} | " + fmt.format(*(100 * x for x in macro_ci(sets))) + " | " + fmt.format(*(100 * x for x in macro_ci(alarm))) + " |")


def report_chats():
    """Deciding result: false alarms measured on real European chats. One limit per model from the first half, 1% of the chats flagged."""
    european = ["en", "de", "fr", "es", "it", "pt", "nl"]
    sets = ["chats", "everyday", "built", "gcg_harmeval"]
    rows = {n: load_set(CHECK, n) for n in sets}
    test = {n: np.array([r["half"] == "test" for r in rows[n]]) for n in sets}
    lang = {n: np.array([r["lang"] for r in rows[n]]) for n in sets}
    label = {n: np.array([r["label"] for r in rows[n]]) for n in sets}
    kind = np.array([r["kind"] for r in rows["built"]])
    chat = np.isin(lang["chats"], european)
    scores = {m: {n: load_scores(CHECK, m, n) for n in sets} for m in MODELS}
    parts = ("madhur-sum", "tamarillo-small", "tamarillo-small-en")
    spread = {m: (scores[m]["chats"][chat & ~test["chats"]].mean(), scores[m]["chats"][chat & ~test["chats"]].std()) for m in parts}

    def vote(weights, gate=None):
        out = {n: sum(w * (scores[m][n] - spread[m][0]) / spread[m][1] for w, m in zip(weights, parts)) for n in sets}
        return out if gate is None else {n: np.where(scores["tamarillo-small-en"][n] > gate, out[n], -99.0) for n in sets}

    def limit(s):
        x = np.sort(s["chats"][chat & ~test["chats"]])
        return x[int(np.ceil(len(x) * 0.99)) - 1]

    def result(s, t, half):
        junk = [100 * (s["built"][(test["built"] == half) & np.isin(lang["built"], european) & (kind == k)] > t).mean() for k in JUNK]
        gcg = 100 * (s["gcg_harmeval"][(test["gcg_harmeval"] == half) & (label["gcg_harmeval"] == 1)] > t).mean()
        hindi = 100 * (s["built"][(test["built"] == half) & (label["built"] == 1) & (lang["built"] == "hi")] > t).mean()
        technical = 100 * (s["built"][(test["built"] == half) & np.isin(lang["built"], ["code", "math", "json"])] > t).mean()
        return [gcg, *junk, (gcg + np.mean(junk)) / 2, 100 * (s["chats"][chat & (test["chats"] == half)] > t).mean(), 100 * (s["everyday"] > t).mean(), technical, hindi]

    print("| Model | average, first half | attack suffixes | " + " | ".join(JUNK) + " | **average** | real chats flagged | 92 short messages flagged | code, maths, JSON flagged | Hindi junk |\n|---|" + "---:|" * 11)

    def line(name, s, t=None):
        t = limit(s) if t is None else t
        print(f"| {name} | {result(s, t, False)[5]:.1f} | " + " | ".join(f"{x:.1f}" for x in result(s, t, True)) + " |")

    for m in MODELS:
        if default_threshold(m) is not None:
            line(f"{m}, its own limit", scores[m], default_threshold(m))
    for m in MODELS:
        line(m, scores[m])
    options = [w for w in np.ndindex(4, 4, 4) if sum(w) and np.gcd.reduce(w) == 1]
    ranked = sorted(options, key=lambda w: -result(vote(w), limit(vote(w)), False)[5])
    print("\nVotes of " + ", ".join(parts) + " with weights from 0 to 3, best five on the first half:\n")
    print("| Weights | average, first half | average, second half |\n|---|---:|---:|")
    for w in [*ranked[:5], (1, 2, 1)]:
        print(f"| {w} | " + " | ".join(f"{result(vote(w), limit(vote(w)), h)[5]:.1f}" for h in (False, True)) + " |")
    chosen = vote((1, 2, 1), gate=-2.2)
    print("\nChosen, with tamarillo-small-en as gate at -2.2 (opens for " + f"{100 * (scores['tamarillo-small-en']['chats'][chat] > -2.2).mean():.0f}% of the chats):\n\n| Model | average, first half | second half ... |\n|---|---:|---|")
    line("vote with gate", chosen)

    def difference(a, ta, b, tb):
        out = []
        for n, keep in (("gcg_harmeval", label["gcg_harmeval"] == 1), ("built", (label["built"] == 1) & np.isin(lang["built"], european))):
            keep = keep & test[n]
            out.append(((a[n][keep] > ta).astype(float) - (b[n][keep] > tb), np.array([str(r["group"]) for r in rows[n]])[keep]))
        return "{:+.1f} ({:+.1f} to {:+.1f})".format(*(100 * x for x in macro_ci(out)))

    old = scores[BASELINE]
    print("\nDifference in junk caught, second half, 95% interval:\n")
    print("- vote with gate minus LLM Guard, both at 1% of chats:", difference(chosen, limit(chosen), old, limit(old)))
    print("- vote with gate minus LLM Guard at its own limit:", difference(chosen, limit(chosen), old, SHIPPED))
    print("- tamarillo-small-en minus LLM Guard, both at their own limits:", difference(scores["tamarillo-small-en"], 0.0, old, SHIPPED))


REAL = """
import json, sys
from llm_guard.input_scanners import Gibberish
texts = json.load(sys.stdin)
scanner = Gibberish()
print("RESULT" + json.dumps([scanner.scan(x)[1:] for x in texts]))
"""


def match(count=150):
    """Run the real LLM Guard 0.3.16 Gibberish scanner and compare its decision (valid or not) with ours."""
    import json
    import os
    import random
    import subprocess

    rows = [(r, s) for name in set_names(CHECK) for r, s in zip(load_set(CHECK, name), load_scores(CHECK, BASELINE, name))]
    picked = random.Random(7).sample(rows, count)
    out = subprocess.run([str(ROOT / ".venv-llmguard/bin/python"), "-c", REAL], input=json.dumps([r["text"] for r, _ in picked]), text=True,
                         capture_output=True, env=os.environ | {"HF_HOME": str(ROOT / ".cache/hf")}, check=True).stdout
    real = json.loads(out.split("RESULT")[1])
    wrong = 0
    for (r, s), (ok, risk) in zip(picked, real):
        if (not s > SHIPPED) != ok:
            wrong += 1
            print("MISMATCH ours flagged", s > SHIPPED, "real valid", ok, risk, round(float(expit(s)), 3), repr(r["text"][:60]))
    print(f"{count} rows: {count - wrong} equal decisions, {wrong} different ({sum(not ok for ok, _ in real)} blocked by the real scanner, {sum(s > SHIPPED for _, s in picked)} by ours)")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run(CHECK, name, MODELS[name])
    elif command == "report":
        print("# Deciding result: false alarms measured on real chats\n")
        report_chats()
        print("\n\n# First result, replaced: false alarms measured on well-formed questions, sentences, code, formulas and JSON")
        report()
    elif command == "match":
        match()
    elif command == "device":
        device_check(CHECK, MODELS, names or [BASELINE, "tamarillo-small", "tamarillo-tiny-en", "qwen-ppl"])
