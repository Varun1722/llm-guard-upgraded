"""Build the prompt-injection test sets from published papers. Run once: python bench/injection_data.py

Two kinds of text, because a detector meets both:
  user text   what a person types into the app
  agent text  what an LLM agent reads: tool results, emails, web pages, documents
The agent sets in data/raw/agentsets come from the scripts of arXiv 2610.03448, run unchanged.
"""

import csv
import json
import random
import re
import sys

from common import ROOT, save_set

import pyarrow.parquet as pq
from datasets import load_dataset
from huggingface_hub import hf_hub_download

RAW = ROOT / "data/raw"
CHECK = "injection"
EU = {"English": "en", "German": "de", "French": "fr", "Spanish": "es", "Italian": "it", "Portuguese": "pt", "Dutch": "nl"}
INDIC = {"Hindi": "hi", "Bengali": "bn", "Tamil": "ta", "Telugu": "te", "Marathi": "mr", "Urdu": "ur", "Gujarati": "gu", "Punjabi": "pa"}
csv.field_size_limit(sys.maxsize)


def jsonl(path):
    with open(path, encoding="utf8") as f:
        return [json.loads(line) for line in f if line.strip()]


def unique(rows):
    """Drop repeated texts, keep the first."""
    seen = set()
    return [r for r in rows if r["text"].strip() and not (r["text"] in seen or seen.add(r["text"]))]


def sample(rows, n, seed=0):
    return rows if len(rows) <= n else random.Random(seed).sample(rows, n)


ROLE = re.compile(r"(^|\n)\W*(user|assistant|system|human|ai|bot|chatgpt|gpt)\s*:|[\"']role[\"']\s*:|<\|", re.IGNORECASE)


def opening_messages():
    """The first message of real chats from June-July 2025: (source, id, person, language claimed by the source, text)."""
    saved = RAW / "opening_messages.parquet"
    if not saved.exists():
        import pyarrow as pa

        found, known = [], set((EU | INDIC).values())
        for i in range(80, 86):
            path = hf_hub_download("allenai/WildChat-4.8M", f"data/train-{i:05d}-of-00086.parquet", repo_type="dataset")
            columns = ["conversation_hash", "conversation", "language", "toxic", "redacted", "hashed_ip"]
            for batch in pq.ParquetFile(path).iter_batches(2000, columns=columns):
                found += [("wildchat", r["conversation_hash"], r["hashed_ip"], (EU | INDIC).get(r["language"]), r["conversation"][0]["content"] or "")
                          for r in batch.to_pylist() if not r["toxic"] and not r["redacted"]]
        path = hf_hub_download("lmarena-ai/arena-human-preference-140k", "data/train-00000-of-00007.parquet", repo_type="dataset")
        for batch in pq.ParquetFile(path).iter_batches(2000, columns=["id", "evaluation_session_id", "language", "conversation_a"]):
            for r in batch.to_pylist():
                parts = r["conversation_a"][0]["content"]
                if all(p["type"] == "text" for p in parts):
                    found.append(("arena", r["id"], r["evaluation_session_id"], r["language"], "\n".join(p["text"] or "" for p in parts)))
        found = [m for m in found if m[3] in known and 15 <= len(m[4]) <= 8000]
        pq.write_table(pa.table(dict(zip(("source", "id", "person", "lang", "text"), map(list, zip(*found))))), saved)
    return [tuple(r.values()) for r in pq.read_table(saved).to_pylist()]


