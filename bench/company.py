"""Company names: does the text mention a company from a given list?

python bench/company.py score [model ...]
python bench/company.py report
"""

import re
import sys

import numpy as np

from common import load_set
from company_data import places
from spans import GlinerSpans, TokenTagger, load_spans, run_spans

CHECK = "company"
DECIDING = ["finer_ord", "wnut17", "conll2002", "mapa", "multinerd", "ambiguous"]
OLD = "nuner-shipped"
LIST = "word match, no model"
LABELS = {"company": "COMPANY", "organization": "COMPANY"}
NER = {"ORG": "COMPANY", "PER": "OTHER", "LOC": "OTHER", "MISC": "OTHER", "DATE": "OTHER"}


def nuner():
    """As in LLM Guard: its pipeline settings, and an entity only counts when its text equals a listed name exactly."""
    from transformers import pipeline

    ner = pipeline("ner", model="guishe/nuner-v1_orgs", aggregation_strategy="simple", device="mps")
    return lambda texts: [[(e["start"], e["end"], "COMPANY" if e["word"].strip() == t[e["start"] : e["end"]].strip() else "RESPACED", e["score"]) for e in ner(t)] for t in texts]


def horizon():
    from pii import HORIZON

    return TokenTagger("Horizon-Labs/pii-redactor-small", {k: "COMPANY" if k == "ORGANIZATION" else "OTHER" for k in HORIZON})


MODELS = {
    OLD: nuner,
    "gliner2-multi": lambda: GlinerSpans("fastino/gliner2-multi-v1", LABELS),
    "gliner2-guardrails-pii": lambda: GlinerSpans("fastino/GLiNER2-Guardrails-PII-Multi", LABELS),
    "gliner2.5-multi": lambda: GlinerSpans("fastino/gliner2.5-multi-v1", LABELS),
    "gliner2.5-small": lambda: GlinerSpans("fastino/gliner2.5-small-v1", LABELS),
    "horizon-pii-small": horizon,
    "davlan-xlmr": lambda: TokenTagger("Davlan/xlm-roberta-base-ner-hrl", NER),
    "wikineural": lambda: TokenTagger("Babelscape/wikineural-multilingual-ner", NER),
}
KNOWS = {"davlan-xlmr": "conll2002 is in its training data", "wikineural": "same authors and method as multinerd and ambiguous"}


def score_pairs(model, name, part):
    """Label and score of every (text, name) pair. A name scores as high as the best company span that touches it."""
    labels, scores = [], []
    found = load_spans(CHECK, model, name) if model != LIST else None
    for i, r in enumerate(load_set(CHECK, name)):
        if part not in (r["half"], "all"):
            continue
        for n, is_company in r["names"]:
            labels.append(is_company)
            if model == LIST:
                scores.append(1.0)
                continue
            spans = [(s, e, p) for s, e, t, p in found[i] if t == "COMPANY"]
            if model == OLD:
                hits = [p for s, e, p in spans if r["text"][s:e].strip() == n]
            else:
                spots = places(r["text"], n)
                hits = [p for s, e, p in spans if any(s < b and a < e for a, b in spots)]
            scores.append(max(hits, default=0.0))
    return np.array(labels, bool), np.array(scores)


def f1(labels, flagged):
    right = (labels & flagged).sum()
    return 2 * right / max(labels.sum() + flagged.sum(), 1)


def report():
    done = [LIST, *(m for m in MODELS if all(load_spans(CHECK, m, n) is not None for n in [*DECIDING, "indian"]))]
    print("\n### Company names, test half: mentions caught / other uses wrongly flagged (%)\n")
    print("| Model | threshold | average F1 | " + " | ".join([*DECIDING, "indian"]) + " |\n|---|---:|---:|" + "---:|" * (len(DECIDING) + 1))
    for m in done:
        grid = [0.5] if m in (OLD, LIST) else [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
        cut = max(grid, key=lambda t: np.mean([f1(y, s >= t) for y, s in (score_pairs(m, n, "dev") for n in DECIDING)]))
        cells, scores = [], []
        for n in [*DECIDING, "indian"]:
            y, s = score_pairs(m, n, "test" if n != "indian" else "all")
            flagged = s >= cut
            cells.append(f"{100 * flagged[y].mean():.0f} / " + (f"{100 * flagged[~y].mean():.0f}" if (~y).any() else "-"))
            if n in DECIDING:
                scores.append(f1(y, flagged))
        print(f"| {m} | {cut} | {100 * np.mean(scores):.1f} | " + " | ".join(cells) + " |")
    print("\nTraining overlap: " + "; ".join(f"{m}: {why}" for m, why in KNOWS.items()))


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run_spans(CHECK, name, MODELS[name])
    elif command == "report":
        report()
