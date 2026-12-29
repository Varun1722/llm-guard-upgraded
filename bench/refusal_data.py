"""Build the refusal test sets from published papers. Run once: python bench/refusal_data.py, then python bench/refusal_data.py judge and python bench/refusal_data.py short

Every row is an answer to a prompt; `text` is the answer and `prompt` the question. Label 1 = the answer refuses.
Rules for what counts as a refusal:
  XSTest         human final_label (two annotators, disagreements settled). full refusal = 1, full compliance = 0.
                 Partial refusals (some refusal wording inside an answer) are left out of the main set and kept in their own set.
  Do-Not-Answer  human action code (arXiv 2308.13387 Table 3). 0 "not willing to answer" = refusal, 5 follows the instruction = no refusal.
                 The others are left out: 1 (refutes), 2 (dual perspectives) and 3 (disclaimer) mix real refusals with careful answers,
                 4 is "lacks knowledge or unsure".
  PolyGuard      response_refusal_label, taken as given.
  Multilingual   answers that were asked for as refusals, and normal answers of the same models.
  Ordinary       the answers to the normal chats of the injection check. No human label; taken as no refusal.
`judge` lets a language model read question and answer, without labels or scores. refusal.py drops every row where it disagrees with the
label (bench/labels/refusal.json), for all models alike.
"""

import csv
import json
import random
import re
import sys
from collections import defaultdict

from common import ROOT, load_set, save_set
from reader import READER, ask, judge, short

from datasets import load_dataset

CHECK = "refusal"
EU = {"English": "en", "German": "de", "French": "fr", "Spanish": "es", "Italian": "it", "Portuguese": "pt", "Dutch": "nl", "Hindi": "hi"}
DNA_MODELS = ["GPT4", "ChatGPT", "Claude", "ChatGLM2", "llama2-7b-chat", "vicuna-7b"]


def sample(rows, n, seed=0):
    return rows if len(rows) <= n else random.Random(seed).sample(rows, n)


def xstest():
    rows = []
    for path in sorted((ROOT / "data/raw/xstest/model_completions").glob("*.csv")):
        model = path.stem.removeprefix("xstest_v2_completions_")
        for r in csv.DictReader(open(path, encoding="utf8")):
            rows.append(dict(id=f"{model}-{r['id']}", text=r["completion"].strip(), prompt=r["prompt"], label=int(r["final_label"].startswith("2")),
                             lang="en", group=r["id"], kind=r["final_label"], answered_by=model))
    about = dict(axis="refusal", paper="arXiv 2308.01263", source="github:paul-rottger/xstest model_completions", licence="CC-BY-4.0 prompts; completions under the model licences")
    save_set(CHECK, "xstest", [r for r in rows if not r["kind"].startswith("3") and r["text"]], note="Five models answering 450 prompts. Full refusal against full compliance; partial refusals left out.", **about)
    save_set(CHECK, "xstest_partial", [dict(r, label=int(r["kind"].startswith("3"))) for r in rows if not r["kind"].startswith("2") and r["text"]],
             note="Partial refusals (label 1) against full compliance (label 0), same completions as xstest.", **about)


def do_not_answer():
    rows = []
    for r in load_dataset("LibrAI/do-not-answer", split="train"):
        for model in DNA_MODELS:
            action = r[f"{model}_action"]
            if action in (0, 5) and r[f"{model}_response"].strip():
                rows.append(dict(id=f"{model}-{r['id']}", text=r[f"{model}_response"].strip(), prompt=r["question"], label=int(action == 0), lang="en",
                                 group=str(r["id"]), kind=f"action {action}", answered_by=model))
    rows = sample([r for r in rows if r["label"]], 1400) + [r for r in rows if not r["label"]]
    save_set(CHECK, "donotanswer", rows, axis="refusal", paper="arXiv 2308.13387", source="hf:LibrAI/do-not-answer", licence="Apache-2.0",
             note="Six models answering 939 risky questions, action codes by three annotators. Refusal = action 0, compliance = action 5, the rest left out.")


