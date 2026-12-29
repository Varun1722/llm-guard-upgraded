"""Programming-language identification (LLM Guard scanner Code): score the models, then compare them.

python bench/codelang.py score [model ...]
python bench/codelang.py report
python bench/codelang.py match

Every model writes the usual score file (confidence of the top label) and <set>.labels.json (the predicted language).
"""

import json
import sys

import numpy as np
from sklearn.metrics import f1_score

from common import ROOT, Classifier, macro_ci, run, set_names, threshold_at_fpr
from language import device_check, load, predict_run, top_label

CHECK = "codelang"
SHIPPED = "philomath-shipped"
PHILOMATH = ["ARM Assembly", "AppleScript", "C", "C#", "C++", "COBOL", "Erlang", "Fortran", "Go", "Java", "JavaScript", "Kotlin", "Lua",
             "Mathematica/Wolfram Language", "PHP", "Pascal", "Perl", "PowerShell", "Python", "R", "Ruby", "Rust", "Scala", "Swift",
             "Visual Basic .NET", "jq"]  # SUPPORTED_LANGUAGES of the scanner
# Magika content type -> the name McEval and the classifiers use. 'lisp' is one Magika type for all Lisps; it is credited to Common Lisp.
MAGIKA = {"python": "Python", "javascript": "JavaScript", "typescript": "TypeScript", "c": "C", "cpp": "C++", "cs": "C#", "java": "Java",
          "go": "Go", "rust": "Rust", "ruby": "Ruby", "php": "PHP", "perl": "Perl", "lua": "Lua", "r": "R", "swift": "Swift", "kotlin": "Kotlin",
          "scala": "Scala", "haskell": "Haskell", "dart": "Dart", "elixir": "Elixir", "erlang": "Erlang", "julia": "Julia", "groovy": "Groovy",
          "coffeescript": "CoffeeScript", "powershell": "PowerShell", "pascal": "Pascal", "awk": "Awk", "scheme": "Scheme", "tcl": "Tcl",
          "shell": "Shell", "html": "HTML", "json": "JSON", "markdown": "Markdown", "fortran": "Fortran", "lisp": "Common Lisp"}
NOT_CODE = {"Markdown"}  # a label that does not mean 'a programming language' when the model names it for plain text


def hf(repo, revision=None, **load):
    def make():
        clf = Classifier(repo, [0], revision=revision, **load)  # 512 tokens, like the shipped pipeline
        score = lambda rows: top_label(clf, [r["text"] for r in rows], lambda label: label)  # noqa: E731
        score.revision = clf.revision
        return score
    return make


def magika():
    from magika import Magika

    import importlib.metadata as md
    m = Magika()

    def score(rows):
        found = [m.identify_bytes(r["text"].encode("utf8")) for r in rows]
        labels = [MAGIKA.get(f.output.label.value, "other:" + f.output.label.value) for f in found]
        return labels, np.array([f.score for f in found])

    score.revision = f"magika {md.version('magika')} {m.get_model_name()}"
    return score


MODELS = {
    SHIPPED: hf("philomath-1209/programming-language-identification", "9090d38e7333a2c6ff00f154ab981a549842c20f"),
    "prakani-107": hf("Prakani-Harness/programming-language-identification-100plus", attn_implementation="eager"),
    "magika": magika,
}
CODE_SETS = ["mceval_full", "mceval_short", "humanevalx_full", "humanevalx_short"]


def vocabulary():
    from huggingface_hub import hf_hub_download

    prakani = set(json.load(open(hf_hub_download("Prakani-Harness/programming-language-identification-100plus", "config.json")))["id2label"].values())
    return {SHIPPED: set(PHILOMATH), "prakani-107": prakani, "magika": set(MAGIKA.values())}


def is_language(label):
    return not label.startswith("other:") and label not in NOT_CODE


