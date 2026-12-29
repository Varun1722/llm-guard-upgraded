"""Fact check: is the answer supported by the source? Score the models, then compare them.

python bench/factcheck.py score [model ...]
python bench/factcheck.py verify      # same rows through the real LLM Guard 0.3.16 FactualConsistency
python bench/factcheck.py report [a+b ...]     # a+b: also the average of two models

Every score is the log-odds that the answer is NOT supported, so a higher score means a likelier hallucination.
"""

import json
import re
import subprocess
import sys
from functools import lru_cache

import numpy as np

from common import ROOT, Classifier, batches, load_scores, load_set, macro_ci, run

CHECK = "factcheck"
SHIPPED = np.log(0.255 / 0.745)  # LLM Guard rounds to 2 decimals and flags when entailment < 0.75
NLI = dict(repo="MoritzLaurer/deberta-v3-base-zeroshot-v2.0", revision="8e7e5af5983a0ddb1a5b45a38b129ab69e2258e8")


def pieces(text):
    return [s for s in re.split(r"(?<=[.!?。！？।])\s+|\n+", text) if s.strip()]


def chunks(text, words):
    """Whole sentences up to `words` words per chunk, as MiniCheck cuts a source. A giant sentence is cut by words."""
    out, cur, n = [], [], 0
    for s in pieces(text):
        w = s.split()
        for k in range(0, len(w), words):
            part = w[k:k + words]
            if cur and n + len(part) > words:
                out.append(" ".join(cur))
                cur, n = [], 0
            cur.append(" ".join(part))
            n += len(part)
    return out + [" ".join(cur)] if cur else out


def device():
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"


def hf(repo, positive, source_first=False, **options):
    """Sequence classifier on (answer, source), or (source, answer) when the card says so."""
    def make():
        clf = Classifier(repo, positive, **options)
        def score(rows):
            answers, sources = [r["text"] for r in rows], [r["source"] for r in rows]
            return clf(sources, answers) if source_first else clf(answers, sources)
        score.revision = clf.revision
        return score
    return make


def best_nli():
    """Old model, best setup: every answer sentence against every source chunk. Chunk with most support, then sentence with least."""
    def make():
        clf = Classifier(NLI["repo"], [1], revision=NLI["revision"])
        def score(rows):
            a, c, key = [], [], []
            for i, r in enumerate(rows):
                parts = chunks(r["source"], 200) or [r["source"]]
                for j, s in enumerate(pieces(r["text"]) or [r["text"]]):
                    for part in parts:
                        a.append(s), c.append(part), key.append((i, j))
            odds, low = clf(a, c), {}
            for k, v in zip(key, odds):
                low[k] = min(low.get(k, np.inf), v)
            out = np.full(len(rows), -np.inf)
            for (i, _), v in low.items():
                out[i] = max(out[i], v)
            return out
        score.revision = clf.revision
        return score
    return make


def padded(tok, enc, batch, keys, device):
    return tok.pad({k: [enc[k][i] for i in batch] for k in keys}, return_tensors="pt").to(device)


def hhem():
    """HHEM-2.1-open is flan-t5-base with a 2-class head on the first token. The repo's custom code (read: it only wraps
    T5ForTokenClassification and a prompt) is not run; the weights go into the standard class."""
    def make():
        import torch
        from huggingface_hub import hf_hub_download, model_info
        from safetensors.torch import load_file
        from transformers import AutoConfig, AutoTokenizer, T5ForTokenClassification

        repo = "vectara/hallucination_evaluation_model"
        revision = model_info(repo).sha
        tok = AutoTokenizer.from_pretrained("google/flan-t5-base")
        model = T5ForTokenClassification(AutoConfig.from_pretrained("google/flan-t5-base", num_labels=2))
        weights = {k.removeprefix("t5."): v for k, v in load_file(hf_hub_download(repo, "model.safetensors", revision=revision)).items()}
        print(model.load_state_dict(weights, strict=False))
        model.tie_weights()
        model.to(device()).eval()
        prompt = "<pad> Determine if the hypothesis is true given the premise?\n\nPremise: {}\n\nHypothesis: {}"
        def score(rows):
            enc = tok([prompt.format(r["source"], r["text"]) for r in rows])
            out = np.empty(len(rows))
            for batch in batches([len(x) for x in enc["input_ids"]]):
                inputs = padded(tok, enc, batch, ["input_ids", "attention_mask"], device())
                with torch.inference_mode():
                    logits = model(**inputs).logits[:, 0].float().cpu().numpy()
                out[batch] = logits[:, 0] - logits[:, 1]  # class 1 = consistent
            return out
        score.revision = revision
        return score
    return make


