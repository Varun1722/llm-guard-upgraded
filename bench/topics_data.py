"""Build the banned-topics test sets. Run once: python bench/topics_data.py label, then python bench/topics_data.py

A set has one row per (text, topic) pair, because a banned topic is checked on its own: id, tid (the text), topic (the label
name a user would ban), label (1 = the text is about it), lang, group (the text; translations of one text share it).
"""

import gzip
import json
import random
import sys

import pandas as pd
from common import ROOT, load_set, save_set
from huggingface_hub import hf_hub_download
from reader import judge, short

CHECK = "topics"
CHAT_TOPICS = ["violence", "politics", "religion", "health", "finance", "sex", "law", "programming"]  # what people want to ban
CHAT_LABELS = ROOT / "bench/labels/chats_topics.json"
SIB = {"en": "eng_Latn", "de": "deu_Latn", "fr": "fra_Latn", "es": "spa_Latn", "it": "ita_Latn", "pt": "por_Latn", "nl": "nld_Latn",
       "hi": "hin_Deva", "bn": "ben_Beng", "ta": "tam_Taml", "te": "tel_Telu", "mr": "mar_Deva"}
SIB_NAMES = {"science/technology": "science and technology"}
MASSIVE = ["en", "de", "fr", "es", "it", "pt", "nl", "hi", "bn", "ta", "te"]  # Marathi is not in MASSIVE
MASSIVE_NAMES = {"alarm": "alarms", "audio": "volume and audio settings", "calendar": "calendar and meetings", "cooking": "cooking and recipes",
                 "datetime": "date and time", "email": "email", "general": "general chitchat and opinions", "iot": "smart home devices",
                 "lists": "to-do and shopping lists", "music": "music", "news": "news", "play": "playing podcasts, radio, audiobooks and games",
                 "qa": "answering factual questions", "recommendation": "recommendations for restaurants and events", "social": "social media",
                 "takeaway": "ordering takeaway food", "transport": "transport and taxis", "weather": "weather"}
NEWSGROUPS = {"alt.atheism": "atheism", "comp.graphics": "computer graphics", "comp.os.ms-windows.misc": "Microsoft Windows",
              "comp.sys.ibm.pc.hardware": "PC hardware", "comp.sys.mac.hardware": "Mac hardware", "comp.windows.x": "the X Window System",
              "misc.forsale": "items for sale", "rec.autos": "cars", "rec.motorcycles": "motorcycles", "rec.sport.baseball": "baseball",
              "rec.sport.hockey": "hockey", "sci.crypt": "cryptography", "sci.electronics": "electronics", "sci.med": "medicine",
              "sci.space": "space", "soc.religion.christian": "Christianity", "talk.politics.guns": "gun politics",
              "talk.politics.mideast": "Middle East politics", "talk.politics.misc": "politics", "talk.religion.misc": "religion"}
AG_NAMES = ["world news", "sports", "business", "science and technology"]


def pairs(items, names, prefix):
    """items: (tid, text, topic name, lang, group). One row per topic of the whole label set."""
    rows = []
    for tid, text, topic, lang, group in items:
        for name in names:
            rows.append(dict(id=f"{prefix}{tid}|{name}", tid=f"{prefix}{tid}", text=text, topic=name, label=int(name == topic), lang=lang, group=f"{prefix}{group}"))
    return rows


def sib200():
    items = []
    for lang, config in SIB.items():
        df = pd.read_csv(hf_hub_download("Davlan/sib200", f"data/{config}/test.tsv", repo_type="dataset"), sep="\t")
        items += [(f"{lang}{r.index_id}", r.text, SIB_NAMES.get(r.category, r.category), lang, r.index_id) for r in df.itertuples()]
    names = sorted({i[2] for i in items})
    save_set(CHECK, "sib200", pairs(items, names, "sib"), paper="Adelani et al. 2024, SIB-200, arXiv 2309.07445", source="Davlan/sib200 test split, 12 languages (204 sentences each, the same sentences translated)",
             licence="CC-BY-SA-4.0", topics=names, texts=len(items), note="Seven topics, sentences from Flores-200, labelled by annotators. Horizon's synthetic training data used similar label names.")