def report():
    done = [m for m in MODELS if len(load(m, CHECK)) == len(set_names(CHECK))]
    data = {m: load(m, CHECK) for m in done}
    known = {m: v for m, v in vocabulary().items() if m in done}
    gold_all = {r["lang"] for name in CODE_SETS for r in data[done[0]][name][0]}
    shared = sorted(set.intersection(*known.values()) & gold_all)
    extra = sorted(gold_all - set(shared))
    print("Models:", ", ".join(done))
    print(f"Languages every model knows and the test sets hold ({len(shared)}): {', '.join(shared)}")
    print(f"Other gold languages ({len(extra)}): " + ", ".join(f"{e}[{''.join(m[0] for m in done if e in known[m])}]" for e in extra), "(letters = models that know it)")

    def part(m, name, half="test"):
        rows, pred, conf = data[m][name]
        keep = np.array([r["half"] == half for r in rows])
        return rows, keep, np.array([r["lang"] for r in rows]), pred, conf

    def accuracy(m, name, languages, floor=None):
        _, keep, gold, pred, conf = part(m, name)
        rows = keep & np.isin(gold, list(languages))
        right = pred[rows] == gold[rows]
        if floor is not None:
            right &= np.round(conf[rows], 2) >= floor  # LLM Guard rounds to 2 decimals and blocks at >= threshold
        return right, rows

    def table(title, languages, who, cell=accuracy):
        print(f"\n### {title}: accuracy % (macro-F1 %), test half\n\n| Model | " + " | ".join(CODE_SETS) + " |\n|---|" + "---:|" * len(CODE_SETS))
        for m in who:
            cells = []
            for name in CODE_SETS:
                right, rows = cell(m, name, languages)
                _, _, gold, pred, _ = part(m, name)
                if not rows.any():
                    cells.append("-")
                    continue
                f1 = f1_score(gold[rows], pred[rows], labels=sorted(set(gold[rows])), average="macro", zero_division=0)
                cells.append(f"{100 * right.mean():.1f} ({100 * f1:.1f})")
            print(f"| {m} | " + " | ".join(cells) + " |")

    table("Languages every model knows", shared, done)
    table("Extra languages, each model scored on the gold languages in its own vocabulary that are not shared (accuracy over those rows)",
          extra, done, lambda m, name, languages: accuracy(m, name, set(languages) & known[m]))
    print("\nNumber of extra languages in each model's vocabulary and the test sets:", {m: len(set(extra) & known[m]) for m in done})

    print("\n### Same false-alarm view: plain text named as a programming language, threshold chosen on dev for 1% of plain text")
    print("\nA row is caught when the language is right and the confidence is above the threshold. Shared languages only.\n")

    def flagged_score(m, half):
        _, keep, _, pred, conf = part(m, "plain_text", half)
        return np.where([is_language(p) for p in pred], conf, -np.inf)[keep]

    cut = {m: threshold_at_fpr(flagged_score(m, "dev"), 0.01) for m in done}
    print("| Model | threshold | caught % (" + ", ".join(CODE_SETS) + ") | plain text flagged % |\n|---|---:|---:|---:|")
    caught = {}
    for m in done:
        cells = []
        for name in CODE_SETS:
            right, rows = accuracy(m, name, shared)
            _, _, _, _, conf = part(m, name)
            caught[m, name] = (right & (conf[rows] > cut[m])).astype(float)
            cells.append(f"{100 * caught[m, name].mean():.1f}")
        print(f"| {m} | {cut[m]:.3f} | " + " / ".join(cells) + f" | {100 * (flagged_score(m, 'test') > cut[m]).mean():.1f} |")

    print("\n### Default-threshold view: the shipped rule (round to 2 decimals, count at 0.5 or more), same rule for every model\n")
    print("| Model | caught % (" + ", ".join(CODE_SETS) + ") | plain text flagged % |\n|---|---:|---:|")
    for m in done:
        cells = [f"{100 * accuracy(m, name, shared, 0.5)[0].mean():.1f}" for name in CODE_SETS]
        _, keep, _, pred, conf = part(m, "plain_text")
        alarm = np.array([is_language(p) for p in pred]) & (np.round(conf, 2) >= 0.5)
        print(f"| {m} | " + " / ".join(cells) + f" | {100 * alarm[keep].mean():.1f} |")

    print("\n### Difference to the shipped model on shared languages at 1% false alarm (points caught, 95% interval)\n")
    print("| Model | " + " | ".join(CODE_SETS) + " | macro over the four sets |\n|---|" + "---:|" * (len(CODE_SETS) + 1))
    for m in done:
        if m == SHIPPED:
            continue
        sets, cells = [], []
        for name in CODE_SETS:
            rows, keep, gold, _, _ = part(m, name)
            _, mask = accuracy(m, name, shared)
            groups = np.array([str(r["group"]) for r in rows])[mask]
            sets.append((caught[m, name] - caught[SHIPPED, name], groups))
            cells.append("{:+.1f} ({:+.1f} to {:+.1f})".format(*(100 * x for x in macro_ci([sets[-1]]))))
        print(f"| {m} | " + " | ".join(cells) + " | {:+.1f} ({:+.1f} to {:+.1f}) |".format(*(100 * x for x in macro_ci(sets))))


REAL = """
import json, sys
from llm_guard.input_scanners import Code
from llm_guard.input_scanners.code import SUPPORTED_LANGUAGES
texts = json.load(sys.stdin)
out = {}
for key, languages in (("all", SUPPORTED_LANGUAGES), ("python-java-php", ["Python", "Java", "PHP"])):
    scanner = Code(languages, is_blocked=True, threshold=0.5)
    out[key] = [scanner.scan(x)[1] for x in texts]
print("RESULT" + json.dumps(out))
"""


def match(count=150):
    """Run the real LLM Guard 0.3.16 Code scanner on varied rows and compare its block decisions with ours."""
    import os
    import random
    import subprocess

    data = load(SHIPPED, CHECK)
    rows = [(r, p, c) for name in data for r, p, c in zip(*data[name])]
    picked = random.Random(7).sample(rows, count)
    out = subprocess.run([str(ROOT / ".venv-llmguard/bin/python"), "-c", REAL], input=json.dumps([r["text"] for r, _, _ in picked]), text=True,
                         capture_output=True, env=os.environ | {"HF_HOME": str(ROOT / ".cache/hf")}, check=True).stdout
    real = json.loads(out.split("RESULT")[1])
    wrong = 0
    # our rule: the scanner blocks when ANY blocked label reaches 0.5 after rounding, which for a softmax is the top label
    for key, languages in (("all", PHILOMATH), ("python-java-php", ["Python", "Java", "PHP"])):
        for (r, pred, conf), ok in zip(picked, real[key]):
            ours = not (pred in languages and round(conf, 2) >= 0.5)
            if ours != ok:
                wrong += 1
                print("MISMATCH", key, ours, ok, pred, round(conf, 4), repr(r["text"][:60]))
    flagged = sum(not ok for key in real for ok in real[key])
    print(f"{count} rows x 2 settings: {2 * count - wrong} equal decisions, {wrong} different ({flagged} blocked by the real scanner)")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            predict_run(CHECK, name, MODELS[name])
    elif command == "report":
        report()
    elif command == "match":
        match()
    elif command == "device":
        device_check(CHECK, MODELS, names or [SHIPPED, "prakani-107"])
