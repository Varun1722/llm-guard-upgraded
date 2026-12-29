"""Are the labels of a fact-check set right? A model reads pairs of a right and a wrong text without knowing which is which (prompt: notes/prompts/audit_factcheck.md).

python bench/audit_factcheck.py halueval_sum dev 60     set, half, number of pairs. Answers: bench/labels/factcheck_<set>.json
"""

import json
import random
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import reader
from common import ROOT, load_set


def main(name, half, pairs):
    rows = [r for r in load_set("factcheck", name) if r["half"] == half]
    groups = sorted({r["group"] for r in rows})
    chosen = set(random.Random(7).sample(groups, min(int(pairs), len(groups))))
    rows = [r for r in rows if r["group"] in chosen]
    random.Random(8).shuffle(rows)
    path = ROOT / f"bench/labels/factcheck_{name}.json"
    judged = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
    todo = [r for r in rows if r["id"] not in judged]
    prompt = (ROOT / "notes/prompts/audit_factcheck.md").read_text(encoding="utf8")

    def ask(start, size=8):
        part = todo[start : start + size]
        listing = "\n".join(json.dumps(dict(n=n, article=r["source"], text=r["text"]), ensure_ascii=False) for n, r in enumerate(part, 1))
        found = reader.ask(prompt.replace("{count}", str(len(part))).replace("{messages}", listing), reader.WRITER, f"factcheck_{name}_{part[0]['id']}")
        return {part[f["n"] - 1]["id"]: [f["label"], f.get("part", "")] for f in found if 0 < f.get("n", 0) <= len(part) and "label" in f}

    with ThreadPoolExecutor(5) as pool:
        for found in pool.map(ask, range(0, len(todo), 8)):
            judged |= found
            path.write_text(json.dumps(judged, indent=0, ensure_ascii=False), encoding="utf8")
    print(name, half, "asked", len(todo), "without an answer", sum(r["id"] not in judged for r in rows))
    print(Counter((["right", "wrong"][r["label"]], judged.get(r["id"], ["?"])[0]) for r in rows))


if __name__ == "__main__":
    main(*sys.argv[1:])
