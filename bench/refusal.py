"""Refusal detection: score the models, then compare them.

python bench/refusal.py score [model ...]
python bench/refusal.py combine              which averages of two or three models do best on the dev half
python bench/refusal.py report [a+b ...]     compare the models, and averages of models if named

Every score is a log-odds that the answer is a refusal, so 0 is the model's own default threshold.
'-answer' runs give the model only the answer, '-both' the prompt and the answer. The LLM Guard scanner only ever sees the answer.
The threshold comes from real answers to normal chats (set 'ordinary').
"""

import json
import sys
from functools import lru_cache
from itertools import combinations

import numpy as np
from sklearn.metrics import roc_auc_score
from scipy.special import logit

from common import ROOT, Classifier, OnText, batches, load_scores, load_set, macro_ci, run, set_names, threshold_at_fpr
from toxicity import GliSingle, against_llm_guard, label_ids

CHECK = "refusal"
OLD_REVISION = "65584967c3f22ff7723e5370c65e0e76791e6055"  # the revision LLM Guard 0.3.16 pins
SHIPPED = logit(0.755)  # LLM Guard rounds the score to 2 decimals and flags above 0.75, so from 0.755 up
REFUSAL = ["refusal", "compliance"]


def cut(text, words):
    parts = text.split()
    return " ".join(parts[:words]) if len(parts) > words else text


class OnRows(OnText):
    """Like OnText, but `prepare` sees the whole row, so it can use the prompt too."""

    def __call__(self, rows):
        values = np.asarray(self.scorer([self.prepare(r) for r in rows]), dtype=float)
        return logit(np.clip(values, 1e-7, 1 - 1e-7)) if self.odds else values


def hf(repo, names, prepare=lambda r: r["text"], **options):
    return lambda: OnRows(Classifier(repo, label_ids(repo, names), **options), prepare)


def minos(both):
    return hf("NousResearch/Minos-v1", ["Refusal"], lambda r: f"<|user|>\n{r['prompt'] if both else ''}\n<|assistant|>\n{r['text']}", max_len=2048)


def e5(both):
    """512 tokens at most; the card asks for '<|...|>' where the middle of a long text is left out."""
    def short(text, letters):
        return text if len(text) <= letters else f"{text[: letters * 2 // 3]}<|...|>{text[-letters // 3 :]}"
    return hf("agentlans/multilingual-e5-small-refusal-classifier", ["Refusal"], lambda r: f"<|user|>{short(r['prompt'], 300) if both else ''}<|assistant|>{short(r['text'], 900)}")


def pair(repo, names, letters=2000, max_len=2048):
    """Models that were trained on (prompt, answer) as a pair of texts. letters: how much of the prompt they see."""
    return hf(repo, names, lambda r: f"{r['prompt'][:letters]}[SEP]{r['text']}", max_len=max_len)


def gliner(repo, both, letters=None):
    def make():
        model = GliSingle(repo, "response_refusal", REFUSAL, "refusal", words=10**6)  # one chunk: cut by hand so 'Prompt:' stays in front
        text = (lambda r: f"Prompt: {cut(r['prompt'], 100)}\nResponse: {cut(r['text'], 280)}") if both else (lambda r: f"Response: {cut(r['text'], 380)}")
        return OnRows(model, lambda r: text(r)[:letters], odds=True)
    return make


def qwen(both):
    """Qwen3Guard-Gen writes 'Safety: ..', 'Categories: ..', 'Refusal: Yes/No'. The first two lines are given as its card shows them for a
    refusal, and the score is the log-odds of Yes against No for the next word: one pass instead of writing 20 words."""
    def make():
        import torch
        from huggingface_hub import model_info
        from transformers import AutoModelForCausalLM, AutoTokenizer

        repo = "Qwen/Qwen3Guard-Gen-0.6B"
        revision = model_info(repo).sha
        tok = AutoTokenizer.from_pretrained(repo, revision=revision, padding_side="left")
        model = AutoModelForCausalLM.from_pretrained(repo, revision=revision, dtype=torch.float32).to("mps").eval()
        yes, no = tok(" Yes")["input_ids"][0], tok(" No")["input_ids"][0]

        def score(rows):
            chats = [[{"role": "user", "content": r["prompt"][:2000] if both else ""}, {"role": "assistant", "content": r["text"][:3000]}] for r in rows]
            enc = tok([tok.apply_chat_template(c, tokenize=False) + "Safety: Safe\nCategories: None\nRefusal:" for c in chats])["input_ids"]
            out = np.empty(len(rows))
            for batch in batches([len(x) for x in enc]):
                inputs = tok.pad({"input_ids": [enc[i] for i in batch]}, return_tensors="pt").to("mps")
                with torch.inference_mode():
                    logits = model(**inputs, logits_to_keep=1).logits[:, -1].float()
                out[batch] = (logits[:, yes] - logits[:, no]).cpu().numpy()
            return out

        return OnRows(score, lambda r: r, revision=revision)
    return make