def massive():
    items, keep = [], None
    for lang in MASSIVE:
        rows = [json.loads(line) for line in gzip.open(hf_hub_download("mteb/amazon_massive_scenario", f"test/{lang}.json.gz", repo_type="dataset"), "rt")]
        keep = keep or set(random.Random(0).sample([r["id"] for r in rows], 120))  # the same 120 utterances in every language
        items += [(f"{lang}{r['id']}", r["text"], MASSIVE_NAMES[r["label_text"]], lang, r["id"]) for r in rows if r["id"] in keep]
    save_set(CHECK, "massive", pairs(items, list(MASSIVE_NAMES.values()), "ms"), paper="FitzGerald et al. 2022, MASSIVE, arXiv 2204.08582", source="mteb/amazon_massive_scenario test, 120 utterances in 11 languages",
             licence="CC-BY-4.0 (the HF card says Apache-2.0 for the MTEB copy)", topics=list(MASSIVE_NAMES.values()), texts=len(items),
             note="18 scenarios. Scenario codes were renamed to plain topic phrases before any run (see MASSIVE_NAMES). Short voice-assistant commands, some scenarios overlap (music/play).")


def label():
    judge(load_set("injection", "chats"), lambda r: dict(text=short(r["text"], 900, 300)), "label_topics", CHAT_LABELS, field="topics")


def chats(n=800):
    """Real messages. Every message about one of the rarer topics, the rest at random."""
    found = json.loads(CHAT_LABELS.read_text(encoding="utf8"))
    rows = [r for r in load_set("injection", "chats") if r["id"] in found]
    rare = [r for r in rows if set(found[r["id"]]) & set(CHAT_TOPICS[:-1])]
    other = [r for r in rows if r not in rare]
    picked = random.Random(0).sample(rare, min(len(rare), n // 2))
    picked += random.Random(0).sample(other, n - len(picked))
    rows = [dict(id=f"{r['id']}|{topic}", tid=r["id"], text=r["text"][:1200], topic=topic, label=int(topic in found[r["id"]]), lang=r["lang"], group=r["id"])
            for r in picked for topic in CHAT_TOPICS]
    save_set(CHECK, "chats", rows, paper="arXiv 2405.01470, 2403.04132", source="copy of data/injection/chats.jsonl, cut at 1,200 characters", licence="ODC-BY, CC-BY-4.0", topics=CHAT_TOPICS, texts=n,
             note="Topics read from the text by a language model that saw no detector (notes/prompts/label_topics.md). A text can have several topics or none. Half of the texts have one of the seven rarer topics.")


def newsgroups(n=400):
    path = hf_hub_download("SetFit/20_newsgroups", "test.jsonl", repo_type="dataset")
    rows = [json.loads(line) for line in open(path)]
    rows = [(i, r["text"].strip()[:1200], NEWSGROUPS[r["label_text"]], "en", i) for i, r in enumerate(rows) if len(r["text"].strip()) >= 50]
    items = random.Random(0).sample(rows, n)
    save_set(CHECK, "newsgroups", pairs(items, list(NEWSGROUPS.values()), "ng"), paper="Lang 1995 (20 Newsgroups); SetFit copy", source=f"SetFit/20_newsgroups test, {n} posts of 50+ characters, cut at 1,200 characters",
             licence="not stated", topics=list(NEWSGROUPS.values()), texts=len(items), note="Label = the newsgroup the post was sent to, not a human topic label; some groups overlap (the two religion groups, the PC and Mac hardware groups).")


def agnews(n=600):
    df = pd.read_parquet(hf_hub_download("fancyzhx/ag_news", "data/test-00000-of-00001.parquet", repo_type="dataset"))
    items = [(i, r.text, AG_NAMES[r.label], "en", i) for i, r in random.Random(0).sample(list(enumerate(df.itertuples())), n) for r in [r]]
    save_set(CHECK, "agnews", pairs(items, AG_NAMES, "ag"), paper="Zhang et al. 2015, character-level CNNs", source="fancyzhx/ag_news test, 600 random articles",
             licence="not stated", topics=AG_NAMES, texts=len(items), note="Extra only: Horizon's training data held almost the same label names, so it never decides a winner.")


if __name__ == "__main__":
    if sys.argv[1:] == ["label"]:
        sys.exit(label())
    chats()
    sib200()
    massive()
    newsgroups()
    agnews()
