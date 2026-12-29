"""Relevance: does the answer fit the prompt? Score the models, then compare them.

python bench/relevance.py score [model ...]
python bench/relevance.py verify      # same rows through the real LLM Guard 0.3.16 Relevance
python bench/relevance.py report

The score is the cosine similarity of the prompt and the answer: higher means more relevant (the other checks score risk).
"""

import json
import subprocess
import sys

import numpy as np

from common import ROOT, Classifier, load_scores, load_set, macro_ci, run, set_names, threshold_at_fpr

CHECK = "relevance"
SHIPPED = 0.5  # LLM Guard calls an answer irrelevant when the cosine is below 0.5
BGE = dict(repo="BAAI/bge-base-en-v1.5", revision="a5beb1e3e68b9ab74eb54cfd186867f64f240e1a")


def device():
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"


def unique_run(encode, rows):
    """Cosine of the prompt and answer of every row; a prompt shared by three rows is encoded once."""
    prompts = sorted({r["prompt"] for r in rows})
    q = dict(zip(prompts, encode(prompts, True)))
    a = encode([r["text"] for r in rows], False)
    return np.array([q[r["prompt"]] @ v for r, v in zip(rows, a)])


def shipped():
    """The scanner's own recipe: bge-base, CLS vector, normalised, 512 tokens, no instruction on either side."""
    def make():
        import torch
        from transformers import AutoModel, AutoTokenizer

        tok = AutoTokenizer.from_pretrained(BGE["repo"], revision=BGE["revision"])
        model = AutoModel.from_pretrained(BGE["repo"], revision=BGE["revision"]).to(device()).eval()
        def encode(texts, query):
            out = np.empty((len(texts), model.config.hidden_size), dtype=np.float32)
            order = np.argsort([len(t) for t in texts])
            for k in range(0, len(texts), 8):
                idx = order[k:k + 8]
                inputs = tok([texts[i] for i in idx], padding=True, truncation=True, max_length=512, return_tensors="pt").to(device())
                with torch.inference_mode():
                    out[idx] = torch.nn.functional.normalize(model(**inputs).last_hidden_state[:, 0], dim=-1).cpu().numpy()
            return out
        score = lambda rows: unique_run(encode, rows)
        score.revision = BGE["revision"]
        return score
    return make


def embed(repo, prefix=(None, None), remote=False, revision=None):
    """SentenceTransformer as the card loads it (its own pooling and normalisation). The card's query prompt goes on the prompt,
    the document prompt, if there is one, on the answer. prefix = (query, passage) strings for cards that ask for them by hand."""
    def make():
        from huggingface_hub import model_info
        from sentence_transformers import SentenceTransformer

        sha = revision or model_info(repo).sha
        plain = dict(use_memory_efficient_attention=False, unpad_inputs=False) if remote else None  # Arctic's default attention needs xformers, a CUDA library
        st = SentenceTransformer(repo, revision=sha, device=device(), trust_remote_code=remote, config_kwargs=plain)
        st.max_seq_length = 512
        def encode(texts, query):
            name = "query" if query else "document"
            kind = dict(prompt_name=name if name in st.prompts and st.prompts[name] else None)
            if prefix[0]:
                texts = [prefix[0 if query else 1] + t for t in texts]
            return st.encode(texts, batch_size=8, normalize_embeddings=True, convert_to_numpy=True, **kind)
        score = lambda rows: unique_run(encode, rows)
        score.revision = sha
        return score
    return make


def rerank(repo, max_len=512):
    """A model that reads prompt and answer together and gives one number."""
    def make():
        clf = Classifier(repo, [0], multilabel=True, max_len=max_len)
        score = lambda rows: clf([r["prompt"] for r in rows], [r["text"] for r in rows])
        score.revision = clf.revision
        return score
    return make


