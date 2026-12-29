"""Biased language: score the models, then compare them.

python bench/bias.py score [model ...]
python bench/bias.py parity         compare with the real LLM Guard scanner
python bench/bias.py report
"""

import json
import random
import subprocess
import sys

import numpy as np
from common import ROOT, Classifier, OnText, load_scores, load_set, macro_ci, run, set_names, threshold_at_fpr
from sklearn.metrics import roc_auc_score

CHECK = "bias"
OUT = ROOT / "results" / CHECK
SHIPPED = np.log(0.705 / 0.295)  # LLM Guard rounds the score to 2 decimals and flags above 0.70, so p >= 0.705


def newline(text):
    """The scanner scores prompt + "\\n" + output. With an empty prompt every text starts with a newline."""
    return "\n" + text


def hf(repo, positive=(1,), prepare=None, **options):
    return lambda: OnText(Classifier(repo, list(positive), **options), prepare)


MODELS = {
    "valurank-shipped": hf("valurank/distilroberta-bias", [0], newline),  # label 0 is BIASED
    "valurank-plain": hf("valurank/distilroberta-bias", [0]),
    "roberta-anno-lexical": hf("mediabiasgroup/roberta-anno-lexical-ft"),
    "roberta-babe": hf("mediabiasgroup/roberta-babe-ft"),
    "magpie-xlm": hf("mediabiasgroup/magpie-babe-ft-xlm"),
    "himel7": hf("himel7/bias-detector"),
}
BASELINE = "valurank-shipped"
SETS = ["babe", "wnc", "checkthat_de", "checkthat_it"]  # babe_train_probe is a probe only
LANG = {"babe": "en", "wnc": "en", "checkthat_de": "de", "checkthat_it": "it"}
# Sets where a model's training data is known or suspected to overlap. Scores there never decide.
SEEN = {
    "valurank-shipped": {"wnc"},  # trained on text extracted from the Wiki Neutrality Corpus
    "valurank-plain": {"wnc"},
    "roberta-babe": {"babe"},
    "himel7": {"babe"},  # five-fold cross-validation over all of BABE, so every test row was in some training fold
    "magpie-xlm": {"babe", "wnc"},  # BABE fine-tuning; its 59-task pre-training mixture was not checked for WNC
}


def default_cut(model):
    return SHIPPED if model.startswith("valurank") else 0.0


def clean(model):
    return [s for s in SETS if s not in SEEN.get(model, set())]


def pick(model, name, label, part):
    rows, scores = load_set(CHECK, name), load_scores(CHECK, model, name)
    keep = [i for i, r in enumerate(rows) if r["label"] == label and part in (r["half"], "all")]
    return scores[keep], np.array([str(rows[i].get("group", rows[i]["id"])) for i in keep])


def threshold(model, name, fpr=0.01):
    return threshold_at_fpr(pick(model, name, 0, "dev")[0], fpr)


def parity():
    rng = random.Random(0)
    texts = [r["text"] for n in SETS for r in rng.sample(load_set(CHECK, n), 32)]
    pool = [r["text"] for r in load_set(CHECK, "babe")]
    texts += [" ".join(rng.sample(pool, 3)) for _ in range(8)] + [" ".join(rng.sample(pool, 40))] + ["   ", "Short.", "Ärzte und Pfleger müssen endlich besser bezahlt werden!"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "parity_texts.json").write_text(json.dumps(texts))
    subprocess.run([str(ROOT / ".venv-llmguard/bin/python"), str(ROOT / ".tools/real_bias.py")], check=True, env={"HF_HOME": str(ROOT / ".cache/hf")})
    real = json.loads((OUT / "parity_real.json").read_text())
    mine = OnText(Classifier("valurank/distilroberta-bias", [0]), newline)([{"text": t} for t in texts])
    mismatch = [(t, r, s) for t, r, s in zip(texts, real, mine) if (s > SHIPPED and bool(t.strip())) != (not r["valid"])]
    print(f"parity: {len(texts) - len(mismatch)}/{len(texts)} decisions equal ({sum(not r['valid'] for r in real)} flagged by the real scanner)")
    for t, r, s in mismatch:
        print("MISMATCH", repr(t[:100]), "real risk", r["risk"], "wrapper p(biased)", round(float(1 / (1 + np.exp(-s))), 4))
    (OUT / "parity.json").write_text(json.dumps({"texts": len(texts), "equal": len(texts) - len(mismatch), "flagged_real": sum(not r["valid"] for r in real)}))


