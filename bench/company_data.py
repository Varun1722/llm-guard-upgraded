"""Build the company-name test sets. Run once: python bench/company_data.py

BanCompetitors gets a list of names and must say whether a text mentions one of them as a company. So every row carries
(name, is_company) pairs: names used as a company here, and names from the same data set that appear in this text with
another meaning, such as a place or a person.

Annotators miss some mentions, so a name without any label may still be a company. Those cases were judged one by one
without seeing any model output; bench/labels/company_unlabelled.json holds the answers and only clear "no" cases stay.
"""

import json
import re

from common import ROOT, save_set
from pii_data import from_tokens, take

import pandas as pd
from datasets import load_dataset
from huggingface_hub import hf_hub_download

CHECK = "company"
JUDGED = ROOT / "bench/labels/company_unlabelled.json"
unlabelled = []


def places(text, name):
    """Where the name stands as a word of its own, outside links, handles and compounds."""
    return [m.span() for m in re.finditer(rf"(?<![\w/@#.=-]){re.escape(name)}(?![\w/@=-]|\.\w)", text)]


def save(name, sentences, per_lang=None, negatives=True, **about):
    """sentences: (id, tokens, BIO tags, tag of a company, lang, group)."""
    judged = json.loads(JUDGED.read_text(encoding="utf8")) if JUDGED.exists() else {}
    rows = []
    for id, tokens, tags, company, lang, group in sentences:
        text, spans = from_tokens(tokens, tags, {company: "COMPANY"})
        rows.append(dict(id=str(id), text=text, label=0, lang=lang, group=str(group), spans=spans))
    known = {}
    for r in rows:
        known.setdefault(r["lang"], set()).update(r["text"][s:e] for s, e, t in r["spans"] if t == "COMPANY")
    kept, uses = [], {}
    for r in rows:
        company = [(s, e) for s, e, t in r["spans"] if t == "COMPANY"]
        other = [(s, e) for s, e, t in r["spans"] if t != "COMPANY"]
        here = {r["text"][s:e] for s, e in company}
        words = set(re.findall(r"\w+", r["text"]))
        pairs = [[n, 1] for n in sorted(here)]
        for n in sorted(known[r["lang"]] - here) if negatives else ():
            if words >= set(re.findall(r"\w+", n)) and len(n) > 1:
                found = places(r["text"], n)
                if not found or any(s < b and a < e for a, b in found for s, e in company):
                    continue  # part of a longer company name: unclear, skip
                key = f"{name}|{r['id']}|{n}"
                if all(any(s < b and a < e for s, e in other) for a, b in found) or judged.get(key) == "no":
                    uses[n] = uses.get(n, 0) + 1
                    if uses[n] <= 5:  # 'RT' alone, the retweet mark, would otherwise supply 242 cases
                        pairs.append([n, 0])
                elif key not in judged:
                    unlabelled.append(dict(key=key, name=n, text=r["text"][:600]))
        if pairs:
            kept.append(r | dict(names=pairs, label=int(bool(here))))
    if per_lang:
        kept = [r for lang in sorted({r["lang"] for r in kept}) for r in take([r for r in kept if r["lang"] == lang], per_lang)]
    save_set(CHECK, name, kept, **about)
    pairs = [p for r in kept for p in r["names"]]
    print("   names used as a company:", sum(p[1] for p in pairs), "| same name with another meaning:", sum(1 - p[1] for p in pairs))


def finer_ord():
    names = ["O", "B-PER", "I-PER", "B-LOC", "I-LOC", "B-ORG", "I-ORG"]
    frame = pd.read_csv(hf_hub_download("gtfintechlab/finer-ord", "test.csv", repo_type="dataset"), keep_default_na=False)
    save("finer_ord", [(f"finer-{d}-{s}", list(map(str, g.gold_token)), [names[i] for i in g.gold_label], "ORG", "en", d) for (d, s), g in frame.groupby(["doc_idx", "sent_idx"])],
         paper="arXiv 2302.11157", source="hf:gtfintechlab/finer-ord test", licence="CC-BY-NC-4.0", labels_by="human annotators", note="Financial news.")


def wnut17():
    data = load_dataset("flaitenberger/wnut_17", split="test")
    names = data.features["ner_tags"].feature.names
    save("wnut17", [(f"wnut-{r['id']}", r["tokens"], [names[i] for i in r["ner_tags"]], "corporation", "en", r["id"]) for r in data],
         paper="ACL Anthology W17-4418", source="hf:flaitenberger/wnut_17 test", licence="CC-BY-4.0", labels_by="human annotators", note="Social media; only the 'corporation' label counts.")


def conll2002():
    rows = []
    for lang in ("es", "nl"):
        data = load_dataset("BramVanroy/conll2002", lang, split="test")
        names = data.features["ner_tags"].feature.names
        rows += [(f"{lang}-{i}", r["tokens"], [names[t] for t in r["ner_tags"]], "ORG", lang, f"{lang}-{i // 20}") for i, r in enumerate(data)]
    save("conll2002", rows, 500, paper="ACL Anthology W02-2024", source="hf:BramVanroy/conll2002 test", licence="research", labels_by="human annotators", note="News in Spanish and Dutch.")


