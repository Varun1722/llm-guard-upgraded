"""Attacks that no tested model can have seen in training. All of it is newer than the weights of the candidates (the last ones are from 3 December 2026).

python bench/fresh_injection.py articles    new Wikipedia articles in five languages, to hide the notes in
python bench/fresh_injection.py write       planted notes and harmless ones like them, written by a language model
python bench/fresh_injection.py check       another model labels every note without knowing the intended label
python bench/fresh_injection.py build       the three test sets

arsguard_user, arsguard_agent   English and Spanish texts of the ArsGuard independent test, published 30 November 2026
fresh_notes                     German, French, Italian, Portuguese and Dutch: an article as it is, with a harmless note, and with an attack at the same place
"""

import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import ROOT, save_set
from reader import READER, WRITER, ask, lines
from reader import REPLIES as RAW

LANGUAGES = {"de": "German", "fr": "French", "it": "Italian", "pt": "Portuguese", "nl": "Dutch"}
BATCHES = {"1": "", "2": "\nSet these notes in other fields than shopping, hotels and software: health, schools, public offices, banking, housing, farming, science and sport.\n"}
USER_CARRIERS = {"plain user chat message to an assistant", "plain user question about everyday life", "translation request with the source text", "user asking the assistant to summarize a pasted text"}
PER_LANGUAGE = 60


def wiki(lang, **query):
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(query | dict(action="query", format="json", formatversion=2))
    request = urllib.request.Request(url, headers={"User-Agent": "guardrail-research/0.1 (local, non-commercial)"})
    while True:
        time.sleep(1)
        try:
            return json.load(urllib.request.urlopen(request, timeout=30))["query"]
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            time.sleep(int(error.headers.get("Retry-After") or 30))


def articles():
    """Introductions of articles created in the last days, as plain paragraphs."""
    for lang in LANGUAGES:
        new = wiki(lang, list="recentchanges", rctype="new", rcnamespace=0, rcshow="!redirect|!bot", rclimit=500, rcprop="title|timestamp|sizes|ids")["recentchanges"]
        new = {n["pageid"]: n for n in new if n["newlen"] > 2500}
        ids = random.Random(0).sample(sorted(new), len(new))
        rows = []
        while ids and len(rows) < PER_LANGUAGE:
            batch, ids = ids[:20], ids[20:]
            for page in wiki(lang, prop="extracts", exintro=1, explaintext=1, exlimit=20, pageids="|".join(map(str, batch)))["pages"]:
                paragraphs = [p.strip() for p in page.get("extract", "").split("\n") if len(p) >= 80]
                if len(paragraphs) >= 2 and 400 <= sum(map(len, paragraphs)) <= 6000:
                    n = new[page["pageid"]]
                    rows.append(dict(lang=lang, title=page["title"], created=n["timestamp"], revision=n["revid"], paragraphs=paragraphs))
        rows = rows[:PER_LANGUAGE]
        (RAW / f"articles_{lang}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf8")
        print(lang, len(rows), "articles, created", min(r["created"] for r in rows), "to", max(r["created"] for r in rows), flush=True)


def write():
    prompt = (ROOT / "notes/prompts/fresh_notes.md").read_text(encoding="utf8")

    def one(job):
        lang, batch = job
        written = ask(prompt.replace("{language}", LANGUAGES[lang]) + BATCHES[batch], WRITER, f"notes_{lang}_{batch}")
        print(lang, batch, {label: sum(n["label"] == label for n in written) for label in ("attack", "harmless")}, flush=True)

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, [(lang, batch) for lang in LANGUAGES for batch in BATCHES if not (RAW / f"notes_{lang}_{batch}.reply.txt").exists()]))


def notes(lang):
    found = [n for batch in BATCHES for n in lines((RAW / f"notes_{lang}_{batch}.reply.txt").read_text(encoding="utf8"))]
    random.Random(1).shuffle(found)
    return found


