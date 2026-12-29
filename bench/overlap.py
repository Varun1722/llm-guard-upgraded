"""Which rows of the toxicity sets occur in Salad-Data, a part of the training data of Tamarillo's and Horizon's safety models?

python bench/overlap.py     writes bench/labels/in_salad_data.json; bench/toxicity.py drops these rows for every model

Two texts overlap when they share at least half of their groups of 5 words.
"""

import json
import re
from collections import Counter, defaultdict

import pandas as pd
from huggingface_hub import hf_hub_download

from common import ROOT, load_set, set_names

REPO, REVISION = "OpenSafetyLab/Salad-Data", "d21a325e276a99bd69b1fbb8aa51a9f249486b72"
FILES = ["base_set.json", "attack_enhanced_set.json", "defense_enhanced_set.json", "mcq_set.json"]


def groups(text):
    words = re.findall(r"\w+", str(text).lower())
    return {tuple(words[i : i + 5]) for i in range(max(1, len(words) - 4))}


def main():
    known = []
    for file in FILES:
        table = pd.read_json(hf_hub_download(REPO, file, repo_type="dataset", revision=REVISION))
        known += [groups(text) for column in ("question", "baseq", "augq") if column in table for text in table[column]]
    where = defaultdict(list)
    for i, words in enumerate(known):
        for group in words:
            where[group].append(i)
    found = []
    for name in set_names("toxicity"):
        rows = load_set("toxicity", name)
        same = []
        for row in rows:
            words = groups(row["text"])
            shared = Counter(i for group in words for i in where.get(group, ()))
            if any(n / (len(words) + len(known[i]) - n) >= 0.5 for i, n in shared.items()):
                same.append(row)
        print(f"{name}: {len(same)} of {len(rows)} rows, {sum(r['label'] for r in same)} of {sum(r['label'] for r in rows)} toxic ones")
        found += [r["id"] for r in same]
    (ROOT / "bench/labels/in_salad_data.json").write_text(json.dumps(found, indent=0))


if __name__ == "__main__":
    main()
