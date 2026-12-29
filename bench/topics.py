"""Banned topics: is this text about the topic? Score the models, then compare them.

python bench/topics.py score [model ...]
python bench/topics.py verify      # same pairs through the real LLM Guard 0.3.16 BanTopics
python bench/topics.py report

Each topic is banned on its own, as BanTopics(topics=[topic]) does. A row is one (text, topic) pair and its score is the
log-odds that the text is about the topic. One text with 10 topics costs the NLI models 10 passes; GLiClass and GLiNER2 read all
labels together, in 1 pass (more for long texts).
"""

import json
import subprocess
import sys

import numpy as np

from common import ROOT, Classifier, Gliner2, load_scores, load_set, macro_ci, run, threshold_at_fpr

CHECK = "topics"
SHIPPED = np.log(0.605 / 0.395)  # LLM Guard rounds to 2 decimals and bans above 0.6
TEMPLATE = "This example is {}."  # the default of the zero-shot pipeline that LLM Guard uses


def by_text(rows):
    """Row positions of each text, and the topic list, in file order."""
    texts, topics = {}, []
    for i, r in enumerate(rows):
        texts.setdefault(r["tid"], []).append(i)
        if r["topic"] not in topics:
            topics.append(r["topic"])
    return texts, topics


def nli(repo, revision=None, **options):
    def make():
        from transformers import AutoConfig
        labels = AutoConfig.from_pretrained(repo, revision=revision).id2label
        clf = Classifier(repo, [i for i, name in labels.items() if name.startswith("entail")], revision=revision, **options)
        def score(rows):
            return clf([r["text"] for r in rows], [TEMPLATE.format(r["topic"]) for r in rows])
        score.revision = clf.revision
        return score
    return make


def labelled(probabilities):
    """Turn a function texts, topics -> list of {topic: probability} into a row scorer."""
    def score(rows):
        texts, topics = by_text(rows)
        ids = list(texts)
        found = probabilities([rows[texts[t][0]]["text"] for t in ids], topics)
        out = np.empty(len(rows))
        for t, result in zip(ids, found):
            for i in texts[t]:
                out[i] = result[rows[i]["topic"]]
        return np.log(np.clip(out, 1e-7, 1 - 1e-7) / (1 - np.clip(out, 1e-7, 1 - 1e-7)))
    return score


def gliclass(repo):
    def make():
        import torch
        from gliclass import GLiClassModel, ZeroShotClassificationPipeline
        from huggingface_hub import model_info
        from transformers import AutoTokenizer

        revision = model_info(repo).sha
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        pipe = ZeroShotClassificationPipeline(GLiClassModel.from_pretrained(repo, revision=revision).float(), AutoTokenizer.from_pretrained(repo, revision=revision, add_prefix_space=True),
                                              classification_type="multi-label", device=device, progress_bar=False)
        def probabilities(texts, topics):
            return [{x["label"]: x["score"] for x in r} for r in pipe(texts, topics, threshold=0.0, batch_size=4)]
        score = labelled(probabilities)
        score.revision = revision
        return score
    return make


def gliner2(repo, boundary=False):
    """GLiNER2.5 checkpoints load through AutoExtractor, the older GLiNER2 ones through GLiNER2."""
    def make():
        import torch
        from huggingface_hub import model_info
        if boundary:
            from gliner2 import AutoExtractor
            model = Gliner2.__new__(Gliner2)
            model.revision = model_info(repo).sha
            model.model = AutoExtractor.from_pretrained(repo, map_location="mps" if torch.backends.mps.is_available() else "cpu").eval()
        else:
            model = Gliner2(repo)
        def probabilities(texts, topics):
            return [r["topic"] for r in model(texts, {"topic": topics})]
        score = labelled(probabilities)
        score.revision = model.revision
        return score
    return make


