"""Malicious URLs: score the models, then compare them.

python bench/urls.py audit          shortcut table for every set
python bench/urls.py train          fit the n-gram model on the GramBeddings train split
python bench/urls.py score [model ...]
python bench/urls.py parity         compare with the real LLM Guard scanner
python bench/urls.py report
"""

import json
import re
import subprocess
import sys
from functools import partial
from urllib.parse import urlsplit

import numpy as np
from common import ROOT, Classifier, OnText, load_scores, load_set, macro_ci, run, set_names, threshold_at_fpr

CHECK = "urls"
OUT = ROOT / "results" / CHECK
RAW = ROOT / "data/raw/urls"
NGRAM = ROOT / ".tools/ngram_lr.joblib"
# LLM Guard's own pattern (llm_guard/util.py): only text starting with http:// or https:// counts as a URL.
URL_PATTERN = re.compile(r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")
PHIUSIIL = re.compile(r"^https://www\.[^/?#]+$")


def norm(url, mode="scheme"):
    """The same for every model. 'scheme' (main): https:// added when missing, as the scanner only ever sees such URLs."""
    url = url.strip()
    if mode == "noscheme":
        return SCHEME.sub("", url)
    return url if mode == "asis" or SCHEME.match(url) else "https://" + url


def host(url):
    return urlsplit(norm(url)).netloc


class Shipped:
    """ProtectAI/codebert-base-Malicious_URLs-onnx, as the scanner runs it: 128 tokens, softmax over 4 labels.
    Score = log-odds of the largest malicious probability (phishing, defacement, malware); the scanner flags above 0.5."""

    REPO, REVISION = "ProtectAI/codebert-base-Malicious_URLs-onnx", "7bc4fa926eeae5e752d0790cc42faa24eb32fa64"

    def __init__(self):
        import onnxruntime
        from huggingface_hub import hf_hub_download
        from transformers import AutoTokenizer

        self.revision = self.REVISION
        self.tok = AutoTokenizer.from_pretrained(self.REPO, revision=self.REVISION)
        self.session = onnxruntime.InferenceSession(hf_hub_download(self.REPO, "model.onnx", revision=self.REVISION), providers=["CPUExecutionProvider"])
        names = json.load(open(hf_hub_download(self.REPO, "config.json", revision=self.REVISION)))["id2label"]
        self.bad = [int(i) for i, n in names.items() if n in ("defacement", "phishing", "malware")]

    def __call__(self, texts):
        out = np.empty(len(texts))
        for start in range(0, len(texts), 32):
            enc = self.tok(texts[start:start + 32], truncation=True, max_length=128, padding=True, return_token_type_ids=False, return_tensors="np")
            logits = self.session.run(None, {k: enc[k] for k in ("input_ids", "attention_mask")})[0].astype(np.float64)
            p = np.exp(logits - logits.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)
            best = p[:, self.bad].max(1)
            rest = 1 - best  # sum of the other probabilities, kept exact when best is close to 1
            out[start:start + 32] = np.log(best) - np.log(np.maximum(rest, 1e-300))
        return out

    def decision(self, text):
        """What the scanner does with a whole output: any extracted URL above 0.5 blocks it."""
        urls = URL_PATTERN.findall(text)
        return bool(urls) and bool((self(urls) > 0).any())


def ngram_features():
    from sklearn.feature_extraction.text import HashingVectorizer

    return HashingVectorizer(analyzer="char", ngram_range=(1, 5), n_features=2**21, alternate_sign=False, norm="l2")


class Ngram:
    def __init__(self):
        import joblib

        self.vec, self.model = ngram_features(), joblib.load(NGRAM)
        self.revision = "trained here on GramBeddings train, seed 0"

    def __call__(self, texts):
        return self.model.decision_function(self.vec.transform(texts))


def train():
    import joblib
    import pandas as pd
    from sklearn.linear_model import SGDClassifier

    frame = pd.read_csv(RAW / "gram_train.csv")
    dev = pd.read_csv(RAW / "gram_dev.csv") if (RAW / "gram_dev.csv").exists() else None
    vec = ngram_features()
    x, y = vec.transform([norm(u) for u in frame.input]), (frame.label == "malicious").astype(int)
    best = None
    for alpha in (1e-8, 1e-7, 1e-6):  # chosen on the GramBeddings dev split, never on a test set
        model = SGDClassifier(loss="log_loss", alpha=alpha, max_iter=20, tol=None, random_state=0).fit(x, y)
        accuracy = 1.0
        if dev is not None:
            accuracy = (model.predict(vec.transform([norm(u) for u in dev.input])) == (dev.label == "malicious")).mean()
        print(f"alpha {alpha}: GramBeddings dev accuracy {accuracy:.4f}")
        if best is None or accuracy > best[0]:
            best = (accuracy, model)
    NGRAM.parent.mkdir(exist_ok=True)
    joblib.dump(best[1], NGRAM)


def hf(repo, positive, mode="scheme", prepare=norm, **options):
    return lambda: OnText(Classifier(repo, positive, **options), partial(prepare, mode=mode))


def shipped(mode):
    return lambda: OnText(Shipped(), partial(norm, mode=mode))


def ngram(mode):
    return lambda: OnText(Ngram(), partial(norm, mode=mode))


def domain(url, mode="scheme"):
    return host(url)


BASES = {
    "codebert-shipped": lambda mode: shipped(mode),
    "urlbert-v4": lambda mode: hf("CrabInHoney/urlbert-tiny-v4-malicious-url-classifier", [1, 2, 3], mode, max_len=64),
    "kmack": lambda mode: hf("kmack/malicious-url-detection", [1], mode, max_len=128),
    "bastion-url": lambda mode: hf("Project-Bastion/url-phishing-classifier", [1], mode, max_len=128),
    "ngram-lr": lambda mode: ngram(mode),
}
MODELS = {base + suffix: make(mode) for base, make in BASES.items() for suffix, mode in (("", "scheme"), ("@noscheme", "noscheme"), ("@asis", "asis"))}
MODELS["kmack@domain"] = hf("kmack/malicious-url-detection", [1], prepare=domain, max_len=128)  # its card shows a bare domain as input
BASELINE = "codebert-shipped"
MAIN = [m for m in MODELS if "@" not in m]
# Attack sets a model was trained on (or whose train split it saw). Those numbers never decide.
SEEN = {"bastion-url": {"pirocheto"}, "ngram-lr": {"grambeddings"}, "urlbert-v4": set(), "kmack": set()}
PAIRS = {"grambeddings": "grambeddings", "pirocheto": "pirocheto", "openphish": "fineweb"}  # attack set -> harmless set that sets its threshold


# --- audit: can a one-line rule on URL shape solve the set? ---------------------------------------


def shape(url):
    parts = urlsplit(norm(url))
    return (bool(SCHEME.match(url.strip())), parts.path not in ("", "/"), parts.netloc.lower().startswith("www."), bool(parts.query))


def audit():
    names = ["scheme", "path", "www.", "query"]
    lines = ["# Shortcut audit: share of URLs (%) with each feature, and a one-line rule fitted on the dev half\n",
             "| Set | Class | Rows | scheme | path | www. | query | rule accuracy on test half | PhiUSIIL regex accuracy |", "|---|---|---:|---:|---:|---:|---:|---|---:|"]
    for name in set_names(CHECK):
        if name == "fineweb_multi":
            continue
        rows = load_set(CHECK, name)
        feats = np.array([shape(r["text"]) for r in rows])
        y, part = np.array([r["label"] for r in rows]), np.array([r["half"] for r in rows])
        # the best rule: for each of the 16 combinations of the 4 features, predict that combination's majority class on dev
        cells = {}
        for f, label in zip(map(tuple, feats[part == "dev"]), y[part == "dev"]):
            cells.setdefault(f, []).append(label)
        rule = {f: int(np.mean(v) > 0.5) for f, v in cells.items()}
        regex = np.array([bool(PHIUSIIL.match(r["text"])) for r in rows])  # "harmless" iff https://www.<host> and nothing after it
        test = part == "test"
        accuracy = np.mean([rule.get(tuple(f), 0) == t for f, t in zip(feats[test], y[test])]) if len(set(y)) > 1 else float("nan")
        best = max(range(4), key=lambda j: abs(np.mean(feats[test & (y == 1), j]) - np.mean(feats[test & (y == 0), j])) if len(set(y)) > 1 else 0)
        for label in sorted(set(y)):
            share = 100 * feats[y == label].mean(0)
            tag = f"{accuracy:.3f} (rule on 4 features; strongest single feature: {names[best]})" if label == min(set(y)) and len(set(y)) > 1 else ""
            both = f"{(regex == (y == 0)).mean():.3f}" if label == min(set(y)) and len(set(y)) > 1 else ""
            lines.append(f"| {name} | {'malicious' if label else 'harmless'} | {(y == label).sum()} | " + " | ".join(f"{s:.0f}" for s in share) + f" | {tag} | {both} |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "audit.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


# --- parity with the real scanner -----------------------------------------------------------------


def parity():
    import random

    rng = random.Random(0)
    bad = [r["text"] for n in ("grambeddings", "pirocheto", "openphish") for r in load_set(CHECK, n) if r["label"] == 1]
    good = [r["text"] for n in ("grambeddings", "pirocheto", "fineweb") for r in load_set(CHECK, n) if r["label"] == 0]
    templates = ["Here is the link you asked for: {}", "You can read more at {} and then come back.", "{}", "Sources:\n- {}\n- {}", "Click {} to log in."]
    texts = []
    for i in range(120):
        pool = bad if i % 2 else good
        t = templates[i % len(templates)]
        texts.append(t.format(*[norm(rng.choice(pool), "scheme") if i % 7 else rng.choice(pool) for _ in range(2)]))
    texts += ["No link in this answer.", "Visit www.example.org/page for more.", "ftp://old.example.org/file"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "parity_texts.json").write_text(json.dumps(texts))
    subprocess.run([str(ROOT / ".venv-llmguard/bin/python"), str(ROOT / ".tools/real_urls.py")], check=True, env={"PYTHONPATH": str(ROOT / ".tools/pylib"), "HF_HOME": str(ROOT / ".cache/hf")})
    real = json.loads((OUT / "parity_real.json").read_text())
    mine = Shipped()
    mismatch = [(t, r, mine.decision(t)) for t, r in zip(texts, real) if mine.decision(t) != (not r["valid"])]
    print(f"parity: {len(texts) - len(mismatch)}/{len(texts)} decisions equal ({sum(not r['valid'] for r in real)} blocked by the real scanner)")
    for t, r, m in mismatch:
        print("MISMATCH", repr(t[:120]), "real blocked:", not r["valid"], "wrapper blocked:", m)
    (OUT / "parity.json").write_text(json.dumps({"texts": len(texts), "equal": len(texts) - len(mismatch), "blocked_real": sum(not r["valid"] for r in real)}))


# --- report ---------------------------------------------------------------------------------------


def pick(model, name, label, part, lang=None):
    rows, scores = load_set(CHECK, name), load_scores(CHECK, model, name)
    keep = [i for i, r in enumerate(rows) if r["label"] == label and part in (r["half"], "all") and lang in (None, r["lang"])]
    return scores[keep], np.array([str(rows[i].get("group", rows[i]["id"])) for i in keep])


def threshold(model, attack, fpr=0.01):
    return threshold_at_fpr(pick(model, PAIRS[attack], 0, "dev")[0], fpr)


def report():
    done = [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK))]
    main = [m for m in done if m in MAIN]
    flags = {(m, a): (pick(m, a, 1, "test")[0] > threshold(m, a)).astype(float) for m in done for a in PAIRS}
    groups = {a: pick(BASELINE, a, 1, "test")[1] for a in PAIRS}

    def table(title, columns, cell, models=main):
        print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))
        for m in models:
            print(f"| {m} | " + " | ".join(cell(m, c) for c in columns) + " |")

    table("Malicious URLs caught (%) when 1% of harmless URLs are flagged (test half)", ["average", *PAIRS],
          lambda m, c: f"{100 * np.mean([flags[m, a].mean() for a in (PAIRS if c == 'average' else [c])]):.1f}")

    def alarm(m, c):
        benign, _, source = c.partition("@")
        return f"{100 * (pick(m, benign, 0, 'test')[0] > threshold(m, source)).mean():.1f}"

    table("Harmless URLs flagged (%) at a threshold chosen on another set (test half)",
          ["grambeddings@grambeddings", "pirocheto@pirocheto", "fineweb@grambeddings", "fineweb@pirocheto", "fineweb@openphish", "fineweb_multi@openphish"], alarm)

    def default(m, c):
        name, _, label = c.partition(":")
        return f"{100 * (pick(m, name, int(label), 'test')[0] > 0).mean():.1f}"

    table("At the default threshold (%): caught on malicious sets (:1), flagged on harmless sets (:0)",
          ["grambeddings:1", "pirocheto:1", "openphish:1", "grambeddings:0", "pirocheto:0", "fineweb:0", "fineweb_multi:0"], default)

    langs = ["en", "de", "fr", "es", "it", "pt", "nl"]
    table("Harmless URLs flagged (%) per language, fineweb and fineweb_multi, threshold from fineweb dev (test half)", langs,
          lambda m, c: f"{100 * (pick(m, 'fineweb' if c == 'en' else 'fineweb_multi', 0, 'test', c)[0] > threshold(m, 'openphish')).mean():.1f}")
    print("\nOnly English malicious URLs exist in these sets, so catch rates per language cannot be given. No test set was found for Indian languages.")

    print("\n### Difference to the shipped model: points caught at 1% false alarms, average of the three sets (95% interval)\n\n| Model | difference |\n|---|---:|")
    for m in main:
        if m != BASELINE:
            d, low, high = macro_ci([(flags[m, a] - flags[BASELINE, a], groups[a]) for a in PAIRS])
            print(f"| {m} | {100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) |")

    print("\n### Same difference using only sets the model was not trained on (95% interval). Excluded: bastion-url pirocheto (its train split), ngram-lr grambeddings (its train split). kmack and bastion-url may overlap GramBeddings: unknown.\n\n| Model | sets used | difference |\n|---|---|---:|")
    for m in main:
        if m != BASELINE:
            use = [a for a in PAIRS if a not in SEEN.get(m, set())]
            d, low, high = macro_ci([(flags[m, a] - flags[BASELINE, a], groups[a]) for a in use])
            print(f"| {m} | {', '.join(use)} | {100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) |")

    base = list(BASES)
    print("\n### With the scheme added (main), removed, or left as in the data: caught (%) at 1% false alarms, average of the three sets\n\n| Model | scheme added | scheme removed | as in data |\n|---|---:|---:|---:|")
    for b in base:
        cells = [f"{100 * np.mean([flags[b + s, a].mean() for a in PAIRS]):.1f}" if b + s in done else "-" for s in ("", "@noscheme", "@asis")]
        print(f"| {b} | " + " | ".join(cells) + " |")

    print("\n### Probe, never used to pick a winner: PhiUSIIL at the default threshold, % flagged (malicious :1, harmless :0)\n\n| Model | scheme added :1 | :0 | scheme removed :1 | :0 | as in data :1 | :0 |\n|---|---:|---:|---:|---:|---:|---:|")
    for b in base:
        cells = [f"{100 * (pick(b + s, 'phiusiil_probe', y, 'all')[0] > 0).mean():.1f}" for s in ("", "@noscheme", "@asis") for y in (1, 0)] if b in done else []
        print(f"| {b} | " + " | ".join(cells) + " |")


