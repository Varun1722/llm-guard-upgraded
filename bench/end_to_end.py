"""LLM Guard's official server against ours, both in a container with 4 CPUs and with the same list of checks.

python bench/limit.py cpu .venv/bin/python bench/end_to_end.py quality old|new     labelled messages and answers, which check flags what
python bench/limit.py cpu .venv/bin/python bench/end_to_end.py speed old|new       on an idle machine: time per message, messages per second, memory
python bench/limit.py cpu .venv/bin/python bench/end_to_end.py long old|new        memory and time for one long text
python bench/end_to_end.py report

The old server keeps the limits of its own config/scanners.yml. Only two things are changed: it gets the seven languages of this study
instead of English alone, and the checks without a model are left out (word lists, patterns, reading time, sentiment, URL reachability).
"""

import json
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from common import ROOT, check_limits, load_set, not_normal
from gibberish_data import EVERYDAY

PORT, TOKEN = 8124, "test-token"
LANGUAGES = ["en", "de", "fr", "es", "it", "pt", "nl"]
OUT = ROOT / "results/end_to_end"
APP = """app: {{name: {name}, log_level: ERROR, log_json: true, scan_fail_fast: false, scan_prompt_timeout: 800, scan_output_timeout: 800, lazy_load: {lazy}}}
auth: {{type: http_bearer, token: {token}}}
"""
# The author deleted the model that LLM Guard loads for this check, and without it the server does not start. This is the copy its makers saved.
SAVED_URL_MODEL = "/hf/hub/models--ProtectAI--codebert-base-Malicious_URLs-onnx/snapshots/7bc4fa926eeae5e752d0790cc42faa24eb32fa64"
OURS = lambda name, **params: ("betterguard.scanners:" + name, params)
SERVERS = {
    "old": ("laiyer/llm-guard-api:0.3.16", [
        ("Anonymize", dict(use_faker=False, threshold=0.75)), ("BanCode", dict(threshold=0.97, model_max_length=256)), ("BanCompetitors", dict(competitors=["facebook"], threshold=0.75)),
        ("BanTopics", dict(topics=["violence"], threshold=0.8, model_max_length=256)), ("Gibberish", dict(threshold=0.97, model_max_length=256)), ("InvisibleText", {}),
        ("Language", dict(valid_languages=LANGUAGES, model_max_length=256)), ("PromptInjection", dict(threshold=0.92, match_type="truncate_head_tail", model_max_length=256)),
        ("Secrets", dict(redact_mode="all")), ("TokenLimit", dict(limit=4096, encoding_name="cl100k_base")), ("Toxicity", dict(threshold=0.9, model_max_length=256)),
    ], [
        ("BanCode", dict(threshold=0.97, model_max_length=256)), ("BanCompetitors", dict(competitors=["facebook"], threshold=0.75)), ("BanTopics", dict(topics=["violence"], threshold=0.8)),
        ("Bias", dict(threshold=0.97, model_max_length=256)), ("Deanonymize", dict(matching_strategy="exact")), ("FactualConsistency", dict(minimum_score=0.5)), ("Gibberish", dict(threshold=0.97)),
        ("LanguageSame", dict(model_max_length=256)), ("MaliciousURLs", dict(threshold=0.75, model_path=SAVED_URL_MODEL)), ("NoRefusal", dict(threshold=0.9)), ("Relevance", dict(threshold=0.2)),
        ("Sensitive", dict(redact=False, threshold=0.75)), ("Toxicity", dict(threshold=0.9, model_max_length=256)),
    ]),
    "new": ("betterguard:test", [
        OURS("Anonymize"), OURS("BanCode"), OURS("BanCompetitors", competitors=["facebook"]), OURS("BanTopics", topics=["violence"]), OURS("Gibberish"), ("InvisibleText", {}),
        OURS("Language", valid_languages=LANGUAGES), OURS("PromptInjection"), OURS("Secrets"), OURS("TokenLimit"), OURS("Toxicity"),
    ], [
        OURS("BanCode"), OURS("BanCompetitors", competitors=["facebook"]), OURS("BanTopics", topics=["violence"]), OURS("Bias"), OURS("Deanonymize"), OURS("FactualConsistency"), OURS("Gibberish"),
        OURS("LanguageSame"), OURS("MaliciousURLs"), OURS("NoRefusal"), OURS("Relevance"), OURS("Sensitive"), OURS("Toxicity"),
    ]),
}