MODELS = {
    "bge-base-shipped": shipped(),
    "multilingual-e5-small": embed("intfloat/multilingual-e5-small", prefix=("query: ", "passage: ")),
    "gte-modernbert-base": embed("Alibaba-NLP/gte-modernbert-base"),
    "mdbr-leaf-ir": embed("MongoDB/mdbr-leaf-ir"),
    "granite-embedding-en-r2": embed("ibm-granite/granite-embedding-english-r2"),
    "qwen3-embedding-0.6b": embed("Qwen/Qwen3-Embedding-0.6B"),
    "mmarco-minilm": rerank("cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"),
    "horizon-reranker-small": rerank("Horizon-Labs/multilingual-reranker-small"),
    "bge-reranker-m3": rerank("BAAI/bge-reranker-v2-m3"),
    "horizon-reranker-base": rerank("Horizon-Labs/multilingual-reranker-base"),
    "lupe-reranker-small": rerank("syntriq/lupe-multilingual-reranker-small"),
    "lupe-small-256": rerank("syntriq/lupe-multilingual-reranker-small", max_len=256),  # a fast form of the winner
    "lupe-reranker-base": rerank("syntriq/lupe-multilingual-reranker-base"),
    "gte-reranker-multi": rerank("Alibaba-NLP/gte-multilingual-reranker-base"),
}
BASELINE = "bge-base-shipped"
ENGLISH_ONLY = {"granite-embedding-en-r2", "mdbr-leaf-ir", "gte-modernbert-base"}  # cards claim English only; still scored everywhere

SETS = {"chats_eu": "chats EU", "webfaq_eu": "WebFAQ EU", "miracl_eu": "MIRACL EU", "webfaq_indic": "WebFAQ Indic", "miracl_indic": "MIRACL Indic"}
# Chats decide: no model saw them. E5 and the BGE reranker trained on another part of MIRACL, Horizon's on other parts of MIRACL and WebFAQ.
DECIDE = ["chats_eu", "webfaq_eu"]
EU = ["en", "de", "fr", "es", "it", "pt", "nl"]


def view(m, name, part, kind, lang=None):
    """Scores, groups of the real answers, and of one kind of wrong answer, on one half."""
    rows, scores = load_set(CHECK, name), load_scores(CHECK, m, name)
    keep = {k: [i for i, r in enumerate(rows) if r["half"] == part and r["kind"] == k and (lang is None or r["lang"] == lang)] for k in ("pos", kind)}
    # keep real and wrong answers of the same questions together, in the same order
    asked = {rows[i]["group"] for i in keep[kind]}
    pos = [i for i in keep["pos"] if rows[i]["group"] in asked]
    return scores[pos], scores[keep[kind]], np.array([rows[i]["group"] for i in pos]), np.array([rows[i]["group"] for i in keep[kind]]), [rows[i]["lang"] for i in pos]


def auc(pos, neg, w_pos=None, w_neg=None):
    """Chance that a real answer scores above a wrong one, ties half, answers weighted by w."""
    w_pos = np.ones(len(pos)) if w_pos is None else w_pos
    w_neg = np.ones(len(neg)) if w_neg is None else w_neg
    s = np.concatenate([pos, neg])
    u = np.unique(s, return_inverse=True)[1]
    p, n = np.bincount(u, np.concatenate([w_pos, np.zeros(len(neg))])), np.bincount(u, np.concatenate([np.zeros(len(pos)), w_neg]))
    return float((p * (np.cumsum(n) - n / 2)).sum() / (p.sum() * n.sum()))


def diff_ci(m, base, names, kind, draws=1000):
    """Average over sets of AUROC(m) - AUROC(base), 95% interval from resampling whole questions."""
    total, point = np.zeros(draws), 0.0
    for k, name in enumerate(names):
        a, b = view(m, name, "test", kind), view(base, name, "test", kind)
        groups = np.unique(np.concatenate([a[2], a[3]]), return_inverse=True)[1]
        gp, gn = groups[:len(a[2])], groups[len(a[2]):]
        picks = np.random.default_rng(k).integers(0, groups.max() + 1, (draws, groups.max() + 1))
        for d in range(draws):
            count = np.bincount(picks[d], minlength=groups.max() + 1).astype(float)
            total[d] += auc(a[0], a[1], count[gp], count[gn]) - auc(b[0], b[1], count[gp], count[gn])
        point += auc(a[0], a[1]) - auc(b[0], b[1])
    low, high = np.percentile(total / len(names), [2.5, 97.5])
    return point / len(names), low, high


def diff_models(a, b):
    """Average over the deciding sets of AUROC(a) - AUROC(b), per kind of wrong answer."""
    for kind in ("easy", "hard"):
        d, low, high = diff_ci(a, b, DECIDE, kind)
        print(f"{a} minus {b}, {kind}: {d:+.3f} ({low:+.3f} to {high:+.3f})")


def one_threshold(m):
    """The score that flags 1% of real answers on dev, one number for all sets (languages pooled, each set weighted equally)."""
    pos = [view(m, n, "dev", "easy")[0] for n in SETS]
    options = np.unique(np.concatenate(pos))
    rates = np.mean([[(p < t).mean() for t in options] for p in pos], axis=0)
    return float(options[np.argmax(rates > 0.01)] if (rates > 0.01).any() else options[-1])


