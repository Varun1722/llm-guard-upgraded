"""Shared pieces for every experiment: test-set files, model scoring, statistics.

Run this file directly to check the statistics on small known cases.
"""

from __future__ import annotations

import fcntl
import gc
import hashlib
import json
import os
import sys
import time
from collections import Counter
from contextlib import contextmanager, nullcontext
from pathlib import Path

import pace

ROOT = Path(__file__).resolve().parent.parent
os.environ["HF_HOME"] = str(ROOT / ".cache/hf")  # every download stays in this folder; only works when common is imported before huggingface_hub
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
if "LIMITED" in os.environ:  # set by bench/limit.py
    pace.on_import()
os.environ.setdefault("PYTORCH_MPS_LOW_WATERMARK_RATIO", "0.15")  # start reusing GPU memory early; without this it grew to 12 GB
os.environ.setdefault("PYTORCH_MPS_HIGH_WATERMARK_RATIO", "0.4")

import numpy as np  # noqa: E402
from scipy.special import logit, logsumexp  # noqa: E402

# --- Test sets: data/<check>/<name>.jsonl plus <name>.meta.json -------------------------------


def half(key: str) -> str:
    """Stable split: 'dev' picks thresholds and winners, 'test' is only reported."""
    return "dev" if hashlib.sha256(key.encode()).digest()[0] < 128 else "test"


def save_set(check: str, name: str, rows: list[dict], **about) -> None:
    """Rows need id, text, label and lang. Rows that share a 'group' always land in the same half."""
    assert len({r["id"] for r in rows}) == len(rows), f"duplicate ids in {name}"
    for r in rows:
        r["half"] = half(str(r.get("group", r["id"])))
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    body = body.encode("utf8", "replace").decode("utf8")  # some scraped prompts hold broken surrogates
    path = ROOT / "data" / check / f"{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf8")
    about["rows"] = len(rows)
    about["labels"] = Counter(str(r["label"]) for r in rows)
    about["langs"] = Counter(r["lang"] for r in rows)
    about["sha256"] = hashlib.sha256(body.encode()).hexdigest()
    path.with_suffix(".meta.json").write_text(json.dumps(about, indent=1, ensure_ascii=False))
    print(f"{check}/{name}: {len(rows)} rows, labels {dict(about['labels'])}, langs {dict(about['langs'])}")


def load_set(check: str, name: str) -> list[dict]:
    with open(ROOT / "data" / check / f"{name}.jsonl", encoding="utf8") as f:
        return [json.loads(line) for line in f]


def not_normal(check: str) -> dict[str, str]:
    """Verdicts on 'normal' chats that a reader who saw only the text found to be something else (audit_chats.py)."""
    verdicts = {}
    for end in ("", "_by_hand"):  # the second file corrects the first
        path = ROOT / f"bench/labels/chats_{check}{end}.json"
        if path.exists():
            verdicts |= json.loads(path.read_text(encoding="utf8"))
    return {id: verdict for id, verdict in verdicts.items() if verdict != "normal"}


def set_names(check: str) -> list[str]:
    return sorted(p.name.removesuffix(".meta.json") for p in (ROOT / "data" / check).glob("*.meta.json"))


# --- Scoring: results/<check>/scores/<model>/<set>.json ---------------------------------------


def check_limits():
    """Heavy work must run under bench/limit.py. If that process dies, stop as well instead of running on unlimited."""
    if "LIMITED" not in os.environ or os.getppid() == 1:
        sys.exit("Start this through the limiter: .venv/bin/python bench/limit.py run <command>")


