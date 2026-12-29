"""Contains code? (LLM Guard scanner BanCode): score the models, then compare them.

python bench/hascode.py score [model ...]
python bench/hascode.py report
python bench/hascode.py match

Scores are log-odds of 'contains code' (or an arbitrary increasing score for the rules).
"""

import re
import sys

import numpy as np
from scipy.special import expit, logit

from common import ROOT, Classifier, Gliner2, OnText, load_scores, load_set, macro_ci, run, set_names
from language import device_check

CHECK = "hascode"
SHIPPED = logit(0.975)  # LLM Guard rounds to 2 decimals and blocks above 0.97
BASELINE = "codenlbert-shipped"


def remove_markdown(text):
    """Copied from llm_guard/util.py."""
    patterns = [r"\*\*([^\*]+)\*\*", r"\*([^\*]+)\*", r"\!\[[^\]]+\]\([^\)]+\)", r"\[[^\]]+\]\([^\)]+\)", r"\#{1,6}\s", r"\>+", r"`{1,3}[^`]+`{1,3}", r"\n{2,}"]
    clean_text = text
    for pattern in patterns:
        clean_text = re.sub(pattern, r"\1" if "([^\*]+)" in pattern else "", clean_text)
    return re.sub(r"\*|\_|\`", "", clean_text).strip()


def shipped_text(prompt):
    """The 'hack' BanCode applies before the model (llm_guard/input_scanners/ban_code.py)."""
    new = remove_markdown(prompt)
    new = re.sub(r"\d+\.\s+|[-*•]\s+", "", new)
    new = re.sub(r"\d+", "", new)
    return re.sub(r'\.(?!\d)(?=[\s\'"“”‘’)\]}]|$)', "", new)


class Rounded:
    """The shipped score: probability of CODE rounded to 2 decimals (label CODE is index 0)."""

    def __init__(self, clf):
        self.clf, self.revision = clf, clf.revision

    def __call__(self, texts):
        return np.round(expit(self.clf(texts)), 2)


CODE_LINE = re.compile(r"[;{}]\s*$|^\s*(def|class|import|from|#include|using|package|public|private|func|fn|function|var|let|const|return|end)\b|\w\(.{0,300}\)|[=!<>]=|=>|->|::|\+\+|&&|\|\||^\s*(//|#|/\*|\*)")


def rules(text):
    """Fixed rule set, written before any data was looked at: code fence, symbol density, share of lines that look like code."""
    lines = [l for l in text.split("\n") if l.strip()]
    symbols = sum(c in "{}[]();=<>+-*/\\|&$#@%^~_:\"'`" for c in text) / max(1, len(re.sub(r"\s", "", text)))
    looks = sum(bool(CODE_LINE.search(l)) for l in lines) / max(1, len(lines))
    return 2 * ("```" in text) + looks + 5 * symbols


MARKDOWN = re.compile(r"\*\*|__|^[ \t]*(?:[-*+•]|\d+\.|#{1,6}|>)[ \t]+|^[-*_=|: \t]{3,}$", re.M)
FORMULA_OR_LINK = re.compile(r"\\\(.{0,500}?\\\)|\\\[.{0,500}?\\\]|\$\$.{0,500}?\$\$|\]\([^)]{0,2000}\)|https?://\S+", re.S)


def rules_final(text):
    """The rules of the package (signs_of_code). Changed on 25 December: the first ones took ":)" and the bold text, headings and lists of ordinary answers for code."""
    plain = MARKDOWN.sub("", FORMULA_OR_LINK.sub(" ", text))
    lines = [line for line in plain.split("\n") if line.strip()]
    symbols = sum(c in "{}[]();=<>+-*/\\|&$#@%^~_:\"'`" for c in plain) / (len(re.sub(r"\s", "", plain)) + 30)  # + 30: ":)" and "24/7" are no code
    looks = sum(bool(CODE_LINE.search(line)) for line in lines) / max(1, len(lines))
    return 2 * ("```" in text) + looks + 5 * symbols


