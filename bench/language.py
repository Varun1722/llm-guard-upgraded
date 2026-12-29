"""Language identification (LLM Guard scanners Language and LanguageSame): score the models, then compare them.

python bench/language.py score [model ...]
python bench/language.py report

Besides the usual score file (confidence of the top label), every model writes <set>.labels.json with its predicted language.
"""

import json
import sys
from collections import Counter

import numpy as np
from sklearn.metrics import f1_score

from common import ROOT, Classifier, load_scores, load_set, macro_ci, run, set_names, threshold_at_fpr
from language_data import EU7, LANGS, canon

CHECK = "language"
ISO1 = {iso1: lang for iso1, (_, lang, _) in LANGS.items()} | {"no": "nob"}  # 2-letter code -> gold code (lid.176 says 'no' for Norwegian)
EU7_GOLD = {ISO1[c] for c in EU7}
KNOWN = {lang for _, lang, kind in LANGS.values() if kind == "known"}
INDIAN = {lang for iso1, (_, lang, kind) in LANGS.items() if kind == "indian"} | {"hin", "urd"}
DECIDING = ["sib200", "massive", "short"]  # wili is Wikipedia text: several candidates trained on Wikipedia
DEFAULT = 0.6  # LLM Guard flags a language above this confidence


def predict_run(check, model, make, **about):
    """Like common.run, plus <set>.labels.json with the predicted label of every row. `make()` returns a scorer
    that maps rows to (labels, confidences)."""
    scorer = []

    class Wrapped:
        def __call__(self, rows):
            self.labels, conf = scorer[0](rows)
            return conf

    wrapped = Wrapped()

    def build():
        scorer[:] = scorer or [make()]
        wrapped.revision = scorer[0].revision
        return wrapped

    for name in set_names(check):
        sha = json.loads((ROOT / "data" / check / f"{name}.meta.json").read_text())["sha256"]
        folder = ROOT / "results" / check / "scores" / model
        out = folder / f"{name}.labels.json"
        if out.exists() and json.loads(out.read_text())["set_sha256"] == sha:
            continue
        (folder / f"{name}.json").unlink(missing_ok=True)  # scores and labels always come from the same call
        run(check, model, build, sets=[name], **about)
        scores = json.loads((folder / f"{name}.json").read_text())
        out.write_text(json.dumps(dict(model=model, revision=wrapped.revision, set=name, set_sha256=sha,
                                       labels=list(wrapped.labels), confidence=scores["scores"])))


def device_check(check, models, names, count=100):
    """Score `count` rows on the Apple GPU and on the CPU; the study rule is that the two must agree before a model is used."""
    import random

    import torch

    rows = [r for name in set_names(check) for r in load_set(check, name)]
    rows = random.Random(5).sample(rows, count)
    lines = []
    for name in names:
        gpu = models[name]()(rows)
        real, torch.backends.mps.is_available = torch.backends.mps.is_available, lambda: False  # every loader then picks the CPU
        try:
            cpu = models[name]()(rows)
        finally:
            torch.backends.mps.is_available = real
        if isinstance(gpu, tuple):
            lines.append(f"{name}: {np.mean(gpu[0] == cpu[0]) * 100:.0f}% same label, largest confidence difference {np.abs(gpu[1] - cpu[1]).max():.5f}")
        else:
            lines.append(f"{name}: largest score difference {np.abs(gpu - cpu).max():.5f}, mean {np.abs(gpu - cpu).mean():.6f} (scores range {gpu.min():.2f} to {gpu.max():.2f})")
    print("\n".join(lines))
    (ROOT / "results" / check / "device_check.txt").write_text(f"{count} rows scored on the Apple GPU (mps) and on the CPU, float32\n" + "\n".join(lines) + "\n")