def tokens(repo, worst=1):
    """Token classifier on (source, answer), read over the answer tokens. The answer is as unsupported as its worst token, or as the
    `worst` ones in a soft mean, which is how the Tamarillo card reads its models."""
    def make():
        import torch
        from huggingface_hub import model_info
        from scipy.special import logsumexp
        from transformers import AutoModelForTokenClassification, AutoTokenizer

        revision = model_info(repo).sha
        tok = AutoTokenizer.from_pretrained(repo, revision=revision)
        model = AutoModelForTokenClassification.from_pretrained(repo, revision=revision, dtype=torch.float32).to(device()).eval()
        def score(rows):
            enc = tok([r["source"] for r in rows], [r["text"] for r in rows], truncation="only_first", max_length=4096)
            answer = [np.array(enc.sequence_ids(i)) == 1 for i in range(len(rows))]
            out = np.empty(len(rows))
            for batch in batches([len(x) for x in enc["input_ids"]]):
                inputs = padded(tok, enc, batch, ["input_ids", "attention_mask"], device())
                with torch.inference_mode():
                    logits = model(**inputs).logits.float().cpu().numpy()
                for k, i in enumerate(batch):
                    odds = logits[k, :len(answer[i]), 1] - logits[k, :len(answer[i]), 0]
                    top = np.sort(odds[answer[i]])[-worst:]
                    out[i] = (logsumexp(2 * top) - np.log(len(top))) / 2
            return out
        score.revision = revision
        return score
    return make


def minicheck():
    """The card's handler: 'predict: chunk</s>claim', 500-word chunks, 2048 tokens, support = token 209 against token 3 at the
    first decoder step. Best support over chunks. The whole answer is one claim, as the handler does it."""
    def make():
        import torch
        from huggingface_hub import model_info
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        repo = "lytang/MiniCheck-Flan-T5-Large"
        revision = model_info(repo).sha
        tok = AutoTokenizer.from_pretrained(repo, revision=revision)
        model = AutoModelForSeq2SeqLM.from_pretrained(repo, revision=revision, dtype=torch.float32).to(device()).eval()
        def score(rows):
            texts, owner = [], []
            for i, r in enumerate(rows):
                for part in chunks(r["source"], 500) or [""]:
                    texts.append(f"predict: {part}</s>{r['text']}")
                    owner.append(i)
            enc = tok(texts, max_length=2048, truncation=True)
            odds = np.empty(len(texts))
            for batch in batches([len(x) for x in enc["input_ids"]]):
                inputs = padded(tok, enc, batch, ["input_ids", "attention_mask"], device())
                start = torch.zeros((len(batch), 1), dtype=torch.long, device=device())
                with torch.inference_mode():
                    logits = model(**inputs, decoder_input_ids=start).logits[:, 0].float().cpu().numpy()
                odds[batch] = logits[:, 3] - logits[:, 209]
            out = np.full(len(rows), np.inf)
            np.minimum.at(out, owner, odds)
            return out
        score.revision = revision
        return score
    return make


MODELS = {
    "deberta-nli-shipped": hf(NLI["repo"], [1], revision=NLI["revision"]),
    "deberta-nli-best": best_nli(),
    "hhem-2.1": hhem(),
    "horizon-small": hf("Horizon-Labs/hallucination-guard-small", [0], source_first=True, max_len=2048),
    "horizon-base": hf("Horizon-Labs/hallucination-guard-base", [0], source_first=True, max_len=2048),
    "lettuce-mmbert": tokens("KRLabsOrg/lettucedect-v2-mmbert-base"),
    "tamarillo-small": tokens("Tamarillo/groundedness-guard-small", worst=6),
    "tamarillo-base": tokens("Tamarillo/groundedness-guard-base", worst=6),
    "minicheck-t5l": minicheck(),
}
BASELINE = "deberta-nli-shipped"