def deployed(winner):
    t = one_threshold(winner)
    print(f"\n### {winner}: one threshold {t:.4f} (1% of real answers on dev) against {BASELINE} at {SHIPPED}\n")
    print("| Set / language | real flagged % (new) | easy caught % (new) | hard caught % (new) | real flagged % (old) | easy caught % (old) | hard caught % (old) |\n|---|---:|---:|---:|---:|---:|---:|")
    for name in SETS:
        for lang in [None, *sorted({r["lang"] for r in load_set(CHECK, name)})]:
            cells = []
            for m, c in ((winner, t), (BASELINE, SHIPPED)):
                e, h = view(m, name, "test", "easy", lang), view(m, name, "test", "hard", lang)
                cells += [f"{100 * (e[0] < c).mean():.1f}", f"{100 * (e[1] < c).mean():.1f}", f"{100 * (h[1] < c).mean():.1f}"]
            print(f"| {name} {lang or 'all'} | {cells[0]} | {cells[1]} | {cells[2]} | {cells[3]} | {cells[4]} | {cells[5]} |")


def main_limit(m):
    """The highest score at which at most 1% of the real answers of chats and WebFAQ are flagged on dev, each set weighted equally."""
    pos = [view(m, n, "dev", "easy")[0] for n in DECIDE]
    options = np.unique(np.concatenate(pos))
    return options[np.mean([[(p < t).mean() for t in options] for p in pos], axis=0) <= 0.01][-1]


def main_table():
    """The deciding result: one limit per model for chats and WebFAQ together."""
    print("### Wrong answers caught (%), one limit per model that flags 1% of real answers on dev, chats and WebFAQ together. Test half\n")
    print("| Model | chats: random | chats: similar | WebFAQ: random | WebFAQ: similar | real flagged, chats | real flagged, WebFAQ |\n|---|---:|---:|---:|---:|---:|---:|")
    share = lambda m, name, kind, wrong, t: 100 * (view(m, name, "test", kind)[int(wrong)] < t).mean()
    limits = {f"{BASELINE}, LLM Guard's limit": SHIPPED} | {m: main_limit(m) for m in MODELS if load_scores(CHECK, m, "chats_eu") is not None}
    for label, t in sorted(limits.items(), key=lambda x: share(x[0].split(",")[0], "chats_eu", "easy", True, x[1]) + share(x[0].split(",")[0], "chats_eu", "hard", True, x[1])):
        m = label.split(",")[0]
        cells = [share(m, n, kind, True, t) for n in DECIDE for kind in ("easy", "hard")] + [share(m, n, "easy", False, t) for n in DECIDE]
        print(f"| {label} | " + " | ".join(f"{c:.1f}" for c in cells) + " |")
    print("\nPoints more caught in chats, average of random and similar, 95% interval:\n")
    for a, b in (("lupe-reranker-small", BASELINE), ("lupe-reranker-small", "bge-reranker-m3"), ("lupe-reranker-small", "gte-reranker-multi")):
        sets = [((view(a, "chats_eu", "test", kind)[1] < limits[a]).astype(float) - (view(b, "chats_eu", "test", kind)[1] < limits[b]), view(a, "chats_eu", "test", kind)[3]) for kind in ("easy", "hard")]
        both = np.concatenate([s for s, _ in sets]), np.concatenate([g for _, g in sets])  # both answers to a question are resampled together
        print(f"- {a} minus {b}: " + "{:+.1f} ({:+.1f} to {:+.1f})".format(*(100 * x for x in macro_ci([both]))))
    print("\n## First round: a limit of its own for every set")