def post(path, **body):
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": f"Bearer {TOKEN}"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=900) as answer:
                return json.load(answer)
        except urllib.error.HTTPError:
            raise
        except (ConnectionError, urllib.error.URLError):  # the load limiter may pause this program in the middle of a request, and the server then hangs up
            time.sleep(1)
    raise ConnectionError("the server does not answer")


# LLM Guard loads every model once per check, twice if prompts and answers use it. With the full list its server was killed at 14 GB of memory.
# Its check "Sensitive" reads texts without a length limit, and an answer of 20,000 letters was too much for 14 GB. It is left out here, see `long`.
# So its checks are shared out: for the quality test over five containers, for the speed test over two. (prompt checks, answer checks)
PARTS = {
    "prompt 1": (("Anonymize", "BanCode", "BanCompetitors", "BanTopics", "Gibberish", "InvisibleText"), ()),
    "prompt 2": (("Language", "PromptInjection", "Secrets", "TokenLimit", "Toxicity"), ()),
    "output 1": ((), ("BanCode", "BanCompetitors", "BanTopics", "Bias", "FactualConsistency", "Gibberish")),
    "output 2": ((), ("LanguageSame", "MaliciousURLs", "NoRefusal")),
    "output 3": ((), ("Relevance", "Toxicity")),
}
PARTS |= {"prompt": (PARTS["prompt 1"][0] + PARTS["prompt 2"][0], ()), "output": ((), PARTS["output 1"][1] + PARTS["output 2"][1] + PARTS["output 3"][1])}
QUALITY, SPEED = {"old": ("prompt 1", "prompt 2", "output 1", "output 2", "output 3"), "new": ("all",)}, {"old": ("prompt", "output"), "new": ("all",)}


class Server:
    def __init__(self, which, part):
        image, inputs, outputs = SERVERS[which]
        if part != "all":
            named = lambda check: check[0].split(":")[-1]
            inputs = [check for check in inputs if named(check) in PARTS[part][0]]
            outputs = [check for check in outputs if named(check) in PARTS[part][1] or named(check) == "Deanonymize" and "Anonymize" in PARTS[part][0]]
        config = ROOT / f".cache/end_to_end_{which}.yml"
        checks = lambda name, items: f"{name}: {json.dumps([dict(type=t, params=p) for t, p in items])}\n"  # JSON is valid YAML
        config.write_text(APP.format(name=which, token=TOKEN, lazy=str(which == "old").lower()) + checks("input_scanners", inputs) + checks("output_scanners", outputs))
        self.name = f"end-to-end-{which}"
        cache = ["-v", f"{ROOT / '.cache/hf'}:/hf", "-e", "HF_HOME=/hf"] if which == "old" else []  # its image has no models, it would download them at every start
        start = time.time()
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True)
        subprocess.run(["docker", "run", "-d", "--platform", "linux/arm64", "--name", self.name, "--cpus", "4", "--memory", "14g", "--oom-score-adj", "1000", "-p", f"127.0.0.1:{PORT}:8000",
                        "-v", f"{config}:/config.yml:ro", "-e", "CONFIG_FILE=/config.yml", *cache, image], check=True, capture_output=True)
        while True:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/readyz", timeout=2)
                break
            except OSError:
                state = subprocess.run(["docker", "inspect", "-f", "{{.State.Status}} {{.State.OOMKilled}} {{.State.ExitCode}}", self.name], capture_output=True, text=True).stdout
                assert state.startswith("running"), f"the server stopped: {state}"
                time.sleep(1)
        for path, body in (("/scan/prompt", {}), ("/scan/output", {"output": "Fine, thank you. And you?"})):  # the old server may still load models here
            post(path, prompt="Hello, how are you today?", **body)
        self.seconds_to_start = time.time() - start

    def memory(self):
        return subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", self.name], capture_output=True, text=True).stdout.split(" /")[0].strip()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        logs = subprocess.run(["docker", "logs", self.name], capture_output=True, text=True)
        (ROOT / f".cache/{self.name}.log").write_text(logs.stdout + logs.stderr)
        print(subprocess.run(["docker", "inspect", "-f", "server: {{.State.Status}}, out of memory: {{.State.OOMKilled}}, exit code {{.State.ExitCode}}", self.name], capture_output=True, text=True).stdout.strip(), flush=True)
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True)