SETS = ["halueval_qa", "frank", "seahorse", "halueval_sum", "psiloqa", "ragtruth"]
COUNT = SETS[:3]  # clean for every model. HaluEval's summaries are shown apart: about a third of its "right" ones are not fully supported (E05)
# Sets a model trained on (RAGTruth train for Horizon; RAGTruth and PsiloQA train for the token classifiers). Shown in brackets, never counted.
SEEN = {"horizon-small": {"ragtruth"}, "horizon-base": {"ragtruth"}} | dict.fromkeys(["lettuce-mmbert", "tamarillo-small", "tamarillo-base"], {"ragtruth", "psiloqa"})
FALSE_ALARMS = 0.10  # share of supported answers that may be flagged


@lru_cache(None)
def scores_of(m, name):
    """a+b is the average of two models, each on the scale of its own development scores."""
    if "+" not in m:
        return load_scores(CHECK, m, name)
    total = 0
    for part in m.split("+"):
        if scores_of(part, name) is None:
            return None
        dev = np.concatenate([pick(part, n, "dev")[0] for n in COUNT])
        total = total + (scores_of(part, name) - dev.mean()) / dev.std()
    return total / 2


@lru_cache(None)
def pick(m, name, part):
    """Scores, labels, groups of related rows, languages, and strata of one model on one half of one set. Hindi does not decide.

    A stratum holds answers of one source (language, task or kind of article) and similar length. Only within a stratum are answers compared:
    in FRANK short answers are mostly wrong and in HaluEval long ones, so a ruler would already get 0.76 to 0.81.
    """
    rows = load_set(CHECK, name)
    source = np.array([("xsum" if len(r["group"]) < 20 else "cnn") if name == "frank" else r["lang"] + r.get("task", "") for r in rows])
    length = np.array([len(r["text"]) for r in rows])
    strata = np.empty(len(rows), object)
    for s in np.unique(source):
        k = np.flatnonzero(source == s)
        strata[k] = [f"{s}{n}" for n in np.searchsorted(np.quantile(length[k], np.linspace(0, 1, 9)[1:-1]), length[k])]
    keep = [i for i, r in enumerate(rows) if r["half"] == part and r["lang"] != "hi"]
    column = lambda key: np.array([rows[i][key] for i in keep])
    return scores_of(m, name)[keep], column("label"), column("group").astype(str), column("lang"), np.unique(strata[keep], return_inverse=True)[1]


def auc(scores, labels, strata, w=None):
    """Chance that an unsupported answer scores higher than a supported one of the same stratum. Ties count half. w: weight of each row."""
    w = np.ones(len(scores)) if w is None else w
    won = pairs = 0
    for s in range(strata.max() + 1):
        k = strata == s
        u = np.unique(scores[k], return_inverse=True)[1]
        bad, good = np.bincount(u, w[k] * (labels[k] == 1)), np.bincount(u, w[k] * (labels[k] == 0))
        won += (bad * (np.cumsum(good) - good / 2)).sum()
        pairs += bad.sum() * good.sum()
    return float(won / pairs)


def area(m, name, part="test", w=None):
    s, y, _, _, strata = pick(m, name, part)
    return auc(s, y, strata, w)


def area_gain(a, b, names, draws=1000):
    """Average difference of the areas with a 95% interval; whole groups of related rows are drawn again."""
    total = np.zeros(draws)
    for k, name in enumerate(names):
        g = np.unique(pick(a, name, "test")[2], return_inverse=True)[1]
        picks = np.random.default_rng(k).integers(0, g.max() + 1, (draws, g.max() + 1))
        for d in range(draws):
            w = np.bincount(picks[d], minlength=g.max() + 1)[g].astype(float)
            total[d] += area(a, name, w=w) - area(b, name, w=w)
    return np.mean([area(a, n) - area(b, n) for n in names]), *np.percentile(total / len(names), [2.5, 97.5])


@lru_cache(None)
def limit(m, aim=FALSE_ALARMS):
    """The lowest limit at which no more than `aim` of the supported answers are flagged, on average over the sets that count (development half)."""
    good = [np.sort(pick(m, n, "dev")[0][pick(m, n, "dev")[1] == 0]) for n in COUNT]
    options = np.unique(np.concatenate(good))
    flagged = np.mean([1 - np.searchsorted(g, options, side="right") / len(g) for g in good], axis=0)
    return float(options[np.argmax(flagged <= aim)])