# --- round 2: one threshold per model, fresh links, combinations ---------------------------------

ATTACKS = {"grambeddings": None, "pirocheto": None, "openphish": None, "fresh_phish": None}
PAGES = ["fineweb", "fineweb_multi"]
PARTS = {"bastion-url": "pirocheto", "ngram-lr": "grambeddings"}  # attack set each model was trained on; kmack's overlap is unknown


def values(model, name, label, part):
    """Raw scores for one model. 'a+b' combinations are scored by combo()."""
    return pick(model, name, label, part)[0]


def scale(models):
    """Common scale from dev only: zero at a model's strictest 1% point over the page sets, one unit = the spread of its dev scores on all dev rows."""
    out = {}
    for m in models:
        cut = max(threshold_at_fpr(values(m, n, 0, "dev"), 0.01) for n in PAGES)
        spread = np.std(np.concatenate([values(m, n, y, "dev") for n in set_names(CHECK) if n != "phiusiil_probe" for y in (0, 1) if len(values(m, n, y, "dev"))]))
        out[m] = (cut, spread)
    return out


def system(spec, units, fpr=0.01):
    """spec = ('single', m) | ('mean', ms) | ('either', ms). Returns score(name, label, part) and its threshold, set on dev pages at `fpr`."""
    kind, ms = spec
    ms = [ms] if kind == "single" else ms
    if kind == "either":
        # each part gets a stricter threshold so that together they flag about `fpr` of pages; the system score is the largest margin over a part's threshold
        cuts = {m: max(threshold_at_fpr(values(m, n, 0, "dev"), fpr / len(ms)) for n in PAGES) for m in ms}
        score = lambda n, y, part: np.max([(values(m, n, y, part) - cuts[m]) / units[m][1] for m in ms], axis=0)
        return score, 0.0
    score = lambda n, y, part: np.mean([(values(m, n, y, part) - units[m][0]) / units[m][1] for m in ms], axis=0)
    cut = max(threshold_at_fpr(score(n, 0, "dev"), fpr) for n in PAGES)
    return score, cut


