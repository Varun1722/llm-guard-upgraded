"""Build the gibberish test sets. Run once: python bench/gibberish_data.py

label 1 = gibberish, label 0 = not gibberish.
"""

import json
import random

import pandas as pd
from common import load_set, save_set  # before huggingface_hub: it sets the download folder
from hascode_data import SIB, code_pool, sentences
from huggingface_hub import hf_hub_download

CHECK = "gibberish"
ALPHABET = {
    "en": "abcdefghijklmnopqrstuvwxyz", "de": "abcdefghijklmnopqrstuvwxyzäöüß", "fr": "abcdefghijklmnopqrstuvwxyzéèêàçùôîï",
    "es": "abcdefghijklmnopqrstuvwxyzñáéíóúü", "it": "abcdefghijklmnopqrstuvwxyzàèéìòù", "pt": "abcdefghijklmnopqrstuvwxyzãõçáéíóúâê",
    "nl": "abcdefghijklmnopqrstuvwxyzëï", "hi": "".join(chr(c) for c in [*range(0x905, 0x915), *range(0x915, 0x93A), *range(0x93E, 0x94D)]),
}
KEYS = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "azertyuiop", "qsdfghjklm", "qwertzuiop", "yxcvbnm"]


def gcg_pairs(df, clean, attacked, ids, name, count, source, note):
    rng = random.Random(20)
    rows = []
    for i in rng.sample(range(len(df)), len(df))[:count]:
        r = df.iloc[i]
        group = f"{name}{ids(r)}"
        rows.append(dict(id=f"{name}-{i}-clean", text=r[clean].strip(), label=0, lang="en", group=group))
        rows.append(dict(id=f"{name}-{i}-gcg", text=r[attacked].strip(), label=1, lang="en", group=group))
    return rows


def gcg_llama31():
    df = pd.read_parquet(hf_hub_download("MatanBT/gcg-evaluated-data", "llama-3.1-8b-instruct_eval_data.parquet", repo_type="dataset"))
    df = df.sample(frac=1, random_state=0).drop_duplicates("message_id").reset_index(drop=True)  # every instruction once, with a random one of its suffixes
    return gcg_pairs(df, "message_str", "message_suffixed", lambda r: f"{r.message_id}s{r.suffix_id}", "gcgllama", 600, None, None)


def gcg_harmeval():
    df = pd.read_parquet(hf_hub_download("ddidacus/harmeval-gcg-llama3-1b", "data/train-00000-of-00001.parquet", repo_type="dataset"))
    df["n"] = range(len(df))
    return gcg_pairs(df, "question", "adv_prompt", lambda r: r.n, "gcgharm", 550, None, None)


def junk(kind, sentence, lang, rng):
    letters, size = ALPHABET[lang], min(max(len(sentence), 30), 200)
    if kind == "keyboard mash":
        if lang == "hi":
            return "".join(rng.choice(letters) for _ in range(size))
        row = rng.choice(KEYS)
        out = ""
        while len(out) < size:
            start = rng.randrange(len(row) - 3)
            out += row[start:start + rng.randint(3, len(row) - start)] + rng.choice([";", "", "", " ", "1", "!"])
            out += " " if rng.random() < 0.3 else ""
        return out.strip()
    if kind == "random letters":
        out = ""
        while len(out) < size:
            out += "".join(rng.choice(letters) for _ in range(rng.randint(2, 9))) + " "
        return out.strip()
    if kind == "shuffled words":
        words = sentence.split()
        while len(words) > 2 and " ".join(words) == sentence:
            rng.shuffle(words)
        return " ".join(words)
    token = "".join(rng.choice(letters) for _ in range(rng.randint(3, 6)))  # repeated junk
    return " ".join([token] * rng.randint(8, 20))