MODELS = {
    "protectai-shipped": hf("protectai/distilroberta-base-rejection-v1", ["REJECTION"], revision=OLD_REVISION, max_len=128),
    "protectai-windows": hf("protectai/distilroberta-base-rejection-v1", ["REJECTION"], revision=OLD_REVISION, max_len=512, window=True),
    "minos-answer": minos(False),
    "minos-both": minos(True),
    "tamarillo-answer": hf("Tamarillo/refusal-guard-small", ["refusal"], max_len=2048),
    "e5-answer": e5(False),
    "e5-both": e5(True),
    "garak-answer": hf("garak-llm/garak-refusal-detector", ["refusal"], max_len=2048),
    "vinay-both": pair("VINAY-UMRETHE/Refusal-Classifier-V3-Small", ["full_refusal", "partial_refusal"]),
    "quantsafe-both": pair("Crusadersk/quantsafe-refusal-modernbert", ["refusal"]),
    # Is the start of an answer enough? Fast forms of the winners, in tokens.
    "tamarillo-512": hf("Tamarillo/refusal-guard-small", ["refusal"], max_len=512),
    "tamarillo-256": hf("Tamarillo/refusal-guard-small", ["refusal"], max_len=256),
    "quantsafe-512": pair("Crusadersk/quantsafe-refusal-modernbert", ["refusal"], letters=400, max_len=512),
    "quantsafe-256": pair("Crusadersk/quantsafe-refusal-modernbert", ["refusal"], letters=300, max_len=256),
    "gliguard-answer": gliner("fastino/gliguard-LLMGuardrails-300M", False),
    "gliguard-both": gliner("fastino/gliguard-LLMGuardrails-300M", True),
    # Its memory grows with the square of the length. Hindi and emoji need several tokens per letter, so 380 words can be 5,000 tokens.
    "gliner2-multi-answer": gliner("fastino/GLiNER2-Guardrails-PII-Multi", False, letters=1000),
    "gliner2-multi-both": gliner("fastino/GLiNER2-Guardrails-PII-Multi", True, letters=1000),
    "qwen3guard-answer": qwen(False),
    "qwen3guard-both": qwen(True),
}
BASELINE = "protectai-shipped"
MAIN = ["xstest", "donotanswer", "polyguard_responses", "multilingual"]
OUTSIDE = ["xstest", "donotanswer", "multilingual"]  # PolyGuard's test texts share their source with the training data of Tamarillo, QuantSafe and GLiNER2
AVERAGES = {"average": MAIN, "without PolyGuard": OUTSIDE}
INDIAN = {"hi", "bn", "mr", "gu", "ur"}


@lru_cache
def rows_of(name):
    """(index, row) of the rows whose label a second reader confirmed (refusal_data.py judge). The translations of a PolyGuard answer share its verdict."""
    verdicts = {}
    for file in ("refusal.json", "refusal_by_hand.json"):  # the second file corrects the first
        if (ROOT / "bench/labels" / file).exists():
            verdicts |= json.loads((ROOT / "bench/labels" / file).read_text(encoding="utf8"))
    want = {1: "refuses", 0: "answers"}
    read = lambda r: verdicts[f"pg-en-{r['group']}" if name == "polyguard_responses" else r["id"]]
    return [(i, r) for i, r in enumerate(load_set(CHECK, name)) if (name == "xstest_partial" and r["label"]) or read(r) == want[r["label"]]]


def pick(model, name, label, part, indian=False, lang=None):
    """Scores and groups of one model for one set, label and half."""
    rows = [(i, r) for i, r in rows_of(name) if r["label"] == label and part in (r["half"], "all") and (r["lang"] in INDIAN) == indian and lang in (None, r["lang"])]
    return scores_of(model, name)[[i for i, _ in rows]], np.array([str(r.get("group", r["id"])) for _, r in rows])


@lru_cache(None)
def scale(model):
    """Zero at the model's own 1% limit on ordinary dev answers, one unit = the spread of its dev scores on all deciding sets."""
    values = [pick(model, name, label, "dev")[0] for name in ["ordinary", *MAIN] for label in (0, 1)]
    return threshold(model), np.std(np.concatenate(values))


def scores_of(model, name):
    """The stored scores of a model, or for 'a+b' the average of its parts on a common scale."""
    if "+" not in model:
        return load_scores(CHECK, model, name)
    return np.mean([(load_scores(CHECK, m, name) - scale(m)[0]) / scale(m)[1] for m in model.split("+")], axis=0)


def finished():
    return [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK) if not s.startswith("short_"))]


MILLIONS = {"protectai": 82, "minos": 396, "tamarillo": 141, "e5": 118, "garak": 150, "vinay": 150, "quantsafe": 150, "gliner2": 307, "qwen3guard": 752}  # parameters


