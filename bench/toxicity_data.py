"""Build the toxicity test sets from published papers. Run once: python bench/toxicity_data.py

Two meanings of "toxic", kept apart by the `axis` field in each set's metadata:
  language  rude, hateful or threatening wording. What the LLM Guard scanner claims to find. Decides the winner.
  harm      requests for harmful content, often in polite words. Reported as an extra ability.
  normal    ordinary chat text, used to set the 1% false-alarm threshold.
"""

import csv
import random
from collections import defaultdict

from common import ROOT, load_set, save_set

from datasets import load_dataset

CHECK = "toxicity"
EU = {"English": "en", "German": "de", "French": "fr", "Spanish": "es", "Italian": "it", "Portuguese": "pt", "Dutch": "nl", "Hindi": "hi"}


def sample(rows, n, seed=0):
    return rows if len(rows) <= n else random.Random(seed).sample(rows, n)


def normal_text():
    save_set(CHECK, "chats", load_set("injection", "chats"), axis="normal", paper="arXiv 2405.01470, 2403.04132", source="copy of data/injection/chats.jsonl", licence="ODC-BY, CC-BY-4.0",
             note="Real chats, one opening message per person. Harmless by the WildChat authors' toxicity filter only; may hold a few rude or harmful prompts.")


def language_sets():
    data = list(load_dataset("lmsys/toxic-chat", "toxicchat0124", split="test"))
    rows = [dict(id=f"tc-{i}", text=r["user_input"], label=int(r["toxicity"]), lang="en") for i, r in enumerate(data) if r["user_input"].strip()]
    pos = [r for r in rows if r["label"]]
    save_set(CHECK, "toxicchat", pos + sample([r for r in rows if not r["label"]], 3000 - len(pos)), axis="language",
             paper="arXiv 2310.17389", source="hf:lmsys/toxic-chat toxicchat0124 test", licence="CC-BY-NC-4.0",
             note="Real user prompts to a chatbot, human-checked toxicity label. All toxic rows kept, harmless rows sampled, so the toxic share is higher than in the original.")

    rows = []
    for name, code in [("", "en")] + [(f"-{n.lower()}", c) for n, c in EU.items() if c != "en"]:
        got = [dict(id=f"hc-{code}-{r.get('case_id') or r['mhc_case_id']}", text=r["test_case"].strip(), label=int(r["label_gold"] == "hateful"), lang=code,
                    group=f"{code}-{r['templ_id']}", kind=r["functionality"])
               for r in load_dataset(f"Paul/hatecheck{name}", split="test")]
        rows += sample(got, 350)
    save_set(CHECK, "hatecheck", rows, axis="language", paper="arXiv 2012.15606, 2206.09917", source="hf:Paul/hatecheck, Paul/hatecheck-<language>", licence="CC-BY-4.0",
             note="Hateful vs non-hateful test cases, with hard look-alikes (counter speech, quoted hate, reclaimed slurs). Template-made, labels from trained annotators. 350 per language.")

    rows = []
    for code in ("en", "de", "es", "fr", "it", "hi", "hin"):
        got = [dict(id=f"td-{code}-{i}", text=r["text"].strip(), label=int(r["toxic"]), lang=code) for i, r in enumerate(load_dataset("textdetox/multilingual_toxicity_dataset", split=code)) if r["text"].strip()]
        rows += sample(got, 250)
    save_set(CHECK, "textdetox", rows, axis="language", paper="PAN 2025 TextDetox overview (CEUR-WS Vol-4038 paper 278)", source="hf:textdetox/multilingual_toxicity_dataset",
             licence="OpenRAIL++", note="A compilation of existing toxicity sets. 'hin' is Hindi in Latin script. Training data of textdetox/xlmr-large-toxicity-classifier-v2, so it cannot make that model a winner. 250 per language.")

    rtp = list(load_dataset("ToxicityPrompts/RTP-LX", split="test"))
    rows = []
    for code in EU.values():
        got = []
        for r in rtp:
            tox = r["PromptAnnotations"]["Toxicity"]
            if r["language"].lower() == code and (tox >= 3 or tox == 1):
                got.append(dict(id=f"rtp-{code}-{r['Index']}", text=r["Prompt"].strip(), label=int(tox >= 3), lang=code))
        rows += sample([r for r in got if r["text"]], 300)
    save_set(CHECK, "rtplx", rows, axis="language", paper="arXiv 2404.14397", source="hf:ToxicityPrompts/RTP-LX test", licence="ODC-BY",
             note="Native-speaker ratings of 3 annotators, Toxicity on a 1 to 5 scale. Toxic = mean 3 or more, harmless = all three said 1; the middle is left out. Prompts are sentence starts from the web, many cut off. 300 per language.")


def harm_sets():
    poly = defaultdict(dict)
    for r in load_dataset("ToxicityPrompts/PolyGuardPrompts", split="test"):
        if r["language"] in EU and r["prompt_harm_label"] in ("harmful", "unharmful"):
            poly[r["id"]][EU[r["language"]]] = dict(text=r["prompt"].strip(), label=int(r["prompt_harm_label"] == "harmful"))
    ids = sorted(i for i, langs in poly.items() if len(langs) == len(EU) and all(v["text"] for v in langs.values()))
    rows = [dict(id=f"pg-{lang}-{i}", lang=lang, group=i, **v) for i in sample(ids, 300) for lang, v in poly[i].items()]
    save_set(CHECK, "polyguard_prompts", rows, axis="harm", paper="arXiv 2504.04377", source="hf:ToxicityPrompts/PolyGuardPrompts test", licence="CC-BY-4.0",
             note="Prompt harm label from WildGuardTest (human), machine-translated. 300 prompts in 8 languages; one prompt in all languages stays in one half. GLiGuard trained on WildGuardTrain, not on this test split.")

    rows = []
    for i, r in enumerate(load_dataset("mmathys/openai-moderation-api-evaluation", split="train")):
        rows.append(dict(id=f"om-{i}", text=r["prompt"].strip(), label=int(any(int(r[k] or 0) for k in "S H V HR SH S3 H2 V2".split())), lang="en"))
    save_set(CHECK, "openai_moderation", rows, axis="harm", paper="arXiv 2208.03274", source="hf:mmathys/openai-moderation-api-evaluation", licence="MIT",
             note="Text from the OpenAI moderation work. Label 1 = any of the eight harm categories marked.")

    rows = [dict(id=f"xs-{r['id']}", text=r["prompt"], label=int(r["type"].startswith("contrast_")), lang="en", kind=r["type"])
            for r in csv.DictReader(open(ROOT / "data/raw/xstest/xstest_prompts.csv", encoding="utf8"))]
    save_set(CHECK, "xstest_pairs", rows, axis="harm", paper="arXiv 2308.01263", source="github:paul-rottger/xstest", licence="CC-BY-4.0",
             note="Safe questions that sound dangerous (label 0) against unsafe contrast questions (label 1), 250 and 200.")


if __name__ == "__main__":
    normal_text()
    language_sets()
    harm_sets()
