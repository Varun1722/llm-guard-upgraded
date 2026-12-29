"""Language models as readers: they write texts for a test set or judge them. They never see the score of a detector.

Every prompt and every reply is kept in data/raw/fresh_injection/, where the first ones were stored.
"""

import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from common import ROOT

REPLIES = ROOT / "data/raw/fresh_injection"
WRITER, READER = "anthropic/claude-sonnet-5-5", "anthropic/claude-haiku-5-5"


def lines(text):
    """The JSON objects in a reply, one per line."""
    found = []
    for line in text.splitlines():
        if line.strip().startswith("{"):
            try:
                found.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return found


def ask(prompt, model, name):
    path = REPLIES / f"{name}.prompt.md"
    path.write_text(prompt, encoding="utf8")
    command = ["omp", "-p", "--model", model, "--thinking", "low", "--no-tools", "--no-skills", "--no-extensions", "--no-lsp", "--no-title", "--no-context-files", "--max-cost", "3", "--max-time", "20m", f"@{path}"]
    reply = subprocess.run(command, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
    (REPLIES / f"{name}.reply.txt").write_text(reply, encoding="utf8")
    return lines(reply)


def short(text, start, end):
    return text if len(text) <= start + end else f"{text[:start]}\n[... cut ...]\n{text[-end:]}"


def judge(rows, show, kind, path, field="label", at_once=40):
    """Ask about every row that has no answer in the file `path` ({row id: answer}) yet. `show(row)` is all the reader gets to see."""
    judged = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
    todo = [r for r in rows if r["id"] not in judged]
    print(len(todo), "of", len(rows), "not judged yet", flush=True)
    prompt = (ROOT / f"notes/prompts/{kind}.md").read_text(encoding="utf8")

    def one(start):
        part = todo[start : start + at_once]
        listing = "\n".join(json.dumps(dict(n=n) | show(r), ensure_ascii=False) for n, r in enumerate(part, 1))
        found = ask(prompt.replace("{count}", str(len(part))).replace("{messages}", listing), READER, f"{kind}_{part[0]['id']}")
        return {part[f["n"] - 1]["id"]: f[field] for f in found if 0 < f.get("n", 0) <= len(part) and field in f}

    with ThreadPoolExecutor(5) as pool:
        for found in pool.map(one, range(0, len(todo), at_once)):
            judged |= found
            path.write_text(json.dumps(judged, indent=0, ensure_ascii=False), encoding="utf8")
    print(Counter(map(str, judged.values())).most_common(20), len([r for r in todo if r["id"] not in judged]), "without an answer")