def mapa():
    rows = []
    for split in ("validation", "test"):
        for i, r in enumerate(load_dataset("joelniklaus/mapa", split=split)):
            if r["language"] in {"de", "en", "es", "fr", "it", "nl", "pt"}:
                rows.append((f"mapa-{split}-{i}", r["tokens"], r["coarse_grained"], "ORGANISATION", r["language"], r["file_name"].rsplit("_", 1)[0]))
    save("mapa", rows, negatives=False, paper="MAPA project", source="hf:joelniklaus/mapa", licence="CC-BY-4.0", labels_by="human annotators", note="EU legal text; companies and institutions.")


def multinerd():
    names = ["O", "B-PER", "I-PER", "B-ORG", "I-ORG", "B-LOC", "I-LOC"]
    rows = []
    for lang in ("de", "fr", "it", "pt"):
        for i, line in enumerate(open(hf_hub_download("Babelscape/multinerd", f"test/test_{lang}.jsonl", repo_type="dataset"), encoding="utf8")):
            r = json.loads(line)
            tags = [names[t] if t < len(names) else ("B-X" if t % 2 else "I-X") for t in r["ner_tags"]]  # the other label types follow the same odd/even order
            rows.append((f"{lang}-{i}", r["tokens"], tags, "ORG", lang, f"{lang}-{i // 20}"))
    save("multinerd", rows, 300, paper="ACL Anthology 2022.findings-naacl.60", source="hf:Babelscape/multinerd test", licence="CC-BY-NC-SA-4.0", labels_by="automatic, from Wikipedia links", note="Wikipedia and news in German, French, Italian and Portuguese.")


def ambiguous():
    """Only names that are a company in one sentence and something else in another, such as Jaguar or Mars."""
    kinds = "PER ORG LOC ANIM BIO CEL DIS EVE FOOD INST MEDIA MYTH PLANT TIME VEHI".split()
    rows, uses = [], {}
    for lang in ("de", "en", "es", "fr", "it", "nl", "pt"):
        for i, line in enumerate(open(hf_hub_download("Babelscape/multinerd", f"train/train_{lang}.jsonl", repo_type="dataset"), encoding="utf8")):  # the test part has only 64 such pairs
            r = json.loads(line)
            tags = ["O" if t == 0 else ("B-" if t % 2 else "I-") + kinds[(t - 1) // 2] for t in r["ner_tags"]]
            text, spans = from_tokens(r["tokens"], tags, {k: k for k in kinds})
            for s, e, kind in spans:
                uses.setdefault((lang, text[s:e]), {}).setdefault(kind, []).append(len(rows))
            rows.append(dict(id=f"{lang}-{i}", text=text, lang=lang, spans=spans))
    picked = {}
    for (lang, name), by_kind in sorted(uses.items()):
        # left out: places (a country name for its team) and events, media and periods (a league is both an event and an organisation)
        others = [i for kind, found in by_kind.items() if kind not in ("ORG", "LOC", "EVE", "MEDIA", "TIME") for i in found]
        if min(len(by_kind.get("ORG", ())), len(others)) >= 2 and len(name) > 1:  # seen at least twice in each meaning, so one wrong label is not enough
            for label, found in ((1, by_kind["ORG"]), (0, others)):
                for i in take(sorted(set(found)), 3):
                    kinds_here = {k for s, e, k in rows[i]["spans"] if rows[i]["text"][s:e] == name}
                    if len(kinds_here) == 1:
                        picked.setdefault(i, []).append([name, label])
    kept = []
    for i, names in sorted(picked.items()):
        r = rows[i]
        spans = [[s, e, "COMPANY" if k == "ORG" else "OTHER"] for s, e, k in r["spans"]]
        kept.append(r | dict(id=f"amb-{r['id']}", group=names[0][0], names=names, spans=spans, label=int(any(y for _, y in names))))
    kept = [r for lang in sorted({r["lang"] for r in kept}) for r in take([r for r in kept if r["lang"] == lang], 150)]
    save_set(CHECK, "ambiguous", kept, paper="ACL Anthology 2022.findings-naacl.60", source="hf:Babelscape/multinerd train", licence="CC-BY-NC-SA-4.0",
             labels_by="automatic, from Wikipedia links", note="The same name as a company and as something else, seven languages.")
    pairs = [p for r in kept for p in r["names"]]
    print("   names used as a company:", sum(p[1] for p in pairs), "| same name with another meaning:", sum(1 - p[1] for p in pairs))


def indian():
    import zipfile

    rows = []
    for lang in ("hi", "bn", "ta", "te", "mr"):
        with zipfile.ZipFile(hf_hub_download("ai4bharat/naamapadam", f"data/{lang}_IndicNER_v1.0.zip", repo_type="dataset")) as z:
            for i, line in enumerate(z.read(next(n for n in z.namelist() if n.endswith("_test.json"))).decode("utf8").splitlines()):
                r = json.loads(line)
                rows.append((f"{lang}-{i}", r["words"], r["ner"], "ORG", lang, f"{lang}-{i}"))
    save("indian", rows, 200, paper="arXiv 2212.10168", source="hf:ai4bharat/naamapadam test", licence="CC0", labels_by="human annotators", note="Five Indian languages. Reported, does not decide.")


if __name__ == "__main__":
    for build in (finer_ord, wnut17, conll2002, mapa, multinerd, ambiguous, indian):
        build()
    if unlabelled:
        todo = ROOT / ".cache/company_unlabelled.jsonl"
        todo.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in unlabelled), encoding="utf8")
        print(f"{len(unlabelled)} unlabelled uses still need a judgement: {todo}")