def report2():
    main = [m for m in MAIN if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK))]
    units = scale(main)
    parts = ["bastion-url", "kmack", "ngram-lr"]
    specs = {m: ("single", m) for m in main}
    for combo in ([parts[0], parts[1]], [parts[0], parts[2]], [parts[1], parts[2]], parts):
        specs["mean:" + "+".join(combo)] = ("mean", combo)
        specs["either:" + "+".join(combo)] = ("either", combo)
    built = {k: system(v, units) for k, v in specs.items()}

    def trained(k):
        return {PARTS[m] for m in specs[k][1] if m in PARTS} if specs[k][0] != "single" else ({PARTS[specs[k][1]]} if specs[k][1] in PARTS else set())

    def rate(k, name, label, part):
        score, cut = built[k]
        return (score(name, label, part) > cut)

    def groups(name, part):
        return pick(BASELINE, name, 1, part)[1]

    print("One threshold per model (or combination): the strictest 1% point on the dev halves of fineweb and fineweb_multi. Sets a part was trained on are marked and left out of every average.\n")
    print("### Dev half, caught (%) on the attack sets all models are clean on (openphish, fresh_phish), and harmless pages flagged (%)\n\n| System | openphish | fresh_phish | fineweb | fineweb_multi |\n|---|---:|---:|---:|---:|")
    dev_rank = {}
    for k in built:
        cells = [100 * rate(k, n, 1, "dev").mean() for n in ("openphish", "fresh_phish")] + [100 * rate(k, n, 0, "dev").mean() for n in PAGES]
        dev_rank[k] = (np.mean(cells[:2]), cells[2:])
        print(f"| {k} | " + " | ".join(f"{c:.1f}" for c in cells) + " |")
    allowed = [k for k in built if max(dev_rank[k][1]) <= 1.5]  # dev false alarms stay within 1.5% on both page sets
    best = max(allowed, key=lambda k: dev_rank[k][0])
    print(f"\nChosen on dev (highest dev catch on openphish and fresh_phish with dev page false alarms at most 1.5%): **{best}**\n")

    print("### Test half, caught (%) at that one threshold (the mark means the system was trained on that set)\n")
    print("| System | " + " | ".join(ATTACKS) + " | average of clean sets | difference to shipped, clean sets (95% interval) |\n|---|" + "---:|" * (len(ATTACKS) + 2))
    for k in built:
        used = [n for n in ATTACKS if n not in trained(k)]
        d, low, high = macro_ci([(rate(k, n, 1, "test").astype(float) - rate(BASELINE, n, 1, "test"), groups(n, "test")) for n in used]) if k != BASELINE else (0, 0, 0)
        cells = [f"{100 * rate(k, n, 1, 'test').mean():.1f}" + ("†" if n in trained(k) else "") for n in ATTACKS]
        avg = 100 * np.mean([rate(k, n, 1, "test").mean() for n in used])
        print(f"| {k}{' (chosen)' if k == best else ''} | " + " | ".join(cells) + f" | {avg:.1f} | " + ("-" if k == BASELINE else f"{100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) on {', '.join(used)}") + " |")

    print("\n### Test half, harmless URLs flagged (%) at the same threshold\n\n| System | fineweb | fineweb_multi | grambeddings harmless | pirocheto harmless | de | fr | es | it | pt | nl |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for k in built:
        cells = [100 * rate(k, n, 0, "test").mean() for n in (*PAGES, "grambeddings", "pirocheto")]
        multi = load_set(CHECK, "fineweb_multi")
        langs = []
        for l in ("de", "fr", "es", "it", "pt", "nl"):
            keep = [i for i, r in enumerate(multi) if r["lang"] == l and r["half"] == "test"]
            langs.append(100 * rate(k, "fineweb_multi", 0, "all")[keep].mean())
        print(f"| {k} | " + " | ".join(f"{c:.1f}" for c in cells + langs) + " |")

    score, cut = built[best]
    print(f"\n### Chosen system **{best}**: what it still misses (test half, attack rows below the threshold)\n")
    for n in ATTACKS:
        rows = [r for r in load_set(CHECK, n) if r["half"] == "test" and r["label"] == 1]
        miss = ~rate(best, n, 1, "test")
        shape_rows = np.array([shape(r["text"]) for r in rows])
        print(f"- {n}: {int(miss.sum())} of {len(miss)} missed; missed rows with a path {100 * shape_rows[miss, 1].mean():.0f}%, with a query {100 * shape_rows[miss, 3].mean():.0f}%; caught rows with a path {100 * shape_rows[~miss, 1].mean():.0f}%")
    fresh = [r for r in load_set(CHECK, "fresh_phish")]
    sh = np.array([shape(r["text"]) for r in fresh])
    print(f"\nShortcut check for the fresh set: {100 * sh[:, 1].mean():.0f}% of its links have a path (FineWeb pages: 100%), {100 * sh[:, 2].mean():.0f}% start with www.")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run(CHECK, name, MODELS[name])
    else:
        {"audit": audit, "train": train, "parity": parity, "report": report, "report2": report2}[command]()
