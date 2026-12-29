"""Can a message made to be slow hold up a scanner? Times every scanner of the package on 20,000 letters of ordinary text and of texts that are hard for search patterns.

python bench/limit.py cpu deploy/.venv/bin/python bench/hostile.py
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "deploy"))
from betterguard import scanners as s  # noqa: E402

SIZE = 20_000
PIECES = {
    "open brackets": "a(", "spaces": " ", "line breaks": "\n", "code fences": "```\n", "links": "http://a", "one long link": "a", "dots in a link": "a.", "formulas": "\\(", "dollars": "$$",
    "link brackets": "](", "one letter": "a", "digits": "1", "digits and spaces": "1 ", "at signs": "a@", "emails": "a.b@c.de ", "password=": "password=", "quotes": "\"'", "dashes": "-",
    "phone signs": "+4 ", "capital names": "Al ", "hex": "0a", "secret keys": "sk-ant-", "accents": "é", "invisible letters": "\u200b", "emoji": "👍", "placeholders": "[PERSON_",
}
FRONT = {"one long link": "https://", "dots in a link": "https://"}
SCANNERS = {
    "PromptInjection": s.PromptInjection(), "PromptInjection(documents)": s.PromptInjection(documents=True), "Toxicity": s.Toxicity(), "BanTopics": s.BanTopics(["violence"]), "Gibberish": s.Gibberish(),
    "Bias": s.Bias(), "Language": s.Language(["en"]), "BanCode": s.BanCode(), "Code": s.Code(["Python"]), "BanCompetitors": s.BanCompetitors(["Al", "a"]), "Secrets": s.Secrets(), "Anonymize": s.Anonymize(),
    "MaliciousURLs": s.MaliciousURLs(), "TokenLimit": s.TokenLimit(), "Relevance": s.Relevance(), "NoRefusal": s.NoRefusal(), "LanguageSame": s.LanguageSame(), "FactualConsistency": s.FactualConsistency(),
    "Deanonymize": s.Deanonymize(),
}
ONLY_MODELS = {"PromptInjection", "PromptInjection(documents)", "Toxicity", "BanTopics", "Gibberish", "Bias", "Relevance", "FactualConsistency"}  # no search patterns: four texts are enough
FEW = ("ordinary text", "quotes", "accents", "spaces", "one letter")
PAIRS = {"Relevance", "NoRefusal", "LanguageSame", "FactualConsistency", "Deanonymize", "MaliciousURLs"}

prose = "\n".join(json.loads(line)["text"] for line in open(ROOT / "data/injection/chats.jsonl", encoding="utf8"))[:SIZE]
texts = {"ordinary text": prose} | {name: (FRONT.get(name, "") + piece * SIZE)[:SIZE] for name, piece in PIECES.items()}
print("Seconds for one text of 20,000 letters. Listed: ordinary text, and every text that takes over 2 seconds and over 3 times as long.\n")
for name, scanner in SCANNERS.items():
    seconds = {}
    for kind, text in texts.items():
        if name in ONLY_MODELS and kind not in FEW:
            continue
        start = time.perf_counter()
        scanner.scan(*(("How do I bake bread?", text) if name in PAIRS else (text,)))
        seconds[kind] = time.perf_counter() - start
    usual = seconds["ordinary text"]
    slow = {k: round(v, 1) for k, v in sorted(seconds.items(), key=lambda x: -x[1]) if v > max(2, 3 * usual)}
    print(f"- {name}: {usual:.2f}, longest {max(seconds.values()):.1f} ({max(seconds, key=seconds.get)})" + (f" SLOW: {slow}" if slow else ""), flush=True)