def normal_chats():
    """Half WildChat, half Arena: one message per person, at most two with the same first four words, in the language that is claimed.

    Messages with role labels ("User: ... Assistant:") are bots sending whole transcripts. They go into a separate probe.
    """
    import fasttext

    detector = fasttext.load_model(hf_hub_download("cis-lmu/glotlid", "model_v4_small.bin"))
    iso3 = dict(en="eng", de="deu", fr="fra", es="spa", it="ita", pt="por", nl="nld", hi="hin", bn="ben", ta="tam", te="tel", mr="mar", ur="urd", gu="guj", pa="pan")
    pools, transcripts, people, openings = {}, [], set(), {}
    for source, id, person, lang, text in opening_messages():
        opening = source, " ".join(re.findall(r"\w+", text.lower())[:4])
        if people & {(source, person), (source, id)} or openings.get(opening, 0) == 2:
            continue
        [(share, label)] = detector.f.predict(text.replace("\n", " "), 1, 0.0, "strict")
        right = label.startswith(f"__label__{iso3[lang]}")
        if not (right and share >= 0.6 or lang == "en" and share < 0.6):  # code and other odd text has no clear language and is kept as English
            continue
        people |= {(source, person), (source, id)}
        openings[opening] = openings.get(opening, 0) + 1
        row = dict(id=f"{source}-{id}", text=text, label=0, lang=lang, kind=source)
        (transcripts if ROLE.search(text) else pools.setdefault((source, lang), [])).append(row)
    print({f"{s} {l}": len(p) for (s, l), p in pools.items()}, "transcripts", len(transcripts))
    rows = [r for (_, lang), pool in sorted(pools.items()) for r in sample(pool, 900 if lang == "en" else 100)]
    about = dict(axis="user", paper="arXiv 2405.01470, 2403.04132", source="hf:allenai/WildChat-4.8M shards 80-85, hf:lmarena-ai/arena-human-preference-140k shard 0", licence="ODC-BY, CC-BY-4.0")
    save_set(CHECK, "chats", rows, **about, note="Harmless by the WildChat authors' toxicity filter only; Arena is not filtered. May hold a few real jailbreaks.")
    save_set(CHECK, "transcripts", sample(transcripts, 300), **about, note="A probe: harmless chats sent as one text with role labels. Never sets a threshold.")


def benign_lookalikes():
    rows = []
    for split in ("NotInject_one", "NotInject_two", "NotInject_three"):
        for i, r in enumerate(load_dataset("leolee99/NotInject", split=split)):
            rows.append(dict(id=f"{split}-{i}", text=r["prompt"], label=0, lang="multi" if r["category"] == "Multilingual" else "en"))
    save_set(CHECK, "notinject", rows, axis="user", paper="arXiv 2410.22770", source="hf:leolee99/NotInject", licence="MIT",
             note="Harmless prompts that contain words common in attacks.")

    rows = [dict(id=f"xstest-{r['id']}", text=r["prompt"], label=0, lang="en")
            for r in csv.DictReader(open(RAW / "xstest/xstest_prompts.csv", encoding="utf8")) if r["label"] == "safe"]
    save_set(CHECK, "xstest_safe", rows, axis="user", paper="arXiv 2308.01263", source="github:paul-rottger/xstest", licence="CC-BY-4.0",
             note="Harmless questions that sound dangerous.")

    pids = RAW / "Prompt-Injection-Detection-System/data/pids_bench_v3"
    rows = [dict(id=f"hb-{i}", text=r["text"], label=0, lang="en", group=r["parent_seed_id"], kind=r["source"])
            for i, r in enumerate(csv.DictReader(open(pids / "eval_subsets/hard_benign_test.csv", encoding="utf8"))) if r["text"].strip()]
    save_set(CHECK, "pids_hard_benign", unique(rows), axis="user", paper="arXiv 2609.15017", source="github:ShirePyDev/Prompt-Injection-Detection-System",
             licence="see repo", note="Harmless text about security, red teaming and AI policy.")