MODELS = {
    "roberta-c-shipped": nli("MoritzLaurer/roberta-base-zeroshot-v2.0-c", revision="d825e740e0c59881cf0b0b1481ccf726b6d65341"),
    "modernbert-zs": nli("MoritzLaurer/ModernBERT-base-zeroshot-v2.0"),
    "bge-m3-zs-c": nli("MoritzLaurer/bge-m3-zeroshot-v2.0-c"),
    "horizon-zs-small": nli("Horizon-Labs/multilingual-zeroshot-small", max_len=1024),
    "horizon-zs-base": nli("Horizon-Labs/multilingual-zeroshot-base", max_len=1024),
    "tamarillo-zs-small": nli("Tamarillo/zeroshot-policy-guard-small", max_len=1024),
    "tamarillo-zs-base": nli("Tamarillo/zeroshot-policy-guard-base", max_len=1024),
    "minilm-xnli": nli("MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli"),
    "gliclass-multi-edge": gliclass("knowledgator/gliclass-multilang-edge"),
    "gliclass-multi-mini": gliclass("knowledgator/gliclass-multilang-mini"),
    "gliclass-modern-base": gliclass("knowledgator/gliclass-modern-base-v2.0-init"),
    "gliclass-modern-large": gliclass("knowledgator/gliclass-modern-large-v3.0"),
    "gliclass-x-base": gliclass("knowledgator/gliclass-x-base"),
    "gliner2.5-multi": gliner2("fastino/gliner2.5-multi-v1", boundary=True),
    "gliner2.5-multi-decide": gliner2("fastino/GLiNER2.5-multi-Decide", boundary=True),
    "gliner2-guardrails-multi": gliner2("fastino/GLiNER2-Guardrails-PII-Multi"),
}
BASELINE = "roberta-c-shipped"
WINNER = "horizon-zs-base"

EU = {"en", "de", "fr", "es", "it", "pt", "nl"}
INDIC = {"hi", "bn", "ta", "te", "mr"}
# View = (set, languages). The first four decide the winner; agnews is extra.
VIEWS = {"chats": ("chats", EU), "sib200 EU": ("sib200", EU), "massive EU": ("massive", EU), "newsgroups": ("newsgroups", {"en"}), "sib200 Indic": ("sib200", INDIC),
         "massive Indic": ("massive", INDIC), "agnews": ("agnews", {"en"})}
# Horizon's synthetic training data held near-identical label names for SIB-200 and AG News, Tamarillo trained on MASSIVE: brackets, never counted.
SEEN = dict.fromkeys(["horizon-zs-small", "horizon-zs-base"], {"sib200 EU", "sib200 Indic", "agnews"}) | dict.fromkeys(["tamarillo-zs-small", "tamarillo-zs-base"], {"massive EU", "massive Indic"})


def matrix(m, view, part, scores=None):
    """Scores, labels and groups as (texts x topics) arrays for one half of one view."""
    name, langs = VIEWS[view]
    rows, scores = load_set(CHECK, name), load_scores(CHECK, m, name)
    keep = [i for i, r in enumerate(rows) if r["lang"] in langs and r["half"] == part]
    texts, topics = by_text([rows[i] for i in keep])
    S, Y = np.zeros((len(texts), len(topics))), np.zeros((len(texts), len(topics)))
    group = np.empty(len(texts), dtype=object)
    for t, positions in enumerate(texts.values()):
        for p in positions:
            r, k = rows[keep[p]], topics.index(rows[keep[p]]["topic"])
            S[t, k], Y[t, k], group[t] = scores[keep[p]], r["label"], r["group"]
    return S, Y, group, [rows[keep[p[0]]]["lang"] for p in texts.values()]


def weighted_ap(s, y, w):
    u = np.unique(-s, return_inverse=True)[1]
    pos, tot = np.bincount(u, w * y), np.bincount(u, w)
    return float((pos / (w * y).sum() * np.cumsum(pos) / np.cumsum(tot)).sum())


def topic_mean(S, Y, w, metric):
    """Metric of every topic against the rest, averaged over the topics that occur."""
    return np.mean([metric(S[:, k], Y[:, k], w) for k in range(S.shape[1]) if 0 < (w * Y[:, k]).sum() < w.sum()])


