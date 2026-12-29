"""Secrets: score the tools, then compare them.

python bench/secret_scan.py score [tool ...]
python bench/secret_scan.py report

A row counts as flagged when a finding overlaps its target (the candidate string, or the whole text for look-alike rows).
The stored score is the number of such findings. Offsets of all findings go to results/secrets/spans/<tool>.json, never the values.
"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from common import ROOT, load_scores, load_set, macro_ci, run, set_names

CHECK = "secrets"
OUT = ROOT / "results" / CHECK
BIN = ROOT / ".tools/bin"
SETS = ["issue_reports", "synthetic"]


def locate(text, value, line):
    """Offsets of a reported value: searched from the start of its reported line, as the tools give no character offsets."""
    start = sum(len(x) for x in text.splitlines(keepends=True)[: max(line - 1, 0)])
    at = text.find(value, start)
    at = text.find(value) if at < 0 else at
    return [at, at + len(value)] if at >= 0 and value else None


def with_files(texts, command, parse):
    """Write every text to its own file, scan the folder once, and give back spans per text."""
    spans = [[] for _ in texts]
    with tempfile.TemporaryDirectory() as folder:
        for i, text in enumerate(texts):
            Path(folder, f"{i}.txt").write_text(text, encoding="utf8")
        for i, value, line in parse(command(folder)):
            found = locate(texts[i], value, line)
            if found:
                spans[i].append(found)
    return spans


def kingfisher(texts):
    def command(folder):  # validation off: nothing leaves this machine
        out = subprocess.run([BIN / "kingfisher", "scan", folder, "-n", "-f", "json", "--no-update-check", "-q"], capture_output=True, text=True).stdout
        return json.loads(out) if out.strip() else {"findings": []}

    return with_files(texts, command, lambda r: [(int(Path(f["finding"]["path"]).stem), f["finding"]["snippet"], f["finding"]["line"]) for f in r["findings"]])


def betterleaks(texts):
    def command(folder):
        report = Path(folder).parent / f"{Path(folder).name}.json"
        subprocess.run([BIN / "betterleaks", folder, "-o", str(report), "--no-banner", "-s"], capture_output=True)
        found = json.loads(report.read_text())["findings"] if report.exists() else []
        report.unlink(missing_ok=True)
        return found

    return with_files(texts, command, lambda r: [(int(Path(f["location"]["path"]).stem), f["match"]["value"], f["location"]["start_line"]) for f in r])


def detect_secrets(texts, *rules):
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "in.json").write_text(json.dumps(texts))
        subprocess.run([ROOT / ".venv-llmguard/bin/python", ROOT / ".tools/real_secrets.py", Path(folder) / "in.json", Path(folder) / "out.json", *rules], check=True)
        result = json.loads((Path(folder) / "out.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "parity.json").write_text(json.dumps({k: result[k] for k in ("decisions_equal", "texts")}))  # scan() against the offset run, over every text scored
    return [[s for s in found if s[0] >= 0] for found in result["spans"]]


# Fixed formats from the providers' own documentation that the old rules do not know (Anthropic, OpenAI projects, OpenRouter, GitHub fine-grained, npm, Google, Hugging Face, Groq, xAI)
NEW_FORMATS = re.compile(r"\b(?:sk-ant-[a-z]+\d\d-[\w-]{93}AA|sk-(?:proj|svcacct|admin)-[\w-]+T3BlbkFJ[\w-]+|sk-or-v1-[0-9a-f]{64}|github_pat_\w{22}_\w{59}|npm_[A-Za-z0-9]{36}"
                         r"|AIza[\w-]{35}|hf_[A-Za-z]{34}|gsk_[A-Za-z0-9]{52}|xai-[A-Za-z0-9]{80})")


def load_cbx(repo):
    import torch
    from huggingface_hub import snapshot_download

    sys.path.insert(0, snapshot_download(repo))  # cbx_secrets.py was read first: plain local torch code, no network, no remote code
    from cbx_secrets import SecretDetector
    from transformers.models.modernbert import modeling_modernbert as mb

    original = mb.ModernBertRotaryEmbedding.__init__  # transformers 5.27 no longer takes device=; cbx_secrets.py still passes it
    mb.ModernBertRotaryEmbedding.__init__ = lambda self, config, device=None, **kw: original(self, config, **kw)
    return SecretDetector(snapshot_download(repo), device="mps" if torch.backends.mps.is_available() else "cpu")


def cbx(repo):
    def find(texts):
        detector = load_cbx(repo)
        return [[[s["start"], s["end"]] for s in detector.extract(t)] for t in texts]

    find.repo = repo
    return find


class CbxScore:
    """cbx as a score: the highest log-odds, over the tokens touching the target, that a token belongs to a secret."""

    def __init__(self, repo):
        from huggingface_hub import model_info

        self.detector, self.revision = load_cbx(repo), model_info(repo).sha

    def __call__(self, rows):
        import torch

        d, scores = self.detector, []
        harmless = d.tags.index("O")
        secret = [i for i in range(len(d.tags)) if i != harmless]
        for r in rows:
            enc = d.tok(r["text"], add_special_tokens=False, return_offsets_mapping=True, truncation=True, max_length=d.max_length - 2)
            with torch.inference_mode():
                tags = d.model(torch.tensor([[d.tok.cls_token_id, *enc["input_ids"], d.tok.sep_token_id]], device=d.device))[0, 1:-1].cpu()
            odds = tags[:, secret].logsumexp(-1) - tags[:, harmless]
            scores.append(max((o for o, (a, b) in zip(odds.tolist(), enc["offset_mapping"]) if any(a < e and b > s for s, e in r["target"])), default=-100.0))
        return np.array(scores)


class Tool:
    def __init__(self, name, find):
        self.name, self.find = name, find
        self.revision = None
        if hasattr(find, "repo"):
            from huggingface_hub import model_info

            self.revision = model_info(find.repo).sha
        elif name == "new-formats":
            self.revision = "9 patterns, v1"
        elif not name.startswith("detect-secrets"):
            self.revision = subprocess.run([BIN / name, "--version"], capture_output=True, text=True).stdout.strip()
        else:
            self.revision = "bc-detect-secrets 1.5.43 via llm-guard 0.3.16"

    def __call__(self, rows):
        found = self.find([r["text"] for r in rows])
        path = OUT / "spans" / f"{self.name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        stored = json.loads(path.read_text()) if path.exists() else {}
        stored.update({r["id"]: s for r, s in zip(rows, found)})
        path.write_text(json.dumps(stored))
        return np.array([sum(a < e and b > s for a, b in spans for s, e in r["target"]) for r, spans in zip(rows, found)], dtype=float)


MODELS = {
    "detect-secrets": lambda: Tool("detect-secrets", detect_secrets),
    "detect-secrets-formats": lambda: Tool("detect-secrets-formats", lambda texts: detect_secrets(texts, "formats")),
    "new-formats": lambda: Tool("new-formats", lambda texts: [[list(m.span()) for m in NEW_FORMATS.finditer(t)] for t in texts]),
    "kingfisher": lambda: Tool("kingfisher", kingfisher),
    "betterleaks": lambda: Tool("betterleaks", betterleaks),
    "cbx-32M": lambda: Tool("cbx-32M", cbx("CobuildX-AI/cbx-secrets-detector-32M")),
    "cbx-17M": lambda: Tool("cbx-17M", cbx("CobuildX-AI/cbx-secrets-detector-17M")),
    "cbx-32M-score": lambda: CbxScore("CobuildX-AI/cbx-secrets-detector-32M"),
    "cbx-17M-score": lambda: CbxScore("CobuildX-AI/cbx-secrets-detector-17M"),
}
BASELINE = "detect-secrets"
TRAINED_ON = {"cbx-32M": {"issue_reports"}, "cbx-17M": {"issue_reports"}}  # their training data includes this set's train split


def get(model, name, label, part="test"):
    rows, scores = load_set(CHECK, name), load_scores(CHECK, model, name)
    keep = [i for i, r in enumerate(rows) if r["label"] == label and part in (r["half"], "all")]
    return scores[keep] > 0, np.array([str(rows[i].get("group", rows[i]["id"])) for i in keep]), [rows[i] for i in keep]


def report():
    done = [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK))]
    mark = lambda m, s: "†" if s in TRAINED_ON.get(m, set()) else ""

    def rates(m, s, part="test"):
        hit, miss = get(m, s, 1, part)[0], get(m, s, 0, part)[0]
        tp, fp = hit.sum(), miss.sum()
        precision, recall = tp / max(tp + fp, 1), hit.mean()
        return recall, precision, 2 * precision * recall / max(precision + recall, 1e-9), miss.mean()

    print("† = the tool's training data includes this set's train split (in-distribution, never decides). No threshold exists for any tool, so the same-false-alarm view does not apply: false alarms are reported next to recall.")
    print("\n### Per set, test half: recall / precision / F1 / harmless rows flagged (all %)\n\n| Tool | " + " | ".join(f"{s} R | P | F1 | FA" for s in SETS) + " |\n|---|" + "---:|---:|---:|---:|" * len(SETS))
    for m in done:
        print(f"| {m} | " + " | ".join(" | ".join(f"{100 * x:.1f}" for x in rates(m, s)) + mark(m, s) for s in SETS) + " |")

    print("\n### Synthetic set, all rows: recall (%) per kind of secret\n")
    kinds = sorted({r["kind"] for r in load_set(CHECK, "synthetic") if r["label"]})
    print("| Kind | " + " | ".join(done) + " |\n|---|" + "---:|" * len(done))
    for k in kinds:
        cells = []
        for m in done:
            hit, _, rows = get(m, "synthetic", 1, "all")
            cells.append(f"{100 * np.mean([h for h, r in zip(hit, rows) if r['kind'] == k]):.0f}")
        print(f"| {k} | " + " | ".join(cells) + " |")

    print("\n### Synthetic set, all rows: recall on secrets (R) and harmless rows flagged (FA), % per language\n")
    langs = ["en", "de", "fr", "es", "it", "pt", "nl"]
    print("| Tool | " + " | ".join(f"{l} R | {l} FA" for l in langs) + " |\n|---|" + "---:|---:|" * len(langs))
    for m in done:
        cells = []
        for l in langs:
            hit, _, hr = get(m, "synthetic", 1, "all")
            fa, _, fr = get(m, "synthetic", 0, "all")
            cells += [f"{100 * np.mean([h for h, r in zip(hit, hr) if r['lang'] == l]):.0f}", f"{100 * np.mean([h for h, r in zip(fa, fr) if r['lang'] == l]):.1f}"]
        print(f"| {m} | " + " | ".join(cells) + " |")

    print("\n### Synthetic set, all rows: harmless rows flagged (%) per look-alike kind\n")
    looks = sorted({r["kind"] for r in load_set(CHECK, "synthetic") if not r["label"]})
    print("| Kind | " + " | ".join(done) + " |\n|---|" + "---:|" * len(done))
    for k in looks:
        print(f"| {k} | " + " | ".join(f"{100 * np.mean([h for h, r in zip(*[get(m, 'synthetic', 0, 'all')[i] for i in (0, 2)]) if r['kind'] == k]):.1f}" for m in done) + " |")

    print("\n### Difference to the shipped detect-secrets, test half, in points (95% interval). Positive recall difference is good, positive false-alarm difference is bad\n")
    print("| Tool | recall, sets without † | false alarms, sets without † |\n|---|---:|---:|")
    for m in done:
        if m != BASELINE:
            use = [s for s in SETS if s not in TRAINED_ON.get(m, set())]
            cells = []
            for label in (1, 0):
                d, low, high = macro_ci([(get(m, s, label)[0].astype(float) - get(BASELINE, s, label)[0].astype(float), get(m, s, label)[1]) for s in use])
                cells.append(f"{100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) on {', '.join(use)}")
            print(f"| {m} | " + " | ".join(cells) + " |")
    parity = json.loads((OUT / "parity.json").read_text())
    print(f"\nShipped scanner: scan() decision equals the offset run on {parity['decisions_equal']}/{parity['texts']} texts (last run).")


# --- round 2: unions of tools, and the CredData sample --------------------------------------------

ALL_SETS = ["issue_reports", "synthetic", "creddata"]
TOOLS = ["detect-secrets", "kingfisher", "betterleaks", "cbx-32M", "cbx-17M"]


def flagged(system, name):
    """A union flags a row when any of its tools does."""
    return np.any([load_scores(CHECK, t, name) > 0 for t in system], axis=0)


def report2():
    from itertools import combinations

    rows = {n: load_set(CHECK, n) for n in ALL_SETS}
    y = {n: np.array([r["label"] for r in rows[n]], bool) for n in ALL_SETS}
    part = {n: np.array([r["half"] for r in rows[n]]) for n in ALL_SETS}
    group = {n: np.array([str(r.get("group", r["id"])) for r in rows[n]]) for n in ALL_SETS}
    systems = [(t,) for t in TOOLS] + list(combinations(TOOLS, 2)) + [("detect-secrets", "kingfisher", "betterleaks")]
    name = lambda sys_: "+".join(sys_)
    clean = lambda sys_: [n for n in ALL_SETS if not (n == "issue_reports" and any(t.startswith("cbx") for t in sys_))]  # cbx trained on the issue-report train split
    F = {(sys_, n): flagged(sys_, n) for sys_ in systems for n in ALL_SETS}

    def stats(sys_, n, h):
        f, m = F[sys_, n], part[n] == h
        tp, fp = (f & y[n] & m).sum(), (f & ~y[n] & m).sum()
        recall, precision = tp / (y[n] & m).sum(), tp / max(tp + fp, 1)
        return 100 * recall, 100 * precision, 100 * 2 * recall * precision / max(recall + precision, 1e-9), 100 * (f & ~y[n] & m).sum() / (~y[n] & m).sum()

    base = ("detect-secrets",)
    for h in ("dev", "test"):
        print(f"\n### {h} half: recall / precision / F1 / harmless rows flagged (%). † = a part was trained on that set, never used to decide\n")
        print("| System | " + " | ".join(f"{n} R | P | F1 | FA" for n in ALL_SETS) + " |\n|---|" + "---:|---:|---:|---:|" * len(ALL_SETS))
        for sys_ in systems:
            print(f"| {name(sys_)} | " + " | ".join(" | ".join(f"{v:.1f}" for v in stats(sys_, n, h)) + ("†" if n not in clean(sys_) else "") for n in ALL_SETS) + " |")

    # winner on dev: highest mean dev recall over its clean sets, with dev false alarms at most 1 point above the old model's on every clean set
    def dev_choice(sys_):
        used = clean(sys_)
        if any(stats(sys_, n, "dev")[3] > stats(base, n, "dev")[3] + 1 for n in used):
            return None
        return np.mean([stats(sys_, n, "dev")[0] for n in used])

    ranked = {name(s_): dev_choice(s_) for s_ in systems if s_ != base}
    print("\n### Chosen on dev: mean recall on clean sets, only for systems whose dev false alarms stay within 1 point of detect-secrets on every clean set (None = rejected)\n")
    for k, v in sorted(ranked.items(), key=lambda kv: -(kv[1] or -1)):
        print(f"- {k}: " + ("rejected" if v is None else f"{v:.1f}"))

    print("\n### Test half, paired differences to detect-secrets, points (95% interval), over the sets that are clean for the system\n\n| System | sets | recall | false alarms |\n|---|---|---:|---:|")
    for sys_ in systems:
        if sys_ == base:
            continue
        used, cells = clean(sys_), []
        for label in (True, False):
            parts = []
            for n in used:
                keep = (part[n] == "test") & (y[n] == label)
                parts.append((F[sys_, n][keep].astype(float) - F[base, n][keep], group[n][keep]))
            d, low, high = macro_ci(parts)
            cells.append(f"{100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f})")
        print(f"| {name(sys_)} | {', '.join(used)} | " + " | ".join(cells) + " |")

    print("\n### Test half, CredData sample: recall (%) per category of true secret, systems detect-secrets, kingfisher, betterleaks, cbx-32M and the union detect-secrets+kingfisher\n")
    show = [("detect-secrets",), ("kingfisher",), ("betterleaks",), ("cbx-32M",), ("detect-secrets", "kingfisher")]
    print("| Category | rows | " + " | ".join(name(s_) for s_ in show) + " |\n|---|---:|" + "---:|" * len(show))
    kind = np.array([r["kind"] for r in rows["creddata"]])
    sel = (part["creddata"] == "test") & y["creddata"]
    for k in sorted(set(kind[sel]), key=lambda k: -(kind[sel] == k).sum())[:12]:
        m = sel & (kind == k)
        print(f"| {k} | {m.sum()} | " + " | ".join(f"{100 * F[s_, 'creddata'][m].mean():.0f}" for s_ in show) + " |")
    print(f"\nShipped scanner: scan() decision equals the offset run on {json.loads((OUT / 'parity.json').read_text())['decisions_equal']}/{json.loads((OUT / 'parity.json').read_text())['texts']} texts (last scored set).")


def report3():
    """Round 3: cbx with a threshold chosen on dev, so that it raises no more false alarms there than detect-secrets."""
    sets = ["synthetic", "creddata"]  # cbx was trained on the issue reports
    rows = {n: load_set(CHECK, n) for n in ALL_SETS}
    y = {n: np.array([r["label"] for r in rows[n]], bool) for n in ALL_SETS}
    part = {n: np.array([r["half"] for r in rows[n]]) for n in ALL_SETS}
    group = {n: np.array([str(r.get("group", r["id"])) for r in rows[n]]) for n in ALL_SETS}
    not_uuid = {n: np.array([r.get("kind") != "UUID" for r in rows[n]]) for n in ALL_SETS}
    old = {n: flagged((BASELINE,), n) for n in ALL_SETS}

    def rate(found, n, label, half, keep=None):
        return 100 * found[n][(y[n] == label) & (part[n] == half) & (True if keep is None else keep[n])].mean()

    budget = np.mean([rate(old, n, False, "dev") for n in sets])
    systems = {"detect-secrets (old)": old}
    print(f"Mean false alarms of detect-secrets on dev, the budget: {budget:.2f}%\n")
    for model in ("cbx-32M-score", "cbx-17M-score"):
        score = {n: load_scores(CHECK, model, n) for n in ALL_SETS}
        for rules in ((), ("kingfisher",), ("detect-secrets-formats",), ("detect-secrets-formats", "kingfisher"), ("detect-secrets-formats", "new-formats")):
            fixed = {n: flagged(rules, n) if rules else np.zeros(len(y[n]), bool) for n in ALL_SETS}
            at = lambda t: {n: fixed[n] | (score[n] > t) for n in ALL_SETS}
            t = next(t for t in np.unique(np.concatenate([score[n] for n in sets])) if np.mean([rate(at(t), n, False, "dev") for n in sets]) <= budget)
            systems[f"{'+'.join((*rules, model))} above {t:.2f}"] = at(t)

    systems["detect-secrets-formats"] = {n: flagged(("detect-secrets-formats",), n) for n in ALL_SETS}
    for half in ("dev", "test"):
        print(f"\n{half} half\n\n| System | " + " | ".join(f"{n} caught | flagged" for n in ALL_SETS) + f" | average caught, {' and '.join(sets)} | creddata caught without UUIDs |\n|---|" + "---:|" * (2 * len(ALL_SETS) + 2))
        for name, found in systems.items():
            print(f"| {name} | " + " | ".join(f"{rate(found, n, True, half):.1f} | {rate(found, n, False, half):.1f}" for n in ALL_SETS)
                  + f" | {np.mean([rate(found, n, True, half) for n in sets]):.1f} | {rate(found, 'creddata', True, half, not_uuid):.1f} |")
    print("\nTest half, difference to detect-secrets on synthetic and creddata, points (95% interval). Issue reports are cbx training data and never decide.\n")
    print("| System | caught | false alarms |\n|---|---:|---:|")
    for name, found in list(systems.items())[1:]:
        cells = []
        for label in (True, False):
            parts = []
            for n in sets:
                keep = (part[n] == "test") & (y[n] == label)
                parts.append((found[n][keep].astype(float) - old[n][keep], group[n][keep]))
            d, low, high = macro_ci(parts)
            cells.append(f"{100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f})")
        print(f"| {name} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run(CHECK, name, MODELS[name])
    else:
        {"report": report, "report2": report2, "report3": report3}[command]()