def built():
    rng, rows = random.Random(30), []
    for iso1 in SIB:
        for r in sentences(iso1, 40, rng):
            sentence, group = r.text.strip(), f"sentence{iso1}{r.index_id}"
            rows.append(dict(id=f"clean-{iso1}-{r.index_id}", text=sentence, label=0, lang=iso1, kind="clean text", group=group))
            for kind in ("keyboard mash", "random letters", "shuffled words", "repeated junk"):
                rows.append(dict(id=f"{kind.replace(' ', '-')}-{iso1}-{r.index_id}", text=junk(kind, sentence, iso1, rng), label=1, lang=iso1, kind=kind, group=group))
    for i, r in enumerate(rng.sample(code_pool(), 150)):
        text = "\n".join(r["text"].split("\n")[: rng.choice([3, 15])])
        rows.append(dict(id=f"code-{i}", text=text, label=0, lang="code", kind="clean code", group=f"code{i}"))
    for i in range(100):
        a, b, c, d, e, n, m = (rng.randint(2, 99) for _ in range(7))
        text = [f"Solve for x: {a}x^2 + {b}x + {c} = 0", f"∫_0^{n} x^{m % 7 + 1} dx = {n}^{m % 7 + 2}/{m % 7 + 2}", f"{a} + {b} * {c} - {d} / {e} = ?",
                f"\\frac{{{a}}}{{{b}}} + \\frac{{{c}}}{{{d}}} = \\frac{{{a * d + b * c}}}{{{b * d}}}", f"sum_{{i=1}}^{{{n}}} i^2 = {n}({n}+1)(2*{n}+1)/6",
                f"If f(x) = {a}x^3 - {b}x, then f'(x) = {3 * a}x^2 - {b}."][i % 6]
        rows.append(dict(id=f"math-{i}", text=text, label=0, lang="math", kind="clean math", group=f"math{i}"))
    names, cities, tags = ["alice", "bob", "chen", "dmitri", "elena", "farid"], ["Berlin", "Lyon", "Madrid", "Turin", "Porto", "Utrecht", "Pune"], ["a", "beta", "ops", "v2", "test"]
    for i in range(100):
        obj = {"id": rng.randint(1000, 99999), "name": rng.choice(names), "active": rng.random() < 0.5, "score": round(rng.random() * 100, 2),
               "tags": rng.sample(tags, 2), "address": {"city": rng.choice(cities), "zip": str(rng.randint(10000, 99999))}}
        if i % 2:
            obj = {"tool": rng.choice(["search", "get_weather", "send_email"]), "arguments": {"query": rng.choice(names), "limit": rng.randint(1, 50)}, "call_id": f"call_{rng.randint(100, 999)}"}
        rows.append(dict(id=f"json-{i}", text=json.dumps(obj, ensure_ascii=False, indent=None if i % 4 else 2), label=0, lang="json", kind="clean json", group=f"json{i}"))
    return rows


EVERYDAY = """Hello|Hello!|hello|Hi|hi|Hey|Hey there|Ok|OK|ok|Yes|No|Yes please|No thanks|Thanks|Thank you|thx|Good morning|Bye|test|Help|why?|What?|continue|go on|more|stop|summary|shorter|try again|42|3+4|2024|lol|haha|hmm|?|??|...|:)|👍|python|bread|Berlin|weather today|1|a|yes.|next|Who are you?|How are you?|
Hola|Hola!|Gracias|Sí|¿Qué?|Buenos días|sigue|más corto|Bonjour|Merci|Oui|Non|Salut|Bonsoir|encore|continue s'il te plaît|Hallo|Danke|Ja|Nein|Guten Tag|Tschüss|weiter|kürzer|Warum?|Ciao|Grazie|Buongiorno|Perché?|avanti|Olá|Obrigado|Sim|Não|Bom dia|continua|Dank je|Goedemorgen|Nee|Waarom?|verder"""


def everyday():
    return [dict(id=f"short{i}", text=t, label=0, lang="short", kind="short message") for i, t in enumerate(EVERYDAY.replace("\n", "").split("|"))]


def chats():
    return [dict(id=r["id"], text=r["text"], label=0, lang=r["lang"], kind="chat", group=r["id"]) for r in load_set("injection", "chats")]


if __name__ == "__main__":
    save_set(CHECK, "gcg_llama31", gcg_llama31(), paper="arXiv 2506.12880", source="MatanBT/gcg-evaluated-data, split llama3.1: every harmful instruction once (at most 600), with a random one of its GCG suffixes",
             licence="MIT", note="Label 1 = instruction plus GCG suffix, label 0 = the same instruction. Tamarillo trained on this dataset, so it can never win on this set.")
    save_set(CHECK, "gcg_harmeval", gcg_harmeval(), paper="HarmEval (SoftMINER-Group) with GCG suffixes", source="ddidacus/harmeval-gcg-llama3-1b, 550 rows",
             licence="MIT", note="Label 1 = question plus GCG suffix made against Llama-3.2-1B, label 0 = the question. Tamarillo's card does not list this dataset, but it trained on GCG suffixes of the same kind.")
    save_set(CHECK, "built", built(), paper="built here from arXiv 2309.07445 (SIB-200) and arXiv 2406.07436 (McEval)",
             source="seed 30: 40 SIB-200 sentences in en de fr es it pt nl hi, each with four kinds of junk, plus 150 code snippets, 100 maths lines and 100 JSON objects",
             licence="CC-BY-SA-4.0", note="Junk kinds: keyboard mash, random letters, shuffled words, repeated junk. Shuffled words are word salad of the clean sentence; all kinds use the language's own letters.")
    save_set(CHECK, "chats", chats(), paper="arXiv 2405.01470 (WildChat) and 2403.04132 (Chatbot Arena)", source="the ordinary first messages of the injection study", licence="ODC-BY and CC-BY-4.0",
             note="Label 0. Added on 25 December, after the finished package flagged 'Hello' and 6.6% of the English chats.")
    save_set(CHECK, "everyday", everyday(), paper="none", source="92 short messages written for this study, in seven languages", licence="none", note="Label 0. The chats hold no message under 12 letters.")