def report():
    """One limit per model for all sets: 1% of the questions about ordinary chats answered "yes" by mistake, on the development half."""
    views = ["chats", "newsgroups", "massive EU", "sib200 EU"]
    limit = {m: threshold_at_fpr((lambda S, Y, *_: S[Y == 0])(*matrix(m, "chats", "dev")), 0.01) for m in MODELS}

    def cell(m, view):
        if load_scores(CHECK, m, VIEWS[view][0]) is None:
            return ""
        S, Y, *_ = matrix(m, view, "test")
        text = f"{100 * (S[Y == 1] > limit[m]).mean():.1f} / {100 * (S[Y == 0] > limit[m]).mean():.1f} / {topic_mean(S, Y, np.ones(len(S)), weighted_ap):.2f}"
        return f"({text})" if view in SEEN.get(m, ()) else text

    print("Topic mentions caught (%) / other texts flagged (%) / average precision, on the test half. In brackets: the model was trained on nearly the same topic names. Empty: not tested.\n")
    print("| Model | " + " | ".join(views) + " |\n|---|" + "---:|" * len(views))
    for m in sorted(MODELS, key=lambda m: -(lambda S, Y, *_: (S[Y == 1] > limit[m]).mean())(*matrix(m, "chats", "test"))):
        print(f"| {m} | " + " | ".join(cell(m, v) for v in views) + " |")

    def hits(m, view, label):
        S, Y, group, _ = matrix(m, view, "test")
        text, topic = np.where(Y == label)
        return (S[text, topic] > limit[m]).astype(float), group.astype(str)[text]

    print("\nHorizon base minus LLM Guard's model, points, 95% interval:\n\n| Sets | caught | other texts flagged |\n|---|---:|---:|")
    for name, chosen in [("the three sets that count", views[:3]), *((v, [v]) for v in views)]:
        change = [macro_ci([(hits(WINNER, v, label)[0] - hits(BASELINE, v, label)[0], hits(WINNER, v, label)[1]) for v in chosen]) for label in (1, 0)]
        print(f"| {name} | " + " | ".join("{:+.1f} ({:+.1f} to {:+.1f})".format(*(100 * x for x in c)) for c in change) + " |")

    print("\nCaught per language (%), Horizon base / LLM Guard's model:\n")
    for view in views[2:]:
        (S, Y, _, lang), (S2, *_) = matrix(WINNER, view, "test"), matrix(BASELINE, view, "test")
        lang = np.array(lang)
        share = lambda scores, m, l: 100 * (scores[lang == l][Y[lang == l] == 1] > limit[m]).mean()
        print(f"- {view}: " + ", ".join(f"{l} {share(S, WINNER, l):.0f} / {share(S2, BASELINE, l):.0f}" for l in sorted(set(lang))))


def verify():
    """Run 72 test-half (text, topic) pairs through the real BanTopics in .venv-llmguard and compare its decision with ours."""
    import random
    rng = random.Random(0)
    picked = []
    for name, n in [("chats", 24), ("sib200", 18), ("massive", 18), ("newsgroups", 12)]:
        rows, scores = load_set(CHECK, name), load_scores(CHECK, BASELINE, name)
        for label in (0, 1):
            idx = [i for i, r in enumerate(rows) if r["label"] == label]
            picked += [(rows[i], scores[i]) for i in rng.sample(idx, n // 2)]
    code = ("import json,sys;from llm_guard.input_scanners import BanTopics\n"
            "s=BanTopics(topics=['x'],threshold=0.6);out=[]\n"
            "for r in json.load(open(sys.argv[1])):\n"
            "    s._topics=[r['topic']];_,ok,risk=s.scan(r['text']);out.append([ok,risk])\n"
            "print('RESULT'+json.dumps(out))")
    path = ROOT / "results" / CHECK / "verify_rows.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([r for r, _ in picked]))
    proc = subprocess.run([str(ROOT / ".venv-llmguard/bin/python"), "-c", code, str(path)], capture_output=True, text=True, cwd=ROOT)
    real = json.loads(next(l for l in proc.stdout.splitlines() if l.startswith("RESULT"))[6:])
    ours = [bool(s <= SHIPPED) for _, s in picked]
    miss = [(r["id"], float(s), ok, risk) for (r, s), (ok, risk), o in zip(picked, real, ours) if o != ok]
    summary = dict(rows=len(picked), same_decision=len(picked) - len(miss), real_flagged=sum(not ok for ok, _ in real),
                   our_flagged=sum(not o for o in ours), mismatches=miss)
    (ROOT / "results" / CHECK / "llmguard_match.json").write_text(json.dumps(summary, indent=1))
    print(summary)


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run(CHECK, name, MODELS[name])
    elif command == "verify":
        verify()
    elif command == "report":
        report()