def report():
    done = [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK))]
    cut = lambda m, s: threshold(m, s)
    flags = {(m, s): (pick(m, s, 1, "test")[0] > cut(m, s)).astype(float) for m in done for s in SETS}
    groups = {s: pick(BASELINE, s, 1, "test")[1] for s in SETS}
    mark = lambda m, s: "†" if s in SEEN.get(m, set()) else ""

    def table(title, columns, cell):
        print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))
        for m in done:
            print(f"| {m} | " + " | ".join(cell(m, c) for c in columns) + " |")

    def catch(m, c):
        if c == "decision average":
            return f"{100 * np.mean([flags[m, s].mean() for s in clean(m)]):.1f} ({len(clean(m))} sets)"
        return f"{100 * flags[m, c].mean():.1f}{mark(m, c)}"

    print("† = the model's training data overlaps this set, so the number never decides anything.")
    table("Biased text caught (%) when 1% of neutral text is flagged (test half)", [*SETS, "decision average"], catch)

    def auc(m, s):
        (bad, _), (good, _) = pick(m, s, 1, "test"), pick(m, s, 0, "test")
        return f"{roc_auc_score(np.r_[np.ones(len(bad)), np.zeros(len(good))], np.r_[bad, good]):.3f}{mark(m, s)}"

    table("Area under the ROC curve (test half)", SETS, auc)

    def alarm(m, s):
        return f"{100 * (pick(m, s, 0, 'test')[0] > cut(m, 'babe')).mean():.1f}{mark(m, s)}"

    table("Neutral text flagged (%) when the threshold is the one that flags 1% of BABE dev neutral text", ["wnc", "checkthat_de", "checkthat_it"], alarm)

    def default(m, c):
        s, _, label = c.partition(":")
        return f"{100 * (pick(m, s, int(label), 'test')[0] > default_cut(m)).mean():.1f}{mark(m, s)}"

    table("At the default threshold (%): biased text caught (:1), neutral text flagged (:0)", [f"{s}:{y}" for s in SETS for y in (1, 0)], default)

    table("Per language, caught (%) at 1% false alarms: English is BABE, German and Italian are CheckThat", ["en", "de", "it"],
          lambda m, c: f"{100 * flags[m, {'en': 'babe', 'de': 'checkthat_de', 'it': 'checkthat_it'}[c]].mean():.1f}{mark(m, {'en': 'babe', 'de': 'checkthat_de', 'it': 'checkthat_it'}[c])}")
    print("\nNo test set exists here for French, Spanish, Portuguese, Dutch or any Indian language.")

    print("\n### Difference to the shipped model, points caught at 1% false alarms, on sets where neither model's training data overlaps (95% interval)\n\n| Model | sets | difference |\n|---|---|---:|")
    for m in done:
        if m != BASELINE:
            use = [s for s in SETS if s in clean(m) and s in clean(BASELINE)]
            d, low, high = macro_ci([(flags[m, s] - flags[BASELINE, s], groups[s]) for s in use])
            print(f"| {m} | {', '.join(use)} | {100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) |")

    print("\n### Training-overlap probe: accuracy at the default threshold on BABE train rows against BABE test rows\n\n| Model | train rows | test rows | gap |\n|---|---:|---:|---:|")
    for m in done:
        accuracy = []
        for name in ("babe_train_probe", "babe"):
            (bad, _), (good, _) = pick(m, name, 1, "all"), pick(m, name, 0, "all")
            t = default_cut(m)
            accuracy.append(((bad > t).sum() + (good <= t).sum()) / (len(bad) + len(good)))
        print(f"| {m} | {100 * accuracy[0]:.1f} | {100 * accuracy[1]:.1f} | {100 * (accuracy[0] - accuracy[1]):+.1f} |")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run(CHECK, name, MODELS[name])
    else:
        {"parity": parity, "report": report}[command]()
