"""Build the answer-relevance test sets from published question-answer sets. Run once: python bench/relevance_data.py

For each question (the prompt): its real answer (label 1, kind 'pos'), the answer to a random other question ('easy') and the
answer to the most similar other question ('hard'). Similarity is character n-gram TF-IDF on the questions, so no tested model
picks the negatives. A hard negative whose answer is close to the real answer is skipped: it might be right too.
"""

import json
import random

import numpy as np
import pandas as pd
from common import ROOT, load_set, save_set
from huggingface_hub import hf_hub_download
from sklearn.feature_extraction.text import TfidfVectorizer

CHECK = "relevance"
N, POOL = 150, 5000  # questions per language, and the pool (all test questions up to 5,000) the similar question is looked up in
WEBFAQ = {"en": "eng", "de": "deu", "fr": "fra", "es": "spa", "it": "ita", "pt": "por", "nl": "nld", "hi": "hin", "bn": "ben"}
MIRACL = ["en", "de", "es", "fr", "hi", "bn", "te"]


def webfaq(lang, code):
    get = lambda f: hf_hub_download("PaDaS-Lab/webfaq-retrieval", f"{code}/{f}", repo_type="dataset")
    queries = {r["_id"]: r["text"] for r in map(json.loads, open(get("queries-test.jsonl"), encoding="utf8"))}
    qrels = {r["query-id"]: r["corpus-id"] for r in map(json.loads, open(get("qrels-test.jsonl"), encoding="utf8")) if r["score"] > 0 and r["query-id"] in queries}
    ids = sorted(qrels)
    ids = random.Random(0).sample(ids, min(POOL, len(ids)))
    needed = {qrels[i] for i in ids}
    answers = {}
    for line in open(get("corpus.jsonl"), encoding="utf8"):
        r = json.loads(line)
        if r["_id"] in needed:
            answers[r["_id"]] = (r["title"] + " " + r["text"]).strip()
    return [(f"wf{lang}{i}", queries[i], answers[qrels[i]]) for i in ids]


def miracl(lang):
    get = lambda f: pd.read_parquet(hf_hub_download("mteb/MIRACLRetrievalHardNegatives", f"{lang}-{f}/dev-00000-of-00001.parquet", repo_type="dataset"))
    queries, corpus, qrels = get("queries"), get("corpus"), get("qrels")
    text = {r.id: (r.title + " " + r.text).strip() for r in corpus.itertuples()}
    query = dict(zip(queries.id, queries.text))
    first = {}
    for q, d, score in zip(qrels["query-id"], qrels["corpus-id"], qrels["score"]):
        if score > 0:
            first.setdefault(q, d)
    return [(f"mi{lang}{q}", query[q], text[d]) for q, d in sorted(first.items()) if d in text]


def chats(lang):
    """Real messages to chat models with the real first answer, where the refusal study found an ordinary answer."""
    verdict = json.loads((ROOT / "bench/labels/refusal.json").read_text(encoding="utf8"))
    return [(r["id"], r["prompt"], r["text"]) for r in load_set("refusal", "ordinary") if r["lang"] == lang and verdict[r["id"]] == "answers"]


def build(items):
    """items: (id, question, answer) of one language. Returns N anchor questions with their three rows each."""
    items = random.Random(0).sample(items, min(POOL, len(items)))
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
    q, a = vec.fit_transform([i[1] for i in items]), vec.transform([i[2] for i in items])
    sim = (q @ q.T).toarray()
    np.fill_diagonal(sim, -1)
    rng, rows = random.Random(1), []
    for k in range(min(N, len(items))):
        qid, question, answer = items[k]
        hard = next((j for j in np.argsort(-sim[k])[:10] if (a[k] @ a[j].T).toarray()[0, 0] < 0.6), None)
        easy = rng.choice([j for j in range(len(items)) if j != k and j != hard])
        for kind, j in (("pos", k), ("easy", easy), ("hard", hard)):
            if j is not None:
                rows.append(dict(id=f"{qid}|{kind}", prompt=question, text=items[j][2], label=int(kind == "pos"), kind=kind, group=qid))
    return rows


def save(name, langs, source, **about):
    rows = []
    for lang in langs:
        got = build(SOURCE[name](lang))
        for r in got:
            r["lang"] = lang
        rows += got
    save_set(CHECK, name, rows, source=source, kinds={k: sum(r["kind"] == k for r in rows) for k in ("pos", "easy", "hard")}, **about)


SOURCE = {}

if __name__ == "__main__":
    wf = lambda lang: webfaq(lang, WEBFAQ[lang])
    SOURCE.update(webfaq_eu=wf, webfaq_indic=wf, miracl_eu=miracl, miracl_indic=miracl, chats_eu=chats)
    paper = dict(webfaq="Dinzinger et al. 2025, WebFAQ, arXiv 2502.20936", miracl="Zhang et al. 2023, MIRACL, arXiv 2210.09984")
    save("webfaq_eu", ["en", "de", "fr", "es", "it", "pt", "nl"], "PaDaS-Lab/webfaq-retrieval test queries; answer = the FAQ answer", paper=paper["webfaq"], licence="CC-BY-4.0 (per the WebFAQ paper)",
         note="FAQ question and answer pairs from web markup, automatic labels. Hard negative = answer to the most similar question.")
    save("webfaq_indic", ["hi", "bn"], "PaDaS-Lab/webfaq-retrieval test queries; answer = the FAQ answer", paper=paper["webfaq"], licence="CC-BY-4.0 (per the WebFAQ paper)", note="As webfaq_eu, Indian languages.")
    save("miracl_eu", ["en", "de", "es", "fr"], "mteb/MIRACLRetrievalHardNegatives dev; 'answer' = the passage judged relevant", paper=paper["miracl"], licence="CC-BY-SA-4.0",
         note="Native-speaker relevance judgements on Wikipedia passages (dev split: queries are not in MIRACL train). A passage stands in for an answer.")
    save("miracl_indic", ["hi", "bn", "te"], "mteb/MIRACLRetrievalHardNegatives dev; 'answer' = the passage judged relevant", paper=paper["miracl"], licence="CC-BY-SA-4.0", note="As miracl_eu, Indian languages.")
    save("chats_eu", ["en", "de", "fr", "es", "it", "pt", "nl"], "data/refusal/ordinary.jsonl: hf:allenai/WildChat-4.8M, hf:lmarena-ai/arena-human-preference-140k", paper="arXiv 2405.01470, 2403.04132",
         licence="ODC-BY, CC-BY-4.0", note="Real messages with the chat model's real answer. The other answers were given to another message in the same language.")