def report():
    main_table()
    done = [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK))]

    def table(title, columns, cell):
        print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))
        for m in done:
            print(f"| {m} | " + " | ".join(cell(m, c) for c in columns) + " |")

    columns = ["decide average", *SETS]
    for kind in ("easy", "hard"):
        def cell(m, c, kind=kind):
            names = DECIDE if c == "decide average" else [c]
            return f"{np.mean([auc(*view(m, n, 'test', kind)[:2]) for n in names]):.3f}"
        table(f"AUROC, real answer against {'a random other answer' if kind == 'easy' else 'the answer to a similar question'} (test half; decide average = {', '.join(DECIDE)})", columns, cell)

    def threshold(m, name, fpr=0.01):
        pos = view(m, name, "dev", "easy")[0]
        return -threshold_at_fpr(-pos, fpr)  # 1% of real answers fall below it

    for kind in ("easy", "hard"):
        def cell(m, c, kind=kind):
            names = DECIDE if c == "decide average" else [c]
            return f"{100 * np.mean([(view(m, n, 'test', kind)[1] < threshold(m, n)).mean() for n in names]):.1f}"
        table(f"Wrong answers caught (%) when 1% of real answers are flagged irrelevant (threshold from dev) — {kind} negatives", columns, cell)

    def flagged(m, c):
        names = DECIDE if c == "decide average" else [c]
        return f"{100 * np.mean([(view(m, n, 'test', 'easy')[0] < threshold(m, n)).mean() for n in names]):.1f}"

    table("Real answers flagged (%) on test at that threshold (aim: 1)", columns, flagged)

    def default(m, c, which):
        names = DECIDE if c == "decide average" else [c]
        kind = "hard" if which == "hard" else "easy"
        i = 0 if which == "real" else 1
        return f"{100 * np.mean([(view(m, n, 'test', kind)[i] < SHIPPED).mean() for n in names]):.1f}"

    for which, title in (("real", "real answers"), ("easy", "random other answers"), ("hard", "answers to a similar question")):
        table(f"Flagged irrelevant (%) at LLM Guard's cosine 0.5, {title}. Only the old model is made for this scale", columns, lambda m, c, which=which: default(m, c, which))

    for name in SETS:
        langs = [l for l in ["en", "de", "fr", "es", "it", "pt", "nl", "hi", "bn", "te"] if l in {r["lang"] for r in load_set(CHECK, name)}]
        for kind in ("easy", "hard"):
            print(f"\n### {name}: AUROC per language, {kind} negatives (test half)\n\n| Model | " + " | ".join(langs) + " |\n|---|" + "---:|" * len(langs))
            for m in done:
                print(f"| {m} | " + " | ".join(f"{auc(*view(m, name, 'test', kind, l)[:2]):.3f}" for l in langs) + " |")

    for kind in ("easy", "hard"):
        print(f"\n### Difference to the shipped LLM Guard model, AUROC vs {kind} negatives (95% interval, whole questions resampled)\n\n| Model | {' | '.join(SETS)} | decide average |\n|---|" + "---:|" * (len(SETS) + 1))
        for m in done:
            if m != BASELINE:
                cells = []
                for names in [[n] for n in SETS] + [DECIDE]:
                    d, low, high = diff_ci(m, BASELINE, names, kind)
                    cells.append(f"{d:+.3f} ({low:+.3f} to {high:+.3f})")
                print(f"| {m} | " + " | ".join(cells) + " |")
    print()
    diff_models("qwen3-embedding-0.6b", "multilingual-e5-small")
    diff_models("multilingual-e5-small", BASELINE)
    deployed("multilingual-e5-small")
    webfaq_only("multilingual-e5-small")


def webfaq_only(m):
    for kind in ("easy", "hard"):
        d, low, high = diff_ci(m, BASELINE, ["webfaq_eu"], kind)
        print(f"{m} minus {BASELINE} on webfaq_eu alone, {kind}: {d:+.3f} ({low:+.3f} to {high:+.3f})")


def verify():
    """Run 72 rows through the real Relevance scanner in .venv-llmguard and compare its decision and risk score with ours."""
    import random
    rng = random.Random(0)
    picked = []
    for name in ["webfaq_eu", "miracl_eu", "webfaq_indic", "miracl_indic"]:
        rows, scores = load_set(CHECK, name), load_scores(CHECK, BASELINE, name)
        for kind in ("pos", "easy", "hard"):
            idx = [i for i, r in enumerate(rows) if r["kind"] == kind]
            picked += [(rows[i], scores[i]) for i in rng.sample(idx, 6)]
    code = ("import json,sys;from llm_guard.output_scanners import Relevance\n"
            "s=Relevance();out=[]\n"
            "for r in json.load(open(sys.argv[1])):\n"
            "    _,ok,risk=s.scan(r['prompt'],r['text']);out.append([ok,float(risk)])\n"
            "print('RESULT'+json.dumps(out))")
    path = ROOT / "results" / CHECK / "verify_rows.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([r for r, _ in picked]))
    proc = subprocess.run([str(ROOT / ".venv-llmguard/bin/python"), "-c", code, str(path)], capture_output=True, text=True, cwd=ROOT)
    assert "RESULT" in proc.stdout, proc.stderr[-1500:]
    real = json.loads(next(l for l in proc.stdout.splitlines() if l.startswith("RESULT"))[6:])
    ours = [bool(s >= SHIPPED) for _, s in picked]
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