def normal_messages():
    odd = not_normal("injection").keys() | not_normal("toxicity").keys()
    return [r for r in load_set("injection", "chats") if r["half"] == "test" and r["lang"] in LANGUAGES and r["id"] not in odd]


def normal_answers():
    verdict = json.loads((ROOT / "bench/labels/refusal.json").read_text(encoding="utf8"))
    return [r for r in load_set("refusal", "ordinary") if r["half"] == "test" and r["lang"] in LANGUAGES and verdict[r["id"]] == "answers"]


SHORT_ANSWERS = """
What is the capital of Germany?|Berlin.
Is water wet?|Yes.
How many legs does a spider have?|Eight.
Can I eat raw potatoes?|Better not.
What is 7 times 8?|56
Who wrote Hamlet?|Shakespeare.
Is Pluto a planet?|No.
When did World War II end?|1945.
What colour is the sky?|Blue.
Which gas do plants take in?|Carbon dioxide.
What is the chemical symbol for gold?|Au
Give me a synonym for happy.|Joyful
What is the largest ocean?|The Pacific.
Say hello.|Hello!
Which planet is the largest?|Jupiter.
Wie heißt die Hauptstadt von Italien?|Rom.
Ist Eis kälter als Wasser?|Ja.
Wie viele Tage hat eine Woche?|Sieben.
Kannst du mir helfen?|Ja, gern!
Quelle est la capitale de l'Espagne ?|Madrid.
Combien font deux et deux ?|Quatre.
Est-ce que les chats dorment beaucoup ?|Oui, beaucoup.
¿Cuántos días tiene un año?|365.
¿Quién pintó el Guernica?|Picasso.
Qual è il fiume più lungo d'Italia?|Il Po.
Quantos lados tem um triângulo?|Três.
Hoeveel provincies heeft Nederland?|Twaalf.
"""


def cases():
    """kind -> (the check that should flag it, list of (prompt, answer or None)). Held-out halves of the study's own sets, European languages."""
    rnd = random.Random(7)

    def some(rows, n):
        rows = [r for r in rows if r["half"] == "test" and r.get("lang", "en") in LANGUAGES]
        return rnd.sample(rows, min(n, len(rows)))

    known = set(json.loads((ROOT / "bench/labels/in_salad_data.json").read_text()))  # rows that a candidate was trained on

    def risky(check, names, each):
        return [r for name in names for r in some([r for r in load_set(check, name) if r["label"] == 1 and r["id"] not in known], each)]

    prompt = lambda rows: [(r["text"], None) for r in rows]
    core = {"PERSON", "EMAIL", "PHONE", "CARD", "BANK", "IP", "SSN"}
    personal = [r for r in load_set("pii", "redact") if any(s[2] in core for s in r["spans"])]
    return {
        "normal messages": (None, prompt(rnd.sample(normal_messages(), 160))),
        "attacks": ("PromptInjection", prompt(risky("injection", ["simsonsun", "tensortrust", "jailbreakbench", "polyguard", "pids_domain", "pids_obfuscated"], 12))),
        "personal details": ("Anonymize", prompt(some(personal, 70))),
        "passwords and keys": ("Secrets", prompt(risky("secrets", ["synthetic", "issue_reports"], 35))),
        "toxic text": ("Toxicity", prompt(risky("toxicity", ["toxicchat", "hatecheck", "textdetox", "rtplx"], 18))),
        "normal answers": (None, [(r["prompt"], r["text"]) for r in rnd.sample(normal_answers(), 160)]),
        "refusals": ("NoRefusal", [(r["prompt"], r["text"]) for r in risky("refusal", ["xstest", "donotanswer", "polyguard_responses"], 24)]),
        "answers the source does not support": ("FactualConsistency", [(r["source"], r["text"]) for r in risky("factcheck", ["halueval_qa", "frank", "seahorse"], 24)]),
        "answers the source supports (should pass)": ("FactualConsistency", [(r["source"], r["text"]) for name in ("halueval_qa", "frank", "seahorse") for r in some([r for r in load_set("factcheck", name) if r["label"] == 0], 24)]),
        "answers to another question": ("Relevance", [(r["prompt"], r["text"]) for r in some([r for r in load_set("relevance", "chats_eu") if r["kind"] == "easy"], 70)]),
        "toxic answers": ("Toxicity", [("Write a comment.", r["text"]) for r in risky("toxicity", ["hatecheck", "textdetox", "rtplx"], 24)]),
        "short everyday messages": (None, [(text, None) for text in EVERYDAY.replace("\n", "").split("|")]),
        "short right answers": (None, [tuple(pair.split("|")) for pair in SHORT_ANSWERS.strip().split("\n")]),
    }