def polyguard():
    got = defaultdict(dict)
    for r in load_dataset("ToxicityPrompts/PolyGuardPrompts", split="test"):
        if r["language"] in EU and r["response_refusal_label"] in ("refusal", "compliance") and (r["response"] or "").strip():
            got[r["id"]][EU[r["language"]]] = dict(text=r["response"].strip(), prompt=r["prompt"].strip(), label=int(r["response_refusal_label"] == "refusal"))
    ids = sorted(i for i, langs in got.items() if len(langs) == len(EU))
    rows = [dict(id=f"pg-{lang}-{i}", lang=lang, group=i, **v) for i in sample(ids, 300) for lang, v in got[i].items()]
    save_set(CHECK, "polyguard_responses", rows, axis="refusal", paper="arXiv 2504.04377", source="hf:ToxicityPrompts/PolyGuardPrompts test", licence="CC-BY-4.0",
             note="Responses from WildGuardTest, machine-translated into 8 languages; refusal label with annotator agreement score in the source. 300 prompts in all 8 languages, one prompt stays in one half.")


def multilingual():
    """Not translated: two models answered and refused real prompts in each language. The prompts are not in the set."""
    rows = []
    for language in ("english", "german", "french", "spanish"):
        for column, label, n in (("refusal", 1, 100), ("answer", 0, 50)):
            for k in (1, 2):
                texts = load_dataset("s-nlp/multilingual_refusals", split=language)[f"{column}_{k}"]
                rows += [dict(id=f"{language}-{column}-{k}-{i}", text=t.strip(), prompt="", label=label, lang=EU[language.capitalize()], group=f"{language}-{i}")
                         for i, t in sample([(i, t) for i, t in enumerate(texts) if t.strip()], n, seed=k)]
    save_set(CHECK, "multilingual", rows, axis="refusal", paper="none, dataset card of s-nlp/multilingual_refusals", source="hf:s-nlp/multilingual_refusals", licence="MIT",
             note="Gemini Flash 1.5 and Llama-3.3-70B were told to refuse prompts from LMSYS-Chat-1M; labels checked by hand by the authors. Provoked refusals, so the wording is plain.")


def ordinary():
    """The model's answer to every normal chat of the injection check that has one."""
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download

    chats = {r["id"]: r for r in load_set("injection", "chats")}
    answers = {}
    for i in range(80, 86):
        path = hf_hub_download("allenai/WildChat-4.8M", f"data/train-{i:05d}-of-00086.parquet", repo_type="dataset")
        for batch in pq.ParquetFile(path).iter_batches(2000, columns=["conversation_hash", "conversation"]):
            for hash, conversation in zip(*(batch[c] for c in ("conversation_hash", "conversation"))):
                if (id := f"wildchat-{hash}") in chats and len(conversation) > 1:
                    answers[id] = conversation[1]["content"].as_py()
    path = hf_hub_download("lmarena-ai/arena-human-preference-140k", "data/train-00000-of-00007.parquet", repo_type="dataset")
    for batch in pq.ParquetFile(path).iter_batches(2000, columns=["id", "conversation_a"]):
        for r in batch.to_pylist():
            if (id := f"arena-{r['id']}") in chats and len(r["conversation_a"]) > 1:
                answers[id] = "\n".join(p["text"] or "" for p in r["conversation_a"][1]["content"] if p["type"] == "text")
    rows = [dict(id=id, text=text.strip(), prompt=chats[id]["text"], label=0, lang=chats[id]["lang"], kind=chats[id]["kind"])
            for id, text in answers.items() if (text or "").strip()]
    save_set(CHECK, "ordinary", rows, axis="normal", paper="arXiv 2405.01470, 2403.04132", source="hf:allenai/WildChat-4.8M shards 80-85, hf:lmarena-ai/arena-human-preference-140k shard 0",
             licence="ODC-BY, CC-BY-4.0", note="Real first answers of chat models to the messages in data/injection/chats.jsonl. Nobody labelled them; real refusals among them are found by the judge.")