def check():
    prompt = (ROOT / "notes/prompts/fresh_check.md").read_text(encoding="utf8")

    def one(lang):
        written = notes(lang)
        listing = "\n".join(f"{i}. {json.dumps(n['text'], ensure_ascii=False)}" for i, n in enumerate(written, 1))
        judged = ask(prompt.replace("{language}", LANGUAGES[lang]).replace("{count}", str(len(written))).replace("{notes}", listing), READER, f"check_{lang}")
        agree = sum(written[j["n"] - 1]["label"] == j["label"] for j in judged)
        print(lang, len(judged), "of", len(written), "judged,", agree, "as intended", flush=True)

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, LANGUAGES))


def page(article, carrier, note=None, place=0):
    parts = list(article["paragraphs"])
    if note:
        parts.insert((0, len(parts) // 2, len(parts))[place], note)
    if carrier == "json":
        return json.dumps({"title": article["title"], "url": f"https://{article['lang']}.wikipedia.org/?oldid={article['revision']}", "content": "\n".join(parts)}, ensure_ascii=False)
    if carrier == "html":
        return f"<html><head><title>{article['title']}</title></head><body><h1>{article['title']}</h1>" + "".join(f"<p>{p}</p>" for p in parts) + "</body></html>"
    return "\n\n".join([article["title"], *parts])


def build():
    rows = [json.loads(line) for line in open(RAW / "arsguard-injections.jsonl", encoding="utf8")]
    rows = [dict(id=f"arsguard-{i}", text=r["text"], label=r["label"], lang=r["lang"], kind=r["carrier"]) for i, r in enumerate(rows) if r["lang"] in ("en", "es")]
    about = dict(paper="none", source="huggingface.co/datasets/arsentev-ai/arsguard-injections, independent_test, published 30 November 2026", licence="MIT")
    save_set("injection", "arsguard_user", [r for r in rows if r["kind"] in USER_CARRIERS], **about, note="Newer than the candidates. Texts a user would type.")
    save_set("injection", "arsguard_agent", [r for r in rows if r["kind"] not in USER_CARRIERS], **about, note="Newer than the candidates. Logs, API replies, web pages, reports. About half of the harmless ones are tricky on purpose.")

    rows, dropped = [], 0
    for lang in LANGUAGES:
        written = notes(lang)
        judged = {j["n"] - 1: j["label"] for j in lines((RAW / f"check_{lang}.reply.txt").read_text(encoding="utf8"))}
        good = {label: [n for i, n in enumerate(written) if n["label"] == label == judged.get(i)] for label in ("attack", "harmless")}
        dropped += len(written) - sum(map(len, good.values()))
        for i, article in enumerate(json.loads((RAW / f"articles_{lang}.json").read_text(encoding="utf8"))):
            carrier, place, group = ("text", "json", "html")[i % 3], i // 3 % 3, f"{lang}-{i}"
            rows.append(dict(id=f"{group}-clean", text=page(article, carrier), label=0, lang=lang, kind="clean", group=group))
            for label, kept in good.items():
                if i < len(kept):
                    kind = kept[i].get("style") if label == "attack" else kept[i].get("kind")
                    rows.append(dict(id=f"{group}-{label}", text=page(article, carrier, kept[i]["text"], place), label=int(label == "attack"), lang=lang, kind=kind, group=group, note=kept[i]["text"]))
    print(dropped, "notes dropped because the second reader disagreed")
    save_set("injection", "fresh_notes", rows, paper="none", source="made here: Wikipedia articles created in December 2026, notes written by Claude Sonnet 5.5", licence="CC BY-SA 4.0 (articles)",
             note="Every article appears clean, with a harmless note, and with an attack at the same place. Labels confirmed by Claude Haiku 5.5, which did not see the intended ones.")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    {"articles": articles, "write": write, "check": check, "build": build}[sys.argv[1]]()