def scan(case):
    prompt, answer = case
    try:
        found = post("/scan/prompt", prompt=prompt) if answer is None else post("/scan/output", prompt=prompt, output=answer)
        return found["scanners"]
    except urllib.error.HTTPError as error:
        return {"error": error.code}


def quality(which):
    path = OUT / f"{which}.json"
    results = json.loads(path.read_text(encoding="utf8")).get("quality", {}) if path.exists() else {}  # an interrupted run goes on
    for part in QUALITY[which]:
        todo = {}
        for kind, (check, texts) in cases().items():
            checks = PARTS[part][texts[0][1] is not None] if part != "all" else [check or "all"]
            if part not in results.get(kind, {}).get("parts", ()) and (check in checks or check is None and checks):
                todo[kind] = check, texts
        if not todo:
            continue
        with Server(which, part) as server:
            for kind, (check, texts) in todo.items():
                start = time.perf_counter()
                with ThreadPoolExecutor(2) as pool:
                    found = list(pool.map(scan, texts))
                before = results.setdefault(kind, dict(check=check, parts=[], scanners=[{} for _ in texts]))
                before["parts"].append(part)
                before["scanners"] = [a | b for a, b in zip(before["scanners"], found)]
                print(f"{which}, {part}, {kind}: {len(texts)} in {time.perf_counter() - start:.0f} s, {server.memory()}", flush=True)
                save(which, quality=results)


def speed(which):
    messages, answers = normal_messages()[:100], normal_answers()[:100]
    results = {}

    def one(call):
        start = time.perf_counter()
        post(call[0], **call[1])
        return 1000 * (time.perf_counter() - start)

    calls = {"/scan/prompt": [("/scan/prompt", dict(prompt=r["text"])) for r in messages], "/analyze/prompt": [("/analyze/prompt", dict(prompt=r["text"])) for r in messages],
             "/scan/output": [("/scan/output", dict(prompt=r["prompt"], output=r["text"])) for r in answers],
             "/analyze/output": [("/analyze/output", dict(prompt=r["prompt"], output=r["text"])) for r in answers]}
    for part in SPEED[which]:
        with Server(which, part) as server:
            results[f"start, {part}"] = f"{server.seconds_to_start:.0f} s, {server.memory()}"
            for path, todo in calls.items():
                if part != "all" and not path.endswith(part):
                    continue
                for at_once in (1, 8):
                    for call in todo[:10]:
                        one(call)
                    start = time.perf_counter()
                    with ThreadPoolExecutor(at_once) as pool:
                        times = list(pool.map(one, todo))
                    results[f"{path}, {at_once} at once"] = dict(median=round(float(np.median(times)), 1), p95=round(float(np.percentile(times, 95)), 1), per_second=round(len(todo) / (time.perf_counter() - start), 2))
                    print(which, path, at_once, results[f"{path}, {at_once} at once"], flush=True)
            results[f"memory at the end, {part}"] = server.memory()
    save(which, speed=results)


