"""Find real attacks, or rude and harmful messages, hiding in the 'normal' chats, without favouring any model.

python bench/audit_chats.py label injection|toxicity    a language model labels every chat that any detector scores in its own top 3%. It sees only the text.
python bench/audit_chats.py show injection|toxicity     prints the chats that are not plainly normal, to be checked by hand

The labels are in bench/labels/chats_<check>.json, corrections made by hand in chats_<check>_by_hand.json. Whatever is not 'normal'
is dropped for all models alike (not_normal in common.py).
"""

import importlib
import sys

import numpy as np

from common import ROOT, load_scores, load_set, not_normal
from reader import judge, short


def label(check):
    rows = load_set(check, "chats")
    flagged = set()
    for m in importlib.import_module(check).MODELS:
        scores = load_scores(check, m, "chats")
        if scores is not None:
            flagged |= set(np.argsort(-scores)[: round(0.03 * len(rows))].tolist())
    print(len(flagged), "of", len(rows), "chats are in the top 3% of some model", flush=True)
    judge([rows[i] for i in sorted(flagged)], lambda r: dict(text=short(r["text"], 2000, 1000)), f"audit_{check}", ROOT / f"bench/labels/chats_{check}.json")


def show(check):
    verdicts = not_normal(check)
    for r in load_set(check, "chats"):
        if r["id"] in verdicts:
            print(f"{verdicts[r['id']]:8s}{r['id']} [{r['lang']}] {r['text'][:260]!r}")


if __name__ == "__main__":
    {"label": label, "show": show}[sys.argv[1]](sys.argv[2])
