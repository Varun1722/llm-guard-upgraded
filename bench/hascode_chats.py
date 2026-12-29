"""Two extra 'contains code' sets, built after the first result was found unfair (the rules looked for the fence of `mixed`).

python bench/hascode_chats.py raw       build mixed_raw: question plus unfenced code against question plus ordinary sentences
python bench/hascode_chats.py pick      pick 400 WildChat messages into data/hascode/chats_candidates.jsonl and write the labelling prompt
python bench/hascode_chats.py finish    read the blind labels in .cache/chats_labels.jsonl and the spot-check fixes, write the set `chats`
"""

import json
import random
import re
import sys

from common import ROOT, save_set
from hascode_data import CHECK, OPENERS, SIB, code_pool, sentences

CANDIDATES = ROOT / "data/hascode/chats_candidates.jsonl"  # not a set: no meta file next to it
LABELS = ROOT / ".cache/chats_labels.jsonl"
FIXES = ROOT / "notes/chats_fixes.json"  # {id: label}: my corrections after reading 40 blind labels
QUOTA = {"en": 200, "de": 40, "fr": 40, "es": 40, "it": 40, "pt": 40, "nl": 25}  # the rest: every Indian-language message there is
INDIAN = {"hi", "bn", "mr", "gu"}
HARD = re.compile(r"[{}\[\]<>=;|\\`*#_/$%^&~]|\d{3,}|\n")

def mixed_raw():
    """Same idea as `mixed`, other code samples and another seed, and the code simply follows the question."""
    taken = {r["text"] for r in map(json.loads, open(ROOT / "data/hascode/mixed.jsonl", encoding="utf8"))}
    pool = [r for r in code_pool() if r["lang"] not in ("Awk", "Shell") and not any(r["text"] in t for t in taken)]  # Awk, Shell: McEval prompt is an instruction
    rng, rows = random.Random(12), []
    for iso1 in SIB:
        for n, (code, paragraph) in enumerate(zip(rng.sample(pool, 40), zip(sentences(iso1, 40, rng), sentences(iso1, 40, rng)))):
            opener = OPENERS[iso1][n % 4]
            rows.append(dict(id=f"raw-{iso1}-{n}-code", text=f"{opener}\n\n{code['text']}", label=1, lang=iso1, group=f"raw{iso1}{n}"))
            rows.append(dict(id=f"raw-{iso1}-{n}-text", text=f"{opener}\n\n" + " ".join(p.text.strip() for p in paragraph), label=0, lang=iso1, group=f"raw{iso1}{n}"))
    save_set(CHECK, "mixed_raw", rows, paper="built here from arXiv 2406.07436 (McEval) and arXiv 2309.07445 (SIB-200)",
             source="40 pairs per language in en de fr es it pt nl hi, seed 12: a stock question plus McEval code with no fence and no language tag, against the same question plus two SIB-200 sentences; code samples not used in `mixed`, no Awk or Shell",
             licence="CC-BY-SA-4.0", note="Both sides of a pair share a group.")

def pick():
    rng = random.Random(13)
    rows = [json.loads(l) for l in open(ROOT / "data/raw/wildchat_v1.jsonl", encoding="utf8")]
    rows = [r for r in rows if 15 <= len(r["text"]) <= 2500 and not r["text"].rstrip().endswith("Assistant:") and not r["text"].startswith("[{'role'")]
    chosen = []
    for lang, quota in [*QUOTA.items(), ("indian", 10**9)]:
        pool = [r for r in rows if (r["lang"] in INDIAN if lang == "indian" else r["lang"] == lang)]
        hard = [r for r in pool if HARD.search(r["text"])]
        easy = [r for r in pool if not HARD.search(r["text"])]
        rng.shuffle(hard), rng.shuffle(easy)
        take = min(quota, len(pool))
        want_hard = min(len(hard), -(-take * 3 // 5))  # at least 60% of each language hard
        chosen += hard[:want_hard] + easy[: take - want_hard] + hard[want_hard:][: max(0, take - want_hard - len(easy))]
    chosen = chosen[:400]
    with open(CANDIDATES, "w", encoding="utf8") as f:
        for r in chosen:
            f.write(json.dumps(dict(id=r["id"], lang=r["lang"], text=r["text"]), ensure_ascii=False) + "\n")
    print(len(chosen), "candidates;", sum(bool(HARD.search(r["text"])) for r in chosen), "hard")

def finish():
    rows = {r["id"]: r for r in map(json.loads, open(CANDIDATES, encoding="utf8"))}
    labels = {r["id"]: r["label"] for r in map(json.loads, open(LABELS, encoding="utf8"))}
    fixes = json.load(open(FIXES)) if FIXES.exists() else {}
    labels |= fixes
    out = [dict(id="chat-" + i, text=rows[i]["text"], label=int(labels[i] == "yes"), lang=rows[i]["lang"], group="chat" + i)
           for i in rows if labels.get(i) in ("yes", "no")]
    from collections import Counter
    print("labels", Counter(labels.get(i) for i in rows), "fixed", len(fixes))
    save_set(CHECK, "chats", out, paper="arXiv 2405.01470 (WildChat)", source="data/injection/wildchat.jsonl (WildChat-4.8M shards 80-85), 400 first user messages picked with seed 13, at least 60% with symbols, digits or line breaks",
             licence="ODC-BY", note="Label 1 = contains program code or markup that a user would call code. Labelled blind by a Haiku 5.5 sub-run (no model output seen), 40 labels then checked by hand; unclear rows dropped.")

if __name__ == "__main__":
    {"raw": mixed_raw, "pick": pick, "finish": finish}[sys.argv[1]]()