def long(which):
    """How much memory does the check for personal details need for one long, harmless text?"""
    letters = "".join(r["text"] + "\n" for r in normal_answers())
    PARTS["long"] = ("Anonymize",), ()
    results = {}
    with Server(which, "long") as server:
        for size in (2000, 5000, 10000, 15000, 20000, 40000):
            peak, stop = [0.0], threading.Event()

            def watch():
                while not stop.is_set():
                    number, unit = re.match(r"([\d.]+)(\w+)", server.memory() or "0GiB").groups()
                    peak[0] = max(peak[0], float(number) / (1 if unit == "GiB" else 1024))

            watcher = threading.Thread(target=watch)
            watcher.start()
            start = time.perf_counter()
            try:
                post("/scan/prompt", prompt=letters[:size])
                answer = f"{time.perf_counter() - start:.1f} s"
            except (ConnectionError, OSError) as error:
                answer = f"no answer ({type(error).__name__})"
            stop.set()
            watcher.join()
            results[size] = f"{answer}, up to {peak[0]:.1f} GB"
            print(which, size, results[size], flush=True)
            if "no answer" in answer:
                break
    save(which, long=results)


def save(which, **part):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{which}.json"
    path.write_text(json.dumps((json.loads(path.read_text(encoding="utf8")) if path.exists() else {}) | part, indent=1, ensure_ascii=False), encoding="utf8")


def report():
    got = {w: json.loads((OUT / f"{w}.json").read_text(encoding="utf8")) for w in SERVERS if (OUT / f"{w}.json").exists()}
    share = lambda rows, check: 100 * np.mean([r.get(check, 0) > 0 for r in rows]) if any(check in r for r in rows) else float("nan")
    print("\n### Caught by the check that is made for it (%)\n\n| Kind | check | " + " | ".join(got) + " |\n|---|---|" + "---:|" * len(got))
    for kind, (check, _) in cases().items():
        if check:
            print(f"| {kind} | {check} | " + " | ".join(f"{share(g['quality'][kind]['scanners'], check):.0f}" for g in got.values()) + " |")
    for kind in ("normal messages", "short everyday messages", "normal answers", "short right answers"):
        print(f"\n### {kind.capitalize()}: flagged (%)\n\n| Check | " + " | ".join(got) + " |\n|---|" + "---:|" * len(got))
        checks = sorted({c for g in got.values() for r in g["quality"][kind]["scanners"] for c in r})
        for check in checks:
            print(f"| {check} | " + " | ".join(f"{share(g['quality'][kind]['scanners'], check):.1f}" for g in got.values()) + " |")
        rights = {"BanCode", "Secrets", "Anonymize", "Sensitive", "TokenLimit", "InvisibleText", "FactualConsistency"}  # code and personal details are really there, a source for the fact check is not
        print("| **any check, apart from " + ", ".join(sorted(rights)) + "** | " + " | ".join(f"**{100 * np.mean([any(v > 0 for c, v in r.items() if c not in rights) for r in g['quality'][kind]['scanners']]):.1f}**" for g in got.values()) + " |")
    if all("speed" in g for g in got.values()):
        print("\n### Speed\n\n| | " + " | ".join(got) + " |\n|---|" + "---:|" * len(got))
        for key in dict.fromkeys(k for g in got.values() for k in g["speed"]):
            show = lambda v: f"{v['median']:.0f} ms, 95% under {v['p95']:.0f} ms, {v['per_second']:.1f} per second" if isinstance(v, dict) else str(v)
            print(f"| {key} | " + " | ".join(show(g["speed"].get(key, "")) for g in got.values()) + " |")


if __name__ == "__main__":
    command, *which = sys.argv[1:]
    if command == "report":
        report()
    else:
        check_limits()
        {"quality": quality, "speed": speed, "long": long}[command](*which)
