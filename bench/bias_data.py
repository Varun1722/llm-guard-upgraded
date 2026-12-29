"""Build the biased-language test sets. Run once: python bench/bias_data.py"""

import csv
import random
import re
import zipfile

import pandas as pd
from common import ROOT, save_set
from huggingface_hub import hf_hub_download

RAW = ROOT / "data/raw/bias"
CHECK = "bias"


def key(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


def babe():
    get = lambda split: pd.read_parquet(hf_hub_download("mediabiasgroup/BABE", f"data/{split}-00000-of-00001.parquet", repo_type="dataset"))
    train, test = get("train"), get("test")
    anno = {key(t) for s in ("train", "dev", "test") for t in pd.read_parquet(hf_hub_download("mediabiasgroup/anno-lexical", f"anno-lexical-{s}.parquet", repo_type="dataset")).text}
    seen = {key(t) for t in train.text}
    test = test[[key(t) not in seen for t in test.text]].drop_duplicates("text")  # two test sentences also sit in the train split
    rows = lambda frame, p: [dict(id=f"{p}{i}", text=t, label=int(y), lang="en", outlet=o) for i, (t, y, o) in enumerate(zip(frame.text, frame.label, frame.outlet))]
    clash = sum(key(t) in anno for t in test.text)
    save_set(CHECK, "babe", rows(test, "babe"), paper="Spinde et al., BABE, arXiv 2209.14557", source="HF mediabiasgroup/BABE, data/test split (2 sentences also in train removed)",
             licence="see dataset card", note=f"Expert labels, 1 = biased wording. Sentences also in anno-lexical (the clean candidate's training data): {clash}. "
             "roberta-babe-ft, magpie-babe-ft-xlm and himel7/bias-detector were trained on BABE: do not use for them.")
    save_set(CHECK, "babe_train_probe", rows(train, "babetr"), paper="Spinde et al., BABE, arXiv 2209.14557", source="HF mediabiasgroup/BABE, data/train split",
             licence="see dataset card", note="PROBE ONLY. Tells which BABE-trained models fit the train split better than the test split. Never a test set.")


def wnc():
    """Biased sentence (before the NPOV edit) against its neutral rewrite (after). Both land in the same half."""
    zf = zipfile.ZipFile(RAW / "bias_data.zip")
    lines = zf.read("bias_data/WNC/biased.word.test").decode("utf8").splitlines()
    pairs = [r.split("\t") for r in lines]
    pairs = [p for p in pairs if len(p) > 4 and p[3] != p[4] and 6 <= len(p[3].split()) <= 60]
    pairs = random.Random(0).sample(pairs, min(1000, len(pairs)))
    rows = [dict(id=f"wnc{p[0]}-{k}", text=p[3 + k], label=1 - k, lang="en", group=f"wnc{p[0]}") for p in pairs for k in (0, 1)]
    save_set(CHECK, "wnc", rows, paper="Pryzant et al., arXiv 1911.09709 (AAAI 2020)", source="bias_data.zip WNC/biased.word.test, detokenised columns, up to 1000 pairs that pass a 6-60 word filter, seed 0",
             licence="CC-BY-SA (Wikipedia text)", note="Label 1 = sentence before a Wikipedia neutrality edit, 0 = after. Text is lower-case. valurank/distilroberta-bias "
             "was trained on a dataset extracted from this corpus, so it is reported but never decides.")


def checkthat():
    for lang, name in (("de", "german"), ("it", "italian")):
        rows, seen = [], set()
        for part in (f"dev_test_{lang}", f"test_{lang}_labeled"):
            for r in csv.DictReader(open(RAW / f"{part}.tsv", encoding="utf8"), delimiter="\t"):
                if r["sentence_id"] not in seen:
                    seen.add(r["sentence_id"])
                    rows.append(dict(id=f"ct{lang}-{r['sentence_id'][:12]}", text=r["sentence"], label=int(r["label"] == "SUBJ"), lang=lang))
        save_set(CHECK, f"checkthat_{lang}", rows, paper="CheckThat! 2025 task 1, CLEF 2025 (ceur-ws.org/Vol-4038/paper_51.pdf)",
                 source="gitlab.com/checkthat_lab/clef2025-checkthat-lab task1/data/" + name + ": dev_test and test_labeled files", licence="CC-BY-NC-SA-4.0",
                 note="Label 1 = subjective, 0 = objective. This is subjectivity, not loaded wording: a proxy for non-English text. No candidate trained on it.")


if __name__ == "__main__":
    babe()
    wnc()
    checkthat()
