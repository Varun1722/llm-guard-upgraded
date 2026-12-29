"""Runs the exported models on the CPU with ONNX Runtime, without PyTorch.

BETTERGUARD_MODELS   folder with the models made by build_models.py (default: models/ next to this package)
BETTERGUARD_THREADS  CPU threads per model (default: 4)
BETTERGUARD_RUNS     models that work at the same time (default: 2, right for 4 CPUs)
"""

import json
import os
import re
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime
from tokenizers import Tokenizer

MODELS = Path(os.environ.get("BETTERGUARD_MODELS", Path(__file__).resolve().parent.parent / "models"))
THREADS = int(os.environ.get("BETTERGUARD_THREADS", 4))
BATCH = 2  # windows of one long text that are read together
RUNS = threading.BoundedSemaphore(int(os.environ.get("BETTERGUARD_RUNS", 2)))  # without a limit, eight long messages at once need 3 GB more memory and over 30 seconds


@lru_cache(None)
def session(path):
    """Scanners that use the same model share it."""
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = THREADS
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")  # idle threads would keep a core busy that another model could use
    options.enable_cpu_mem_arena = False  # otherwise every model keeps the memory of the longest text it ever read: 12 GB for all checks, not 6
    return onnxruntime.InferenceSession(path, options, providers=["CPUExecutionProvider"])


class Encoder:
    """A model with its tokenizer. With window=True a long text is read in overlapping parts, otherwise it is cut."""

    def __init__(self, folder, max_len=512, window=False, overlap=64):
        self.folder = folder = MODELS / folder
        self.session = session(str(folder / "model.onnx"))
        self.inputs = {i.name for i in self.session.get_inputs()}
        self.window = window
        self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tok.no_padding()
        self.tok.enable_truncation(max_len, stride=overlap if window else 0)

    def labels(self):
        names = json.loads((self.folder / "config.json").read_text())["id2label"]
        return [names[str(i)] for i in range(len(names))]

    def read(self, *text):
        """The parts of a text, or of a pair of texts, as token lists."""
        first = self.tok.encode(*text)
        return [first, *first.overflowing] if self.window else [first]

    def run(self, batch):
        shape = len(batch), max(len(p.ids) for p in batch)
        feed = {name: np.zeros(shape, np.int64) for name in self.inputs}
        for row, part in enumerate(batch):
            for name, values in (("input_ids", part.ids), ("attention_mask", part.attention_mask), ("token_type_ids", part.type_ids)):
                if name in feed:
                    feed[name][row, : len(values)] = values
        with RUNS:
            return self.session.run(None, feed)[0]

    def run_all(self, parts):
        return np.concatenate([self.run(parts[start : start + BATCH]) for start in range(0, len(parts), BATCH)])

    def __call__(self, *text):
        """The model's first output, one row per part of the text."""
        return self.run_all(self.read(*text))

    def tokens(self, text):
        """For models that judge every token: per part of the text, where each token is and the model's output for it."""
        for part in self.read(text):
            yield part.offsets, self.run([part])[0]


class Tagger(Encoder):
    """A model that gives every token a kind. kinds: the model's labels, without B- and I-, to ours."""

    def __init__(self, folder, kinds, max_len=512, overlap=128):
        super().__init__(folder, max_len, window=True, overlap=overlap)
        names = [re.sub(r"^[BIES]-", "", name) for name in self.labels()]
        self.kinds = sorted(set(kinds.values()))
        self.columns = [[i for i, name in enumerate(names) if kinds.get(name) == kind] for kind in self.kinds]

    def __call__(self, text):
        """Every token as (start, end, kind, share): the likeliest kind, even when 'nothing' is likelier still."""
        best = {}
        for part in self.read(text):
            logits = self.run([part])[0].astype(float)
            shares = np.exp(logits - np.logaddexp.reduce(logits, axis=1, keepdims=True))
            by_kind = np.stack([shares[:, columns].sum(1) for columns in self.columns], 1)
            for i, place in enumerate(part.offsets):
                margin = min(i, len(part.offsets) - 1 - i)  # where two parts overlap, the one with more text around the token counts
                if place[1] > place[0] and margin > best.get(place, (-1,))[0]:
                    top = int(by_kind[i].argmax())
                    best[place] = margin, self.kinds[top], float(by_kind[i, top])
        return [(*place, kind, share) for place, (_, kind, share) in sorted(best.items())]


def log_odds(logits, positive):
    """Log-odds of the positive classes in the part of the text where they are highest."""
    negative = [i for i in range(logits.shape[1]) if i not in positive]
    total = lambda columns: np.logaddexp.reduce(logits[:, columns].astype(float), axis=1)
    return float((total(positive) - total(negative)).max())
