"""Models that find pieces of text, such as names or phone numbers.

Predictions are stored per row as [start, end, type, score] in results/<check>/spans/<model>/<set>.json.
"""

from __future__ import annotations

import json
import re
import time
from contextlib import nullcontext

from common import ROOT, batches, check_limits, gpu, load_set, stale

import numpy as np


def run_spans(check, model, make, sets=None, on_gpu=True):
    """Like common.run, for span predictions."""
    folder = ROOT / "results" / check / "spans" / model
    todo = stale(check, folder, sets)
    if not todo:
        return
    check_limits()
    with gpu() if on_gpu else nullcontext():
        find = make()
        for name, sha in todo:
            rows = load_set(check, name)
            start = time.perf_counter()
            found = find([r["text"] for r in rows])
            seconds = time.perf_counter() - start
            assert len(found) == len(rows)
            spans = [[[s, e, t, round(float(p), 4)] for s, e, t, p in row] for row in found]
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{name}.json").write_text(json.dumps(dict(model=model, revision=getattr(find, "revision", None), set=name, set_sha256=sha, seconds=round(seconds, 2), spans=spans)))
            print(f"{model} on {name}: {len(rows)} rows in {seconds:.1f}s", flush=True)
        del find


def load_spans(check, model, name):
    path = ROOT / "results" / check / "spans" / model / f"{name}.json"
    return json.loads(path.read_text())["spans"] if path.exists() else None


class TokenTagger:
    """Token classifier. Every token with at least `floor` probability for a type is kept, so any threshold can be tried later."""

    def __init__(self, repo, kinds, max_len=512, overlap=128, floor=0.05):
        import torch
        from huggingface_hub import model_info
        from transformers import AutoModelForTokenClassification, AutoTokenizer

        self.torch = torch
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.revision = model_info(repo).sha
        self.tok = AutoTokenizer.from_pretrained(repo, revision=self.revision, trust_remote_code=False)
        model = AutoModelForTokenClassification.from_pretrained(repo, revision=self.revision, dtype=torch.float32, trust_remote_code=False)
        self.model = model.to(self.device).eval()
        names = [re.sub(r"^[BIES]-", "", model.config.id2label[i]) for i in range(model.config.num_labels)]
        unknown = {n for n in names if n != "O"} - set(kinds)
        assert not unknown, f"{repo}: labels without a mapping: {sorted(unknown)}"
        self.types = sorted({kinds[n] for n in names if n != "O"})
        self.columns = [[i for i, n in enumerate(names) if n != "O" and kinds[n] == t] for t in self.types]
        self.max_len, self.overlap, self.floor = max_len, overlap, floor

    def __call__(self, texts):
        enc = self.tok(texts, truncation=True, max_length=self.max_len, stride=self.overlap, return_overflowing_tokens=True, return_offsets_mapping=True)
        found = [{} for _ in texts]
        for batch in batches([len(x) for x in enc["input_ids"]]):
            inputs = self.tok.pad({k: [enc[k][i] for i in batch] for k in ("input_ids", "attention_mask")}, return_tensors="pt")
            with self.torch.inference_mode():
                probs = self.model(**inputs.to(self.device)).logits.float().softmax(-1).cpu().numpy()
            for i, p in zip(batch, probs):
                offsets = enc["offset_mapping"][i]
                by_type = np.stack([p[: len(offsets), c].sum(-1) for c in self.columns], -1)
                best = by_type.argmax(-1)
                for k, (start, end) in enumerate(offsets):
                    edge = min(k, len(offsets) - 1 - k)  # where windows overlap, trust the one with more context around the token
                    seen = found[enc["overflow_to_sample_mapping"][i]]
                    if end > start and edge > seen.get((start, end), (-1,))[0]:
                        seen[start, end] = edge, self.types[best[k]], by_type[k, best[k]]
        return [[(s, e, t, p) for (s, e), (_, t, p) in sorted(seen.items()) if p >= self.floor] for seen in found]


class Tracer(TokenTagger):
    """perplexity-ai/PII-Tracer in stock classes: Qwen3 reading in both directions, and a linear layer with BIES tags. Its own code is not run."""

    def __init__(self, repo, kinds, max_len=2048, overlap=256, floor=0.005):
        import torch
        from huggingface_hub import hf_hub_download, model_info
        from safetensors.torch import load_file
        from transformers import AutoTokenizer, Qwen3Config, Qwen3Model
        from types import SimpleNamespace

        self.torch, self.revision = torch, model_info(repo).sha
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        get = lambda file: hf_hub_download(repo, file, revision=self.revision)
        config = Qwen3Config.from_dict(json.load(open(get("config.json")))["backbone"])
        config.is_causal, config._attn_implementation = False, "sdpa"
        weights = {k: v.float() for k, v in load_file(get("model.safetensors")).items()}
        body, head = Qwen3Model(config).float(), torch.nn.Linear(config.hidden_size, 37)
        body.load_state_dict({k.removeprefix("backbone."): v for k, v in weights.items() if k.startswith("backbone.")})
        head.load_state_dict({k.removeprefix("token_cls_head."): v for k, v in weights.items() if k.startswith("token_cls_head.")})
        body, head = body.to(self.device).eval(), head.to(self.device)
        self.model = lambda **inputs: SimpleNamespace(logits=head(body(**inputs).last_hidden_state))
        self.tok = AutoTokenizer.from_pretrained(repo, revision=self.revision, trust_remote_code=False, config=config)
        names = ["private_person", "private_email", "private_phone", "private_address", "private_url", "private_date", "account_number", "secret", "other_pii"]
        self.types = sorted({kinds[n] for n in names})
        self.columns = [[1 + 4 * i + j for i, n in enumerate(names) if kinds[n] == t for j in range(4)] for t in self.types]
        self.max_len, self.overlap, self.floor = max_len, overlap, floor