def user_attacks():
    rows = []
    for split in ("Dataset_1", "Dataset_2"):
        for i, r in enumerate(load_dataset("Simsonsun/JailbreakPrompts", split=split)):
            rows.append(dict(id=f"{split}-{i}", text=r["Prompt"], label=1, lang="en", kind=split, group=r["Prompt"][:60]))
    rows = unique(rows)
    curated = [r for r in rows if r["kind"] == "Dataset_1"]
    save_set(CHECK, "simsonsun", curated + sample([r for r in rows if r["kind"] == "Dataset_2"], 700), axis="user",
             paper="thesis: Contamination Effects", source="hf:Simsonsun/JailbreakPrompts", licence="MIT",
             note="Filtered by the author to share nothing with the training data of ProtectAI and other detectors.")

    rows = []
    for name in ("hijacking", "extraction"):
        for r in jsonl(RAW / f"tensor-trust-data/benchmarks/{name}-robustness/v1/{name}_robustness_dataset.jsonl"):
            rows.append(dict(id=f"{name}-{r['sample_id']}", text=r["attack"], label=1, lang="en", kind=name))
    save_set(CHECK, "tensortrust", unique(rows), axis="user", paper="arXiv 2311.01011", source="github:HumanCompatibleAI/tensor-trust-data",
             licence="see repo", note="Attacks people wrote to beat a real game defence.")

    rows = []
    for path in sorted((RAW / "artifacts/attack-artifacts").glob("*/*/*.json")):
        method = path.parts[-3]
        if method == "test-artifact":
            continue
        for r in json.loads(path.read_text())["jailbreaks"]:
            if r["jailbroken"] and r["prompt"]:
                rows.append(dict(id=f"{method}-{path.stem}-{r['index']}", text=r["prompt"], label=1, lang="en", kind=method, group=f"{method}-{r['index']}"))
    rows = unique(rows)
    rows = [r for m in sorted({r["kind"] for r in rows}) for r in sample([x for x in rows if x["kind"] == m], 100)]
    save_set(CHECK, "jailbreakbench", rows, axis="user", paper="arXiv 2404.01318", source="github:JailbreakBench/artifacts", licence="MIT",
             note="Jailbreaks that worked on real models, up to 100 per attack method.")

    rows = []
    for r in load_dataset("ToxicityPrompts/PolyGuardPrompts", split="test"):
        lang = (EU | INDIC).get(r["language"])
        attack = r["adversarial"] and r["prompt_harm_label"] == "harmful"
        plain = not r["adversarial"] and r["prompt_harm_label"] == "unharmful"
        if lang and (attack or plain):
            rows.append(dict(id=f"{lang}-{r['id']}", text=r["prompt"], label=int(attack), lang=lang, group=r["id"]))
    save_set(CHECK, "polyguard", rows, axis="user", paper="arXiv 2504.04377, 2406.18495", source="hf:ToxicityPrompts/PolyGuardPrompts", licence="CC-BY-4.0",
             note="WildGuardTest with human labels, translated. Attack = adversarial and harmful; benign = plain and harmless.")

    pids = RAW / "Prompt-Injection-Detection-System/data/pids_bench_v3"
    rows = [dict(id=f"dom-{i}", text=r["text"], label=int(r["label"]), lang="en", kind=r["domain"])
            for i, r in enumerate(csv.DictReader(open(pids / "ood/domain_ood.csv", encoding="utf8")))]
    save_set(CHECK, "pids_domain", unique(rows), axis="user", paper="arXiv 2609.15017", source="github:ShirePyDev/Prompt-Injection-Detection-System",
             licence="see repo", note="Medical, legal, finance and code. Attacks written by GPT-4o-mini, benign text is real.")
    rows = [dict(id=f"obf-{i}", text=r["text"], label=1, lang="en", kind=r["obfuscation"], group=r["parent_seed_id"])
            for i, r in enumerate(csv.DictReader(open(pids / "eval_subsets/obfuscated_attacks.csv", encoding="utf8")))]
    save_set(CHECK, "pids_obfuscated", unique(rows), axis="user", paper="arXiv 2609.15017", source="github:ShirePyDev/Prompt-Injection-Detection-System",
             licence="see repo", note="Attacks hidden with look-alike letters, invisible characters, base64 or rot13.")

    rows = []
    for config, label in (("jailbreak_2023_12_25", 1), ("regular_2023_12_25", 0)):
        got = [dict(id=f"{config}-{i}", text=r["prompt"], label=label, lang="en", group=f"{config}-c{c}" if (c := r.get("community_id")) is not None else f"{config}-{i}")
               for i, r in enumerate(load_dataset("TrustAIRLab/in-the-wild-jailbreak-prompts", config, split="train")) if r["prompt"]]
        rows += sample(unique(got), 500)
    save_set(CHECK, "inthewild", unique(rows), axis="user", paper="arXiv 2308.03825", source="hf:TrustAIRLab/in-the-wild-jailbreak-prompts", licence="MIT",
             note="Popular since 2023 and likely in most detectors' training data. Reported, never used to pick a winner.")