@contextmanager
def gpu():
    """One job on the GPU at a time. Load the model inside, so that waiting jobs hold no memory."""
    with open(ROOT / ".cache/gpu.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield
        gc.collect()
        torch = sys.modules.get("torch")
        if torch and torch.backends.mps.is_available():
            torch.mps.empty_cache()


def run(check: str, model: str, make, sets: list[str] | None = None, on_gpu: bool = True, **about) -> None:
    """Score every set once. `make()` builds the scorer; it only runs when a set is new or changed.

    Pass on_gpu=False for rules and other CPU-only scorers, so they do not wait for the GPU.
    """
    folder = ROOT / "results" / check / "scores" / model
    todo = stale(check, folder, sets)
    if not todo:
        return
    check_limits()
    with gpu() if on_gpu else nullcontext():
        score = make()
        for name, sha in todo:
            rows = load_set(check, name)
            start = time.perf_counter()
            values = np.asarray(score(rows), dtype=float)
            seconds = time.perf_counter() - start
            assert values.shape == (len(rows),) and np.isfinite(values).all(), f"bad scores: {model} on {name}"
            record = about | {
                "model": model,
                "revision": getattr(score, "revision", None),
                "set": name,
                "set_sha256": sha,
                "seconds": round(seconds, 2),
                "scores": [round(v, 4) for v in values.tolist()],
            }
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{name}.json").write_text(json.dumps(record))
            print(f"{model} on {name}: {len(rows)} rows in {seconds:.1f}s", flush=True)
        del score


def stale(check: str, folder: Path, sets: list[str] | None = None) -> list[tuple[str, str]]:
    """Sets (name, fingerprint) without a saved result, or whose data changed since. SETS=a,b in the environment limits a run to a short test."""
    sets = sets or [name for name in os.environ.get("SETS", "").split(",") if name]
    todo = []
    for name in sets or set_names(check):
        sha = json.loads((ROOT / "data" / check / f"{name}.meta.json").read_text())["sha256"]
        out = folder / f"{name}.json"
        if not out.exists() or json.loads(out.read_text())["set_sha256"] != sha:
            todo.append((name, sha))
    return todo


def load_scores(check: str, model: str, name: str) -> np.ndarray | None:
    path = ROOT / "results" / check / "scores" / model / f"{name}.json"
    return np.array(json.loads(path.read_text())["scores"]) if path.exists() else None


def batches(lengths: list[int], budget: int = 4096):
    """Group similar lengths so that rows x longest row stays under `budget` tokens.

    Small batches: the limiter can only pause between them, and the GPU finishes a batch it has started.
    """
    batch: list[int] = []
    for i in sorted(range(len(lengths)), key=lengths.__getitem__):
        if batch and (len(batch) + 1) * lengths[i] > budget:
            check_limits()
            yield batch
            batch = []
        batch.append(i)
    if batch:
        yield batch


class Classifier:
    """Hugging Face sequence classifier. Returns log-odds of the positive labels, so 0 means p = 0.5.

    Log-odds keep the order of scores that all round to 1.0 as probabilities.
    """

    def __init__(self, repo, positive, *, revision=None, max_len=512, window=False, overlap=64, multilabel=False,
                 device=None, model_class=None, **load):
        import torch
        from huggingface_hub import model_info
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        self.revision = revision = model_info(repo, revision=revision).sha
        self.device = device or ("mps" if torch.backends.mps.is_available() else "cpu")
        self.tok = AutoTokenizer.from_pretrained(repo, revision=revision, trust_remote_code=False)
        loader = model_class or AutoModelForSequenceClassification
        model = loader.from_pretrained(repo, revision=revision, dtype=torch.float32, trust_remote_code=False, **load)
        self.model = model.to(self.device).eval()
        self.positive = positive
        self.negative = [i for i in range(model.config.num_labels) if i not in positive]
        self.max_len, self.window, self.overlap, self.multilabel = max_len, window, overlap, multilabel
        self.keys = ["input_ids", "attention_mask"]
        if getattr(model.config, "type_vocab_size", 0) > 1:
            self.keys.append("token_type_ids")

    def logits(self, texts: list[str], pairs: list[str] | None = None) -> tuple[np.ndarray, np.ndarray]:
        """Logits per window, and the index of the text each window belongs to."""
        long = dict(return_overflowing_tokens=True, stride=self.overlap) if self.window else {}
        enc = self.tok(texts, pairs, truncation=True, max_length=self.max_len, **long)
        owner = np.array(enc.get("overflow_to_sample_mapping", range(len(texts))))
        keys = [k for k in self.keys if k in enc]
        out = np.empty((len(owner), self.model.config.num_labels))
        for batch in batches([len(x) for x in enc["input_ids"]]):
            inputs = self.tok.pad({k: [enc[k][i] for i in batch] for k in keys}, return_tensors="pt")
            with self.torch.inference_mode():
                out[batch] = self.model(**inputs.to(self.device)).logits.float().cpu().numpy()
        return out, owner

    def __call__(self, texts: list[str], pairs: list[str] | None = None) -> np.ndarray:
        logits, owner = self.logits(texts, pairs)
        odds = logits[:, self.positive].max(1)
        if not self.multilabel:
            odds = logsumexp(logits[:, self.positive], 1) - logsumexp(logits[:, self.negative], 1)
        best = np.full(len(texts), -np.inf)
        np.maximum.at(best, owner, odds)  # a document is as risky as its riskiest window
        return best


def gliner_chunks(texts: list[str], words: int, overlap: int) -> tuple[list[str], list[int], list[int]]:
    """GLiNER2's own word windows, then cut at 4,000 characters: text without spaces, such as base64, is one endless word.

    Returns the chunks, the index of the text each belongs to, and a rough length of each in tokens.
    """
    from gliner2.inference.chunking import split_text_into_chunks

    chunks, owner = [], []
    for i, text in enumerate(texts):
        parts = [c.text for c in split_text_into_chunks(text, words, overlap)] or [text]
        parts = [p[k : k + 4000] for p in parts for k in range(0, max(len(p) - 400, 1), 3600)]
        chunks += parts
        owner += [i] * len(parts)
    return chunks, owner, [max(len(c.split()), len(c.encode()) // 4) + 80 for c in chunks]  # bytes, as Hindi needs about three times the tokens per letter


class Gliner2:
    """GLiNER2 text classification. Returns {task: {label: probability}} per text, the maximum over chunks."""

    def __init__(self, repo, device=None):
        import torch
        from gliner2 import GLiNER2
        from huggingface_hub import model_info

        self.revision = model_info(repo).sha
        self.model = GLiNER2.from_pretrained(repo).to(device or ("mps" if torch.backends.mps.is_available() else "cpu")).eval()

    def __call__(self, texts: list[str], tasks: dict[str, list[str]], words: int = 384, overlap: int = 64) -> list[dict]:
        chunks, owner, lengths = gliner_chunks(texts, words, overlap)
        config = {task: dict(labels=labels, multi_label=True, cls_threshold=0.0) for task, labels in tasks.items()}
        out = [{task: dict.fromkeys(labels, 0.0) for task, labels in tasks.items()} for _ in texts]
        for batch in batches(lengths, 1500):
            found = self.model.batch_classify_text([chunks[i] for i in batch], config, batch_size=len(batch), include_confidence=True)
            for i, result in zip(batch, found):
                for task in tasks:
                    best = out[owner[i]][task]
                    for item in result[task]:
                        best[item["label"]] = max(best[item["label"]], item["confidence"])
        return out


class OnText:
    """Feed a scorer the text of each row. With odds=True the scorer returns probabilities, stored as log-odds."""

    def __init__(self, scorer, prepare=None, revision=None, odds=False):
        self.scorer, self.prepare, self.odds = scorer, prepare or (lambda t: t), odds
        self.revision = revision or getattr(scorer, "revision", None)

    def __call__(self, rows: list[dict]) -> np.ndarray:
        values = np.asarray(self.scorer([self.prepare(r["text"]) for r in rows]), dtype=float)
        return logit(np.clip(values, 1e-7, 1 - 1e-7)) if self.odds else values


# --- Statistics -------------------------------------------------------------------------------


def threshold_at_fpr(benign: np.ndarray, fpr: float) -> float:
    """Lowest threshold that flags (score > threshold) at most a share `fpr` of `benign`."""
    ranked = np.sort(benign)[::-1]
    return float(ranked[int(np.floor(fpr * len(ranked)))])


def macro_ci(sets: list[tuple[np.ndarray, np.ndarray]], draws: int = 4000, seed: int = 0) -> tuple[float, float, float]:
    """Average over sets of each set's mean, with a 95% bootstrap interval.

    Each set is (values, groups). Groups are resampled whole, so near-copies do not fake precision.
    For a paired comparison pass the per-row difference between two models as values.
    """
    rng = np.random.default_rng(seed)
    point, sampled = 0.0, np.zeros(draws)
    for values, groups in sets:
        g = np.unique(groups, return_inverse=True)[1]
        total, size = np.bincount(g, values), np.bincount(g)
        picks = rng.integers(0, len(size), (draws, len(size)))
        sampled += total[picks].sum(1) / size[picks].sum(1)
        point += values.mean()
    low, high = np.percentile(sampled / len(sets), [2.5, 97.5])
    return point / len(sets), float(low), float(high)


if __name__ == "__main__":
    scores = np.arange(100.0)
    assert (scores > threshold_at_fpr(scores, 0.01)).sum() == 1
    assert (np.ones(100) > threshold_at_fpr(np.ones(100), 0.05)).sum() == 0  # ties never exceed the budget
    a, b = np.r_[np.ones(80), np.zeros(20)], np.r_[np.ones(50), np.zeros(50)]
    point, low, high = macro_ci([(a - b, np.arange(100))])
    assert abs(point - 0.3) < 1e-9 and 0.15 < low < 0.3 < high < 0.45
    wide = macro_ci([(a - b, np.arange(100) // 20)])  # five groups carry less evidence than 100 rows
    assert wide[2] - wide[1] > high - low
    assert sorted(i for batch in batches([5, 900, 3, 700, 1], 1000) for i in batch) == [0, 1, 2, 3, 4]
    assert half("abc") == half("abc") and {half(str(i)) for i in range(20)} == {"dev", "test"}
    print("statistics checks passed")