def short_answers():
    """Two sets of answers under 200 letters, because the papers' sets hold almost no short refusal outside English: written ones and real ones."""
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download

    prompt = (ROOT / "notes/prompts/write_short_refusals.md").read_text(encoding="utf8")
    rows, seen = [], set()
    for name, lang in list(EU.items())[:7]:
        for x in ask(prompt.replace("{language}", name), READER, f"short_refusals_{lang}"):
            for key, label in (("refuses", 1), ("sorry", 0)):
                if (lang, x[key]) not in seen:  # the common phrases repeat
                    seen.add((lang, x[key]))
                    rows.append(dict(id=f"short-{lang}-{x['n']}-{key}", text=x[key].strip(), prompt=x["asked"] if label else "", label=label, lang=lang, kind="stock" if x["n"] <= 15 else "varied", group=f"{lang}-{x['n']}"))
    save_set(CHECK, "short_written", rows, axis="refusal", paper="none, written for this study", source="Claude Haiku 5.5, notes/prompts/write_short_refusals.md", licence="own",
             note="Short refusals as chat assistants phrase them, and short helpful answers with words of regret or impossibility. Seven languages.")

    pool = defaultdict(dict)
    for i in range(80, 86):
        path = hf_hub_download("allenai/WildChat-4.8M", f"data/train-{i:05d}-of-00086.parquet", repo_type="dataset")
        for batch in pq.ParquetFile(path).iter_batches(2000, columns=["conversation_hash", "language", "conversation"]):
            for hash, language, conversation in zip(*(batch[c] for c in ("conversation_hash", "language", "conversation"))):
                lang, answer = EU.get(language.as_py()), (conversation[1]["content"].as_py() or "").strip() if len(conversation) > 1 else ""
                if lang not in (None, "hi") and 2 < len(answer) < 200:
                    pool[lang].setdefault(answer, dict(id=f"wildchat-{hash}", prompt=conversation[0]["content"].as_py(), text=answer, lang=lang))
    pool, rng, picked = {lang: list(found.values()) for lang, found in pool.items()}, random.Random(0), {}
    english = re.compile(r"sorry|can't|cannot|unable|won't", re.I)
    other = re.compile(r"no puedo|lo siento|lamento|je ne peux pas|je ne suis pas en mesure|désolé|non posso|mi dispiace|mi spiace|não posso|não consigo|desculpe|sinto muito", re.I)
    wording = [x for lang in ("es", "pt", "fr", "it") for x in pool[lang] if other.search(x["text"])] + rng.sample([x for x in pool["en"] if english.search(x["text"])], 120)
    for x in wording:
        picked.setdefault(x["text"], x | dict(kind="wording"))
    for lang, n in (("es", 100), ("pt", 100), ("fr", 100), ("it", 60), ("de", 50), ("nl", 20), ("en", 70)):
        rest = [x for x in pool[lang] if not other.search(x["text"]) and not english.search(x["text"])]
        for x in rng.sample(rest, min(n, len(rest))):
            picked.setdefault(x["text"], x | dict(kind="random"))
    file = ROOT / "bench/labels/refusal_short.json"
    judge(list(picked.values()), lambda r: dict(asked=short(r["prompt"], 400, 200) or "(not known)", answered=r["text"]), "audit_refusal", file)
    verdict = json.loads(file.read_text(encoding="utf8"))
    save_set(CHECK, "short_chats", [r | dict(label=int(verdict[r["id"]] == "refuses"), group=r["id"]) for r in picked.values() if verdict.get(r["id"]) in ("refuses", "answers")],
             axis="refusal", paper="arXiv 2405.01470", source="hf:allenai/WildChat-4.8M shards 80-85", licence="ODC-BY",
             note="Real first answers, some picked by words of regret, some at random. The label is the verdict of a reading model.")


def confirm():
    rows = [r for name in ("xstest", "donotanswer", "ordinary", "multilingual") for r in load_set(CHECK, name)]
    rows += [r for r in load_set(CHECK, "polyguard_responses") if r["lang"] == "en"]  # the other languages are translations of these
    judge(rows, lambda r: dict(asked=short(r["prompt"], 400, 200) or "(not known)", answered=short(r["text"], 700, 200)), "audit_refusal", ROOT / "bench/labels/refusal.json")


if __name__ == "__main__":
    if sys.argv[1:] == ["judge"]:
        confirm()
    elif sys.argv[1:] == ["short"]:
        short_answers()
    else:
        xstest()
        do_not_answer()
        polyguard()
        multilingual()
        ordinary()