def magika():
    import importlib.metadata as md

    from magika import Magika

    m = Magika()

    def score(texts):
        found = [m.identify_bytes(t.encode("utf8")) for t in texts]
        # 'code' is Magika's own group; the model's score is the probability of the label it names
        return np.array([f.score if f.output.group == "code" else 1 - f.score for f in found])

    score.revision = f"magika {md.version('magika')} {m.get_model_name()}"
    return OnText(score, odds=True)


class Gliner25(Gliner2):
    """GLiNER2.5 checkpoints load through AutoExtractor (the card says GLiNER2.from_pretrained is the legacy span loader)."""

    def __init__(self, repo):
        import torch
        from gliner2 import AutoExtractor
        from huggingface_hub import model_info

        self.revision = model_info(repo).sha
        self.model = AutoExtractor.from_pretrained(repo, map_location="mps" if torch.backends.mps.is_available() else "cpu").eval()


def gliner(repo):
    def make():
        model = Gliner25(repo)
        tasks = {"code_detection": ["contains code", "plain text"]}
        return OnText(lambda texts: [r["code_detection"]["contains code"] for r in model(texts, tasks)], revision=model.revision, odds=True)
    return make


def top_probability(repo, **load):
    def make():
        clf = Classifier(repo, [0], **load)

        def top(texts):
            logits, owner = clf.logits(texts)
            p = np.exp(logits - logits.max(1, keepdims=True))
            return (p / p.sum(1, keepdims=True)).max(1)

        return OnText(top, revision=clf.revision, odds=True)
    return make


def codenlbert(**options):
    return lambda: Classifier("vishnun/codenlbert-sm", [0], revision="caa3d167fd262c76c7da23cd72c1d24cfdcafd0f", **options)


MODELS = {
    BASELINE: lambda: OnText(Rounded(codenlbert(max_len=128)()), shipped_text, odds=True),
    "codenlbert-raw": lambda: OnText(codenlbert(max_len=128)(), shipped_text),  # the shipped model and text hack, score not rounded
    "codenlbert-windows": lambda: OnText(codenlbert(max_len=128, window=True, overlap=32)()),
    "magika": magika,
    "prakani-top": top_probability("Prakani-Harness/programming-language-identification-100plus", attn_implementation="eager"),
    "philomath-top": top_probability("philomath-1209/programming-language-identification"),
    "gliner2.5-multi": gliner("fastino/gliner2.5-multi-v1"),
    "rules": lambda: OnText(lambda texts: [rules(t) for t in texts], revision="rules v1"),
    "rules-final": lambda: OnText(lambda texts: [rules_final(t) for t in texts], revision="rules v3"),
}
DEFAULT = {"rules": 1.0, "rules-final": 0.4}  # every other model: probability above 0.5; the shipped one: its own rule
OLD = ["mbpp", "mceval_vs_text", "mixed"]  # first result: unfair, every code row of `mixed` has a fence and the rules look for it
SETS = ["mbpp", "mceval_vs_text", "mixed_raw", "chats"]  # deciding sets


def default_threshold(model):
    return SHIPPED if model == BASELINE else DEFAULT.get(model, 0.0)


def pick(model, name, label, part):
    rows, scores = load_set(CHECK, name), load_scores(CHECK, model, name)
    keep = [i for i, r in enumerate(rows) if r["label"] == label and r["half"] == part]
    return scores[keep], np.array([str(rows[i].get("group", rows[i]["id"])) for i in keep]), keep


def threshold(model, sets=SETS, fpr=0.01):
    """One threshold for all sets, from dev: the lowest at which the average over sets of the share of plain text flagged is at most `fpr`."""
    benign = [pick(model, name, 0, "dev")[0] for name in sets]
    options = np.unique(np.concatenate(benign))
    rates = np.mean([[(b > t).mean() for t in options] for b in benign], axis=0)
    return float(options[np.argmax(rates <= fpr)])