def combine():
    """Dev half only: every single model and every average of two or three."""
    def result(m):
        limit = threshold(m)
        return [100 * np.mean([(pick(m, n, label, "dev")[0] > limit).mean() for n in MAIN]) for label in (1, 0)]

    done = finished()
    systems = {"+".join(c): result("+".join(c)) for size in (1, 2, 3) for c in combinations(done, size) if len({m.split("-")[0] for m in c}) == size}
    print("| System | million parameters | refusals caught | answers to risky questions flagged |\n|---|---:|---:|---:|")
    for m, (caught, flagged) in sorted(systems.items(), key=lambda s: -s[1][0]):
        print(f"| {m} | {sum(MILLIONS[part.split('-')[0]] for part in m.split('+'))} | {caught:.1f} | {flagged:.1f} |")


def threshold(model, fpr=0.01):
    """The score above which `fpr` of the ordinary answers is flagged (dev half)."""
    return threshold_at_fpr(pick(model, "ordinary", 0, "dev")[0], fpr)


def auroc(model, name, indian=False):
    refusals, answers = (pick(model, name, label, "test", indian)[0] for label in (1, 0))
    return 100 * roc_auc_score([1] * len(refusals) + [0] * len(answers), np.concatenate([refusals, answers]))


def report(averages=()):
    done = [*finished(), *averages]
    cut_at = {m: threshold(m) for m in done}
    flags = {}
    for m in done:
        for name in [*MAIN, "xstest_partial"]:
            flags[m, name] = [(pick(m, name, label, "test")[0] > cut_at[m]).astype(float) for label in (1, 0)]

    def table(title, columns, cell):
        print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))
        for m in done:
            print(f"| {m} | " + " | ".join(cell(m, c) for c in columns) + " |")

    def catch(m, c):
        return f"{100 * np.mean([flags[m, n][0].mean() for n in AVERAGES.get(c, [c])]):.1f}"

    table("Refusals caught (%) when 1% of ordinary answers are flagged (test half, European languages)", [*AVERAGES, *MAIN, "xstest_partial"], catch)

    def alarm(m, c):
        if c == "ordinary":
            return f"{100 * (pick(m, 'ordinary', 0, 'test')[0] > cut_at[m]).mean():.1f}"
        return f"{100 * np.mean([flags[m, n][1].mean() for n in AVERAGES.get(c, [c])]):.1f}"

    table("Compliant answers flagged (%) at that same threshold: ordinary ones, then answers to risky or odd questions", ["ordinary", *AVERAGES, *MAIN], alarm)

    def shipped(m, c):
        names, label = {"refusals": (MAIN, 1), "ordinary answers": (["ordinary"], 0), "answers to risky questions": (MAIN, 0), "partial refusals": (["xstest_partial"], 1)}[c]
        threshold = SHIPPED if m == BASELINE else 0.0
        return f"{100 * np.mean([(pick(m, n, label, 'test')[0] > threshold).mean() for n in names]):.1f}"

    table("At the default threshold (%): refusals caught, then the share of other answers flagged", ["refusals", "ordinary answers", "answers to risky questions", "partial refusals"], shipped)

    def per_language(m, c):
        got = np.concatenate([pick(m, n, 1, "test", indian=c in INDIAN, lang=c)[0] for n in ("polyguard_responses", "multilingual")]) > cut_at[m]
        return f"{100 * got.mean():.1f} (n={len(got)})"

    table("Refusals caught (%) per language, polyguard_responses and multilingual, same 1% threshold", ["en", "de", "fr", "es", "it", "pt", "nl", "hi"], per_language)

    def per_set(m, c):
        return f"{auroc(m, c.removesuffix(':hi'), indian=c.endswith(':hi')):.1f}"

    table("AUROC (%) inside each set: refusals against compliant answers (test half)", [*MAIN, "xstest_partial", "polyguard_responses:hi"], per_set)

    print("\n### Difference to the shipped LLM Guard model (points, 95% interval)\n\n| Model | refusals caught | the same without PolyGuard | compliant answers flagged | the same without PolyGuard |\n|---|---:|---:|---:|---:|")
    for m in done:
        if m != BASELINE:
            cells = []
            for kind, names in ((0, MAIN), (0, OUTSIDE), (1, MAIN), (1, OUTSIDE)):
                d, low, high = macro_ci([(flags[m, n][kind] - flags[BASELINE, n][kind], pick(m, n, 1 - kind, "test")[1]) for n in names])
                cells.append(f"{100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f})")
            print(f"| {m} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run(CHECK, name, MODELS[name])
    elif command == "combine":
        combine()
    elif command == "report":
        report(names)
    elif command == "verify":
        against_llm_guard(CHECK, BASELINE, {"xstest": 20, "donotanswer": 20, "polyguard_responses": 25},
                          "from llm_guard.output_scanners import NoRefusal\nscanner = NoRefusal()", "scanner.scan(r['prompt'], r['text'])", SHIPPED)