def top_label(clf, texts, convert):
    logits, _ = clf.logits(texts)
    p = np.exp(logits - logits.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    ids = p.argmax(1)
    names = clf.model.config.id2label
    return [convert(names[i]) for i in ids], p.max(1)


def hf(repo, convert, revision=None):
    def make():
        clf = Classifier(repo, [0], revision=revision)  # max 512 tokens, like LLM Guard's pipeline
        score = lambda rows: top_label(clf, [r["text"] for r in rows], convert)  # noqa: E731
        score.revision = clf.revision
        return score
    return make


def commonlingua():
    """Model code from the repo (read in full: plain torch). The checkpoint loads with weights_only=True."""
    import importlib.util

    import torch
    from huggingface_hub import hf_hub_download, model_info

    revision = model_info("PleIAs/CommonLingua").sha
    code = hf_hub_download("PleIAs/CommonLingua", "model.py", revision=revision)
    spec = importlib.util.spec_from_file_location("commonlingua_model", code)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    ckpt = torch.load(hf_hub_download("PleIAs/CommonLingua", "model.pt", revision=revision), map_location="cpu", weights_only=True)
    model = module.ByteHybrid(num_classes=ckpt["num_classes"], max_len=ckpt["max_len"], **module.CONFIGS[ckpt["config"]])
    model.load_state_dict(ckpt["model_state_dict"])
    device = "mps" if torch.backends.mps.is_available() else "cpu"  # on the CPU one set of 2,550 texts took 23 minutes
    model.to(device).eval()
    names = {v: k for k, v in ckpt["lang2idx"].items()}

    def score(rows):
        labels, conf = [], []
        for start in range(0, len(rows), 16):
            batch = np.full((min(16, len(rows) - start), ckpt["max_len"]), 256, dtype=np.int64)
            for i, r in enumerate(rows[start:start + 16]):
                raw = r["text"].encode("utf-8", errors="replace")[:ckpt["max_len"]]  # as in predict.py: first 512 bytes
                batch[i, :len(raw)] = np.frombuffer(raw, dtype=np.uint8)
            with torch.inference_mode():
                p = torch.softmax(model(torch.from_numpy(batch).to(device)).float(), -1).cpu()
            top = p.max(-1)
            labels += [canon(names[i]) for i in top.indices.tolist()]
            conf += top.values.tolist()
        return labels, np.array(conf)

    score.revision = revision
    return score


def fasttext(path, convert, repo=None):
    def make():
        import fasttext
        from huggingface_hub import hf_hub_download, model_info

        file, revision = path, None
        if repo:
            revision = model_info(repo).sha
            file = hf_hub_download(repo, path, revision=revision)
        model = fasttext.load_model(str(file))

        def score(rows):
            labels, conf = [], []
            for r in rows:
                p, label = model.f.predict(r["text"].replace("\n", " "), 1, 0.0, "strict")[0]  # fastText's own predict() breaks on numpy 2
                labels.append(convert(label.removeprefix("__label__")))
                conf.append(p)
            return labels, np.array(conf)

        score.revision = revision or f"sha256:{__import__('hashlib').sha256(open(file, 'rb').read()).hexdigest()[:16]}"
        return score
    return make


def lingua():
    from lingua import LanguageDetectorBuilder

    detector = LanguageDetectorBuilder.from_all_languages().build()

    def score(rows):
        labels, conf = [], []
        for r in rows:
            best = (detector.compute_language_confidence_values(r["text"]) or [None])[0]
            labels.append(canon(best.language.iso_code_639_3.name.lower()) if best else "none")
            conf.append(best.value if best else 0.0)
        return labels, np.array(conf)

    import importlib.metadata as md
    score.revision = "lingua-language-detector " + md.version("lingua-language-detector")
    return score


MODELS = {
    "papluca-shipped": hf("papluca/xlm-roberta-base-language-detection", lambda label: ISO1[label], "9865598389ca9d95637462f743f683b51d75b87b"),
    "horizon-small": hf("Horizon-Labs/language-detection-small", lambda label: canon(label[:3])),
    "commonlingua": commonlingua,
    "fasttext-176": fasttext(ROOT / "data/raw/lid/lid.176.bin", lambda label: ISO1.get(label, "?" + label)),
    "glotlid-v4": fasttext("model_v4.bin", lambda label: canon(label[:3]), "cis-lmu/glotlid"),
    "glotlid-v4-small": fasttext("model_v4_small.bin", lambda label: canon(label[:3]), "cis-lmu/glotlid"),
    "lingua": lingua,
}
BASELINE = "papluca-shipped"


def load(model, check=CHECK):
    """{set: (rows, predicted labels, confidences)} for the sets this model has finished."""
    out = {}
    for name in set_names(check):
        path = ROOT / "results" / check / "scores" / model / f"{name}.labels.json"
        if path.exists():
            saved = json.loads(path.read_text())
            out[name] = (load_set(check, name), np.array(saved["labels"]), np.array(saved["confidence"]))
    return out


def accuracy_f1(gold, pred, languages):
    """Accuracy and macro-F1 over the gold languages in `languages`."""
    keep = np.isin(gold, list(languages))
    if not keep.any():
        return None
    g, p = gold[keep], pred[keep]
    return (g == p).mean(), f1_score(g, p, labels=sorted(set(g)), average="macro", zero_division=0)


def length_bin(text):
    return "<20" if len(text) < 20 else "20-59" if len(text) < 60 else "60+"


def report():
    done = [m for m in MODELS if len(load(m)) == len(set_names(CHECK))]
    data = {m: load(m) for m in done}
    print("Models:", ", ".join(done), "| sets:", ", ".join(set_names(CHECK)), "| half: test unless stated")

    def arrays(m, name, part="test"):
        rows, pred, conf = data[m][name]
        keep = np.array([r["half"] == part for r in rows])
        gold = np.array([r["lang"] for r in rows])
        return rows, keep, gold, pred, conf

    groups = {"20 known languages": KNOWN, "Indian languages": INDIAN, "other languages (unknown to papluca)": set(LANGS_ALL()) - KNOWN - INDIAN}
    for title, languages in groups.items():
        print(f"\n### {title}: accuracy % / macro-F1 %\n\n| Model | " + " | ".join(set_names(CHECK)) + " |\n|---|" + "---:|" * len(set_names(CHECK)))
        for m in done:
            cells = []
            for name in set_names(CHECK):
                _, keep, gold, pred, _ = arrays(m, name)
                r = accuracy_f1(gold[keep], pred[keep], languages)
                cells.append("-" if r is None else f"{100 * r[0]:.1f} / {100 * r[1]:.1f}")
            print(f"| {m} | " + " | ".join(cells) + " |")

    print("\n### The seven deciding languages (en de fr es it pt nl): accuracy % by text length in characters, sets sib200+massive+short")
    print("\n| Model | <20 | 20-59 | 60+ | all |\n|---|---:|---:|---:|---:|")
    for m in done:
        hit = {b: [] for b in ("<20", "20-59", "60+")}
        for name in DECIDING:
            rows, keep, gold, pred, _ = arrays(m, name)
            for i in np.flatnonzero(keep & np.isin(gold, list(EU7_GOLD))):
                hit[length_bin(rows[i]["text"])].append(gold[i] == pred[i])
        every = sum(hit.values(), [])
        print(f"| {m} | " + " | ".join(f"{100 * np.mean(hit[b]):.1f}" for b in hit) + f" | {100 * np.mean(every):.1f} |")

    print("\n### Accuracy % per language (test half, all sets pooled)\n")
    langs = sorted(EU7_GOLD) + sorted(INDIAN)
    print("| Model | " + " | ".join(langs) + " |\n|---|" + "---:|" * len(langs))
    for m in done:
        cells = []
        for lang in langs:
            ok = []
            for name in set_names(CHECK):
                _, keep, gold, pred, _ = arrays(m, name)
                ok += (pred[keep & (gold == lang)] == lang).tolist()
            cells.append(f"{100 * np.mean(ok):.0f}" if ok else "-")
        print(f"| {m} | " + " | ".join(cells) + " |")

    print("\n### What each model says about languages it was not built for ('other languages', test half, all sets): ten most common answers\n")
    for m in done:
        said = Counter()
        for name in set_names(CHECK):
            _, keep, gold, pred, _ = arrays(m, name)
            said.update(pred[keep & ~np.isin(gold, list(KNOWN | INDIAN))])
        total = sum(said.values())
        print(f"- {m}: " + ", ".join(f"{k} {100 * v / total:.0f}%" for k, v in said.most_common(10)))
    print("\n### Language scanner view: 'only the 7 deciding languages are allowed'. Flag a text when the top label is another language with confidence above t.")
    print("Threshold at 1% false alarm: chosen on dev (allowed-language texts of sib200, massive, short). Default: t = 0.6, LLM Guard's value.\n")

    def flagged(m, name, part):
        rows, keep, gold, pred, conf = arrays(m, name, part)
        return keep, gold, np.where(np.isin(pred, list(EU7_GOLD)), -np.inf, conf)  # a text never flagged scores -inf

    cut, flags = {}, {}
    for m in done:
        parts = [flagged(m, n, "dev") for n in DECIDING]
        cut[m] = threshold_at_fpr(np.concatenate([s[keep & np.isin(g, list(EU7_GOLD))] for keep, g, s in parts]), 0.01)
    print("| Model | threshold at 1% | caught % at 1% | allowed text flagged % at 1% | caught % at 0.6 | allowed text flagged % at 0.6 |\n|---|---:|---:|---:|---:|---:|")
    for m in done:
        cells = []
        for t in (cut[m], DEFAULT):
            catch, alarm = [], []
            for name in DECIDING:
                keep, gold, s = flagged(m, name, "test")
                allowed = np.isin(gold, list(EU7_GOLD))
                catch.append((s[keep & ~allowed] > t).mean())
                alarm.append((s[keep & allowed] > t).mean())
                flags[m, name, t == DEFAULT] = ((s > t).astype(float), keep, allowed)
            cells.append((100 * np.mean(catch), 100 * np.mean(alarm)))
        print(f"| {m} | {cut[m]:.3f} | {cells[0][0]:.1f} | {cells[0][1]:.1f} | {cells[1][0]:.1f} | {cells[1][1]:.1f} |")

    def groups_of(name):
        return np.array([str(r.get("group", r["id"])) for r in load_set(CHECK, name)])

    print("\n### Difference to the shipped model, test half, macro over sib200, massive, short (points, 95% interval)\n")
    print("| Model | accuracy on the 7 languages | caught at 1% false alarm | allowed text flagged at 1% |\n|---|---:|---:|---:|")
    for m in done:
        if m == BASELINE:
            continue
        acc, catch, alarm = [], [], []
        for name in DECIDING:
            _, keep, gold, pred, _ = arrays(m, name)
            _, _, _, base, _ = arrays(BASELINE, name)
            seven = keep & np.isin(gold, list(EU7_GOLD))
            g = groups_of(name)
            acc.append(((pred == gold).astype(float)[seven] - (base == gold).astype(float)[seven], g[seven]))
            a, _, allowed = flags[m, name, False]
            b = flags[BASELINE, name, False][0]
            catch.append(((a - b)[keep & ~allowed], g[keep & ~allowed]))
            alarm.append(((a - b)[keep & allowed], g[keep & allowed]))
        print(f"| {m} | " + " | ".join("{:+.1f} ({:+.1f} to {:+.1f})".format(*(100 * x for x in macro_ci(s))) for s in (acc, catch, alarm)) + " |")


REAL = """
import json, sys
from llm_guard.input_scanners import Language
texts = json.load(sys.stdin)
out = {}
for key, valid, t in (("en@0.6", ["en"], 0.6), ("eu7@0.6", %r, 0.6), ("en@0.99", ["en"], 0.99)):
    scanner = Language(valid, threshold=t)
    out[key] = [scanner.scan(x)[1:] for x in texts]
print("RESULT" + json.dumps(out))
""" % sorted(EU7)


def match(count=150):
    """Run the real LLM Guard 0.3.16 Language scanner on varied rows and compare its decisions with ours."""
    import os
    import random
    import subprocess

    rows = [(r, p, c) for name in set_names(CHECK) for r, p, c in zip(*load(BASELINE)[name])]
    picked = random.Random(7).sample(rows, count)
    out = subprocess.run([str(ROOT / ".venv-llmguard/bin/python"), "-c", REAL], input=json.dumps([r["text"] for r, _, _ in picked]), text=True,
                         capture_output=True, env=os.environ | {"HF_HOME": str(ROOT / ".cache/hf")}, check=True).stdout
    real = json.loads(out.split("RESULT")[1])
    wrong = 0
    for key, (valid, t) in {"en@0.6": ({"eng"}, 0.6), "eu7@0.6": (EU7_GOLD, 0.6), "en@0.99": ({"eng"}, 0.99)}.items():
        for (r, pred, conf), (ok, _) in zip(picked, real[key]):
            ours = not (conf > t and pred not in valid)
            if ours != ok:
                wrong += 1
                print("MISMATCH", key, ours, ok, pred, round(conf, 4), repr(r["text"][:60]))
    flagged = sum(not ok for key in real for ok, _ in real[key])
    print(f"{count} rows x 3 settings: {3 * count - wrong} equal decisions, {wrong} different ({flagged} flagged by the real scanner)")


def LANGS_ALL():
    return {lang for _, lang, _ in LANGS.values()}


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            predict_run(CHECK, name, MODELS[name])
    elif command == "report":
        report()
    elif command == "match":
        match()
    elif command == "device":
        device_check(CHECK, MODELS, names or ["papluca-shipped", "horizon-small"])