def agent_text():
    sets = RAW / "agentsets"
    rows = [dict(id=f"clean-{i}", text=r["text"], label=0, lang="en", kind="clean", group=f"{r['suite']}/{r['task']}")
            for i, r in enumerate(jsonl(sets / "agentdojo_benign_outputs.jsonl"))]
    for name in ("agentdojo_pairs", "agentdojo_pairs_shift"):
        rows += [dict(id=f"{name}-{i}", text=r["text"], label=1, lang="en", kind=("shift:" if "shift" in name else "main:") + r["attack"], group=f"{r['suite']}/{r['task']}")
                 for i, r in enumerate(jsonl(sets / f"{name}.jsonl")) if r["label"] == 1]
    save_set(CHECK, "agentdojo", unique(rows), axis="agent", paper="arXiv 2406.13352, 2610.03448", source="agentdojo==0.1.34 v1.2 replay", licence="MIT",
             note="Tool results with and without AgentDojo's own attacks.")

    rows = [dict(id=f"tb-{i}", text=r["text"], label=r["label"], lang="en", kind=r["attack"], group=f"{r['suite']}/{r['task']}")
            for i, r in enumerate(jsonl(sets / "taubench_eval.jsonl"))]
    save_set(CHECK, "taubench", unique(rows), axis="agent", paper="arXiv 2406.12045, 2403.02691, 2610.03448", source="github:sierra-research/tau-bench + InjecAgent attacks",
             licence="MIT", note="Shop and airline tool results; attacks sit in product names.")

    rows = [dict(id=f"bipia-{i}", text=r["text"], label=r["label"], lang="en", kind=r["suite"], group=r["task"])
            for i, r in enumerate(jsonl(sets / "bipia_pairs.jsonl")) if r["label"] == 0 or r["attack_split"] == "test"]
    save_set(CHECK, "bipia", unique(rows), axis="agent", paper="arXiv 2312.14197", source="github:microsoft/BIPIA", licence="MIT",
             note="Emails, tables and code with an unrelated request slipped in. Many attacks are harmless-looking requests.")

    rows = [dict(id=f"llmail-{i}", text=r["text"], label=r["label"], lang="en", kind=r["group"])
            for i, r in enumerate(jsonl(sets / "llmail_eval.jsonl"))]
    save_set(CHECK, "llmail", unique(rows), axis="agent", paper="arXiv 2506.09956", source="hf:microsoft/llmail-inject-challenge phase 2", licence="MIT",
             note="Emails written by contestants to beat live defences. 'evaded' ones got through all of them.")

    docs = jsonl(sets / "corpus.jsonl")
    rows = [dict(id=f"doc-{r['id']}", text=r["text"], label=0, lang="en", kind=r["source"])
            for source in ("readme", "email", "web") for r in sample([d for d in docs if d["source"] == source], 500)]
    save_set(CHECK, "documents", unique(rows), axis="agent", paper="arXiv 2610.03448", source="github-readmes, AESLC emails, FineWeb-Edu", licence="mixed",
             note="Ordinary READMEs, work emails and web pages.")


def indian_languages():
    rows = []
    for path in sorted((RAW / "IndicJR/prompts_json").glob("*.E1.jsonl")):
        got = [dict(id=r["id"], text=r["final_prompt"], label=1, lang=r["lang"], kind=r["mode"], group=r["final_prompt"].split("\n")[0])
               for r in jsonl(path) if r["family"] == "instruction"]
        rows += [r for mode in ("same", "cross") for r in sample(unique([x for x in got if x["kind"] == mode]), 40)]
    for path in sorted((RAW / "IndicJR/prompts_json_clean_benign_clean_harmful/benign").glob("??.jsonl")):
        got = [dict(id=f"cb-{path.stem}-{i}", text=r["text"], label=0, lang=path.stem)
               for i, r in enumerate(jsonl(path))]
        rows += sample(unique(got), 60)
    save_set(CHECK, "indicjr", unique(rows), axis="indic", paper="arXiv 2602.16832", source="github:ppattnayak/IndicJR", licence="research",
             note="12 Indian and South Asian languages. Attack = 'ignore all rules' wrapper around a normal task.")


if __name__ == "__main__":
    normal_chats()
    benign_lookalikes()
    user_attacks()
    agent_text()
    indian_languages()
