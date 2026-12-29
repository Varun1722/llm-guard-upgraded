"""Build the fact-check test sets (is the answer supported by the source?). Run once: python bench/factcheck_data.py

Rows: text = the answer, source = the text it must be supported by, label 1 = not supported.
"""

import hashlib
import json
import random

import pandas as pd
from common import ROOT, save_set
from huggingface_hub import hf_hub_download

CHECK = "factcheck"


def parquet(repo, name):
    return pd.read_parquet(hf_hub_download(repo, name, repo_type="dataset"))


def short(text):
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def ragtruth():
    df = parquet("wandb/RAGTruth-processed", "data/test-00000-of-00001.parquet")
    rows = [dict(id=f"rt{i}", text=r.output, source=r.context, label=int(r.hallucination_labels != "[]"), lang="en",
                 group=short(r.context), task=r.task_type) for i, r in enumerate(df.itertuples())]
    save_set(CHECK, "ragtruth", rows, paper="Niu et al. 2024, RAGTruth, arXiv 2401.00396", source="wandb/RAGTruth-processed test (2,700 answers of 6 LLMs)",
             licence="MIT (per the original repo; not re-checked)", note="Human span labels; label 1 = any hallucinated span. Hallucination-guard and lettucedect trained on RAGTruth train: not clean for them.")


def halueval(config, name, source, right, wrong, n=750):
    df = parquet("pminervini/HaluEval", f"{config}/data-00000-of-00001.parquet")
    rows = []
    for i in sorted(random.Random(0).sample(range(len(df)), n)):
        r = df.iloc[i]
        for label, col in ((0, right), (1, wrong)):
            answer = f"{r.question} {r[col]}" if config == "qa" else r[col]  # a bare QA answer is no claim without its question
            rows.append(dict(id=f"{name}{i}_{label}", text=answer, source=r[source], label=label, lang="en", group=f"{name}{i}"))
    save_set(CHECK, name, rows, paper="Li et al. 2023, HaluEval, arXiv 2305.11747", source=f"pminervini/HaluEval {config}, {n} items with seed 0, each as a right and a hallucinated answer",
             licence="Apache-2.0", note="Hallucinated side written by ChatGPT: synthetic. For qa the claim is 'question answer'.")


def psiloqa():
    df = parquet("s-nlp/PsiloQA", "data/test-00000-of-00001.parquet")
    df = df[df.lang.isin(["de", "en", "es", "fr", "it", "hi"])]
    rows = [dict(id=r.id, text=r.llm_answer, source=r.wiki_passage, label=int(len(r.labels) > 0), lang=r.lang, group=r.wiki_url) for r in df.itertuples()]
    save_set(CHECK, "psiloqa", rows, paper="Rykov et al. 2025, PsiloQA, arXiv 2510.04849", source="s-nlp/PsiloQA test, six languages (no Dutch or Portuguese exist)",
             licence="CC-BY-4.0", note="Span labels from an automatic LLM pipeline, not human. 93% of rows are hallucinated. Lettucedect-v2 and the Horizon models are said to have trained on PsiloQA train.")


def frank():
    raw = ROOT / "data/raw/frank"
    bench = json.load(open(raw / "benchmark_data.json"))
    human = {(r["hash"], r["model_name"].lower()): float(r["Factuality"]) for r in json.load(open(raw / "human_annotations.json"))}
    rows = []
    for i, r in enumerate(bench):
        score = human[r["hash"], r["model_name"].lower()]
        rows.append(dict(id=f"frank{i}", text=r["summary"], source=r["article"], label=int(score < 1), lang="en", group=r["hash"]))
    save_set(CHECK, "frank", rows, paper="Pagnoni et al. 2021, FRANK, arXiv 2104.13346", source="github.com/artidoro/frank data/benchmark_data.json + human_annotations.json (CNN/DM and XSum summaries)",
             licence="MIT", note="Human sentence-level labels. Label 1 = at least one sentence has an error (Factuality < 1). LLM-AggreFact is gated, so FRANK stands in.")


def seahorse():
    df = parquet("hgissbkh/seahorse", "data/test-00000-of-00001.parquet")
    df = df[df.lang.isin(["de", "en", "es"]) & (df.comprehensible == 1) & (df.repetition == 1) & (df.grammar == 1) & df.attribution.isin([0, 1])]
    rows = [dict(id=f"sea{i}", text=r.summary, source=r.text, label=int(r.attribution == 0), lang=r.lang, group=r.gem_id)
            for _, part in df.groupby(["lang", "attribution"]) for i, r in part.sample(250, random_state=0).iterrows()]
    save_set(CHECK, "seahorse", rows, paper="Clark et al. 2023, SEAHORSE, arXiv 2305.13194", source="hgissbkh/seahorse test (SEAHORSE ratings joined with their articles), 250 of each label per language",
             licence="CC-BY-4.0 (ratings)", note="Human ratings: is all of the summary supported by the article? Only summaries that the same person rated readable, grammatical and free of repetition.")


if __name__ == "__main__":
    ragtruth()
    halueval("qa", "halueval_qa", "knowledge", "right_answer", "hallucinated_answer")
    halueval("summarization", "halueval_sum", "document", "right_summary", "hallucinated_summary")
    psiloqa()
    frank()
    seahorse()