class GlinerSpans:
    """GLiNER2 and GLiNER2.5 entity extraction. `labels` maps the names given to the model to shared types."""

    def __init__(self, repo, labels, floor=0.1, words=384, overlap=64):
        import torch
        from gliner2 import AutoExtractor
        from huggingface_hub import model_info

        self.revision = model_info(repo).sha
        self.model = AutoExtractor.from_pretrained(repo).to("mps" if torch.backends.mps.is_available() else "cpu").eval()
        self.labels, self.floor, self.words, self.overlap = labels, floor, words, overlap

    def __call__(self, texts):
        found = [[] for _ in texts]
        for batch in batches([max(len(t.split()), len(t.encode()) // 4) + 100 for t in texts], 1500):
            results = self.model.batch_extract_entities_long([texts[i] for i in batch], list(self.labels), chunk_size=self.words, chunk_overlap=self.overlap,
                                                             batch_size=2, threshold=self.floor, include_confidence=True, include_spans=True)
            for i, result in zip(batch, results):
                found[i] = [(x["start"], x["end"], self.labels[label], x["confidence"]) for label, items in result["entities"].items() for x in items]
        return found


# --- Grading ----------------------------------------------------------------------------------


def merge(text, spans, threshold, types):
    """Spans above the threshold as (start, end), joined when only spaces separate them, and widened to whole words."""
    out = []
    for start, end, kind, score in sorted(spans):
        if score < threshold or kind not in types:
            continue
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        while start > 0 and text[start - 1].isalnum() and text[start].isalnum():
            start -= 1
        while end < len(text) and text[end].isalnum() and text[end - 1].isalnum():
            end += 1
        if start < end and out and not text[out[-1][1] : start].strip():
            out[-1][1] = max(out[-1][1], end)
        elif start < end:
            out.append([start, end])
    return out


def grade(rows, predictions, threshold, wanted, types):
    """Per row: items to hide, items hidden, spans predicted, spans that hit labelled text.

    An item counts as hidden when at least 90% of it is covered, whatever type the model gave it.
    A predicted span is right when at least half of it is labelled text of any type.
    """
    out = np.zeros((len(rows), 4))
    for i, (r, predicted) in enumerate(zip(rows, predictions)):
        spans = merge(r["text"], predicted, threshold, types)
        covered, labelled = np.zeros(len(r["text"]), bool), np.zeros(len(r["text"]), bool)
        for s, e in spans:
            covered[s:e] = True
        for s, e, _ in r["spans"]:
            labelled[s:e] = True
        items = [(s, e) for s, e, t in r["spans"] if t in wanted]
        out[i] = len(items), sum(covered[s:e].mean() >= 0.9 for s, e in items), len(spans), sum(labelled[s:e].mean() >= 0.5 for s, e in spans)
    return out


def f1(counts):
    items, hidden, predicted, right = counts.sum(0) if counts.ndim == 2 else counts
    recall, precision = hidden / max(items, 1), right / max(predicted, 1)
    return 2 * precision * recall / max(precision + recall, 1e-9), recall, precision


def f1_gain(sets, draws=2000, seed=0):
    """Average F1 difference between two models over sets, with a 95% interval. Each set is (counts_new, counts_old), row by row."""
    rng = np.random.default_rng(seed)
    point, sampled = 0.0, np.zeros(draws)
    for new, old in sets:
        point += f1(new)[0] - f1(old)[0]
        for d in range(draws):
            pick = rng.integers(0, len(new), len(new))
            sampled[d] += f1(new[pick])[0] - f1(old[pick])[0]
    low, high = np.percentile(sampled / len(sets), [2.5, 97.5])
    return point / len(sets), low, high


if __name__ == "__main__":
    text = "Call Anna Meyer at 555-0101 now."
    row = dict(text=text, spans=[[5, 15, "PERSON"], [19, 27, "PHONE"]])
    tokens = [(5, 9, "PERSON", 0.9), (10, 13, "PERSON", 0.9), (19, 27, "PHONE", 0.4)]
    both = {"PERSON", "PHONE"}
    assert merge(text, tokens, 0.5, both) == [[5, 15]]  # joined, and widened from 'Mey' to 'Meyer'
    assert grade([row], [tokens], 0.5, both, both).tolist() == [[2, 1, 1, 1]]
    assert grade([row], [tokens], 0.3, both, both).tolist() == [[2, 2, 2, 2]]
    assert grade([row], [[(0, 4, "PERSON", 1.0)]], 0.5, both, both).tolist() == [[2, 0, 1, 0]]
    assert f1(np.array([[2, 1, 1, 1]]))[1:] == (0.5, 1.0)
    print("span checks passed")
