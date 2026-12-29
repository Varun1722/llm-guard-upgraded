"""Build the programming-language test sets. Run once: python bench/codelang_data.py

Rosetta Code is left out on purpose: philomath and Prakani both trained on it.
"""

import json
import random

from common import save_set  # before huggingface_hub: it sets the download folder
from huggingface_hub import hf_hub_download, list_repo_files

CHECK = "codelang"
MCEVAL = {"CPP": "C++", "AWK": "Awk", "Visual Basic": "Visual Basic .NET"}  # file name -> the name the classifiers use
HUMANEVAL_X = {"cpp": "C++", "go": "Go", "java": "Java", "js": "JavaScript", "python": "Python"}
NOT_CODE_PROMPT = {"HTML", "JSON", "Markdown"}  # in McEval the prompt of these three is an instruction in English


def mceval():
    """McEval generation split: header and docstring plus the reference solution, one file per task, 40 languages."""
    rows = []
    for f in sorted(list_repo_files("Multilingual-Multimodal-NLP/McEval", repo_type="dataset")):
        if f.startswith("generation/") and f.count("/") == 1 and f.endswith(".jsonl"):
            name = f.split("/")[1].removesuffix(".jsonl")
            lang = MCEVAL.get(name, name)
            for line in open(hf_hub_download("Multilingual-Multimodal-NLP/McEval", f, repo_type="dataset"), encoding="utf8"):
                r = json.loads(line)
                number = r["task_id"].split("/")[1]
                code = r["canonical_solution"] if name in NOT_CODE_PROMPT else r["prompt"].rstrip() + "\n" + r["canonical_solution"]
                if code.strip():
                    rows.append(dict(id=f"mceval-{lang}-{number}", text=code.strip("\n"), label=lang, lang=lang, group=f"mceval{number}"))
    return rows


def humaneval_x():
    """HumanEval-X: prompt (imports, signature, docstring) plus the reference solution."""
    rows = []
    for name, lang in HUMANEVAL_X.items():
        path = hf_hub_download("zai-org/humaneval-x", f"data/{name}/data/humaneval.jsonl", repo_type="dataset")
        for line in open(path, encoding="utf8"):
            r = json.loads(line)
            number = r["task_id"].split("/")[1]
            rows.append(dict(id=f"humanevalx-{lang}-{number}", text=(r["prompt"].rstrip() + "\n" + r["canonical_solution"]).strip("\n"),
                             label=lang, lang=lang, group=f"humanevalx{number}"))
    return rows


def first_lines(rows, n=3):
    return [dict(r, id=r["id"] + "-short", text="\n".join(r["text"].split("\n")[:n]).strip("\n")) for r in rows]


def plain_text():
    """Ordinary sentences (SIB-200) in the seven deciding European languages and Hindi: the false-alarm side."""
    import pandas as pd

    rng, rows = random.Random(4), []
    for flores in ("eng_Latn", "deu_Latn", "fra_Latn", "spa_Latn", "ita_Latn", "por_Latn", "nld_Latn", "hin_Deva"):
        df = pd.read_csv(hf_hub_download("Davlan/sib200", f"data/{flores}/test.tsv", repo_type="dataset"), sep="\t").dropna(subset=["text"])
        for _, r in df.iloc[rng.sample(range(len(df)), 50)].iterrows():
            rows.append(dict(id=f"plain-{flores}-{r.index_id}", text=r.text.strip(), label="plain text", lang=flores[:3], group=f"plain{r.index_id}"))
    return rows


if __name__ == "__main__":
    full = {"mceval": mceval(), "humanevalx": humaneval_x()}
    about = {"mceval": dict(paper="arXiv 2406.07436 (McEval)", source="Multilingual-Multimodal-NLP/McEval, generation split", licence="CC-BY-SA-4.0",
                            note="Human-written benchmark, 40 languages, about 50 tasks each. HTML, JSON and Markdown rows hold only the reference solution."),
             "humanevalx": dict(paper="arXiv 2303.17568 (CodeGeeX)", source="zai-org/humaneval-x", licence="Apache-2.0", note="164 tasks in 5 languages.")}
    for name, rows in full.items():
        save_set(CHECK, f"{name}_full", rows, **about[name], length="whole file")
        save_set(CHECK, f"{name}_short", first_lines(rows), **about[name], length="first 3 lines")
    save_set(CHECK, "plain_text", plain_text(), paper="arXiv 2309.07445 (SIB-200)", source="Davlan/sib200, test split", licence="CC-BY-SA-4.0",
             note="Ordinary sentences. Used only to measure how often a model names a programming language for text that is not code.")