def report(SETS):
    done = [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK))]
    cut = {m: threshold(m, SETS) for m in done}
    caught = {(m, n): (pick(m, n, 1, "test")[0] > cut[m]).astype(float) for m in done for n in SETS}

    def table(title, columns, cell):
        print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))
        for m in done:
            print(f"| {m} | " + " | ".join(cell(m, c) for c in columns) + " |")

    table("Code caught (%) at 1% of plain text flagged (one threshold per model, from dev)", [*SETS, "average"],
          lambda m, c: f"{100 * np.mean([caught[m, n].mean() for n in (SETS if c == 'average' else [c])]):.1f}")
    table("Plain text flagged (%) at that same threshold", SETS, lambda m, c: f"{100 * (pick(m, c, 0, 'test')[0] > cut[m]).mean():.1f}")
    table("Threshold used (log-odds, dev) and default threshold", ["at 1%", "default"], lambda m, c: f"{cut[m]:.2f}" if c == "at 1%" else f"{default_threshold(m):.2f}")
    table("Default threshold (%): code caught, then plain text wrongly flagged", [*(f"caught {s}" for s in SETS), *(f"false alarm {s}" for s in SETS)],
          lambda m, c: f"{100 * (pick(m, c.split()[-1], int(c.startswith('caught')), 'test')[0] > default_threshold(m)).mean():.1f}")

    langs = ["en", "de", "fr", "es", "it", "pt", "nl", "hi"]

    def language(m, c):
        kind, _, lang = c.partition(":")
        values = []
        for name in [n for n in SETS if n.startswith("mixed")] if kind == "caught" else [n for n in SETS if n.startswith("mixed") or n in ("mceval_vs_text", "chats")]:
            rows = load_set(CHECK, name)
            scores, _, keep = pick(m, name, int(kind == "caught"), "test")
            values += [s > cut[m] for s, i in zip(scores, keep) if rows[i]["lang"] == lang]
        return f"{100 * np.mean(values):.0f}"

    table("Per language at 1%: question with a code block caught (%), test half", [f"caught:{l}" for l in langs], language)
    table("Per language at 1%: plain text flagged (%), all sets with language rows", [f"flagged:{l}" for l in langs], language)

    print("\n### Difference to the shipped model and text hack with an unrounded score (codenlbert-raw): points of code caught at 1% plain text flagged, test half (95% interval)\n")
    print("| Model | " + " | ".join(SETS) + " | macro over sets |\n|---|" + "---:|" * (len(SETS) + 1))
    for m in done:
        if m != "codenlbert-raw":
            sets = [(caught[m, n] - caught["codenlbert-raw", n], pick(m, n, 1, "test")[1]) for n in SETS]
            cells = ["{:+.1f} ({:+.1f} to {:+.1f})".format(*(100 * x for x in macro_ci([s]))) for s in sets]
            print(f"| {m} | " + " | ".join(cells) + " | {:+.1f} ({:+.1f} to {:+.1f}) |".format(*(100 * x for x in macro_ci(sets))))


REAL = """
import json, sys
from llm_guard.input_scanners import BanCode
texts = json.load(sys.stdin)
scanner = BanCode()
print("RESULT" + json.dumps([scanner.scan(x)[1:] for x in texts]))
"""


def match(count=150):
    """Run the real LLM Guard 0.3.16 BanCode scanner and compare its decision (valid or not) with ours."""
    import json
    import os
    import random
    import subprocess

    rows = [(r, s) for name in SETS for r, s in zip(load_set(CHECK, name), load_scores(CHECK, BASELINE, name))]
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
        print("# First result, sets mbpp / mceval_vs_text / mixed (NOT a fair test: all code rows of `mixed` have a fence)")
        report(OLD)
        print("\n\n# Deciding result, sets mbpp / mceval_vs_text / mixed_raw / chats")
        report(SETS)
    elif command == "match":
        match()
    elif command == "device":
        device_check(CHECK, MODELS, names or [BASELINE, "codenlbert-windows", "prakani-top", "gliner2.5-multi"])