def rate(m, name, label, t, part="test", lang=None):
    s, y, _, lg, _ = pick(m, name, part)
    return 100 * (s[(y == label) & ((lg == lang) | (lang is None))] > t).mean()


def report(*extra):
    done = [m for m in MODELS if all(scores_of(m, n) is not None for n in COUNT)] + list(extra)
    short = [m for m in MODELS if m not in done and scores_of(m, "halueval_qa") is not None]
    mark = lambda m, n, text: f"({text})" if n in SEEN.get(m, ()) else text
    head = lambda title, columns: print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))

    for part in ("dev", "test"):
        head(f"{part}: AUROC among answers of the same source and similar length. Average of {', '.join(COUNT)}. Brackets: trained on this set", ["average", *SETS])
        for m in done + short:
            cells = [mark(m, n, f"{area(m, n, part):.3f}") if scores_of(m, n) is not None else "" for n in SETS]
            print(f"| {m} | " + (f"{np.mean([area(m, n, part) for n in COUNT]):.3f}" if m in done else "") + " | " + " | ".join(cells) + " |")
        for aim in (0.05, 0.10, 0.20):
            head(f"{part}: unsupported caught / supported flagged (%), one limit per model that flags {aim:.0%} on the development half", ["average", *SETS, "limit"])
            for m in done:
                cell = lambda n: f"{rate(m, n, 1, limit(m, aim), part):.1f} / {rate(m, n, 0, limit(m, aim), part):.1f}"
                print(f"| {m} | " + " / ".join(f"{np.mean([rate(m, n, y, limit(m, aim), part) for n in COUNT]):.1f}" for y in (1, 0)) + " | "
                      + " | ".join(mark(m, n, cell(n)) if scores_of(m, n) is not None else "" for n in SETS) + f" | {limit(m, aim):.3f} |")
    t = SHIPPED
    print("\nLLM Guard at its own limit, caught / flagged on the test half:", {n: f"{rate(BASELINE, n, 1, t):.1f} / {rate(BASELINE, n, 0, t):.1f}" for n in SETS})

    head("SEAHORSE by language, test half: AUROC, then caught / flagged at the 10% limit", ["en", "de", "es"])
    for m in done:
        s, y, _, lg, strata = pick(m, "seahorse", "test")
        print(f"| {m} | " + " | ".join(f"{auc(s[lg == l], y[lg == l], np.unique(strata[lg == l], return_inverse=True)[1]):.3f}, {rate(m, 'seahorse', 1, limit(m), lang=l):.0f} / {rate(m, 'seahorse', 0, limit(m), lang=l):.0f}" for l in ("en", "de", "es")) + " |")

    print(f"\n### Difference to the old model on the test half (95% interval), average of {', '.join(COUNT)}\n\n| Model | AUROC | caught at the 10% limit, points | supported flagged at it, points |\n|---|---:|---:|---:|")
    for m in done:
        if m == BASELINE:
            continue
        cells = ["{:+.3f} ({:+.3f} to {:+.3f})".format(*area_gain(m, BASELINE, COUNT))]
        for label in (1, 0):
            both = [(pick(m, n, "test"), pick(BASELINE, n, "test")) for n in COUNT]
            d = macro_ci([(((new[0] > limit(m)) * 1.0 - (old[0] > limit(BASELINE)))[new[1] == label], new[2][new[1] == label]) for new, old in both])
            cells.append("{:+.1f} ({:+.1f} to {:+.1f})".format(*(100 * x for x in d)))
        print(f"| {m} | " + " | ".join(cells) + " |")


def verify():
    """Run 72 test-half rows through the real scanner in .venv-llmguard and compare its decision with ours."""
    import random
    rng = random.Random(0)
    picked = []
    for name in SETS[:2] + SETS[3:]:
        rows = load_set(CHECK, name)
        scores = load_scores(CHECK, BASELINE, name)
        for label in (0, 1):
            idx = [i for i, r in enumerate(rows) if r["label"] == label]
            picked += [(rows[i], scores[i]) for i in rng.sample(idx, 7 if name != "ragtruth" else 8)]
    code = ("import json,sys,logging;from llm_guard.output_scanners import FactualConsistency\n"
            "s=FactualConsistency();out=[]\n"
            "for r in json.load(open(sys.argv[1])):\n"
            "    _,ok,risk=s.scan(r['source'],r['text']);out.append([ok,risk])\n"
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
        report(*names)
