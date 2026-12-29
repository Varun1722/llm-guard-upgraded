"""Which way of shrinking a model keeps its answers? Compares 32-bit ('full'), 'dynamic' and 'blocks' (both 8-bit, 'blocks' is what the package uses) on the study's own texts.

python bench/limit.py cpu .venv/bin/python bench/shrink.py [name ...]

The torch scores of the study are the reference. Times are rough: other work runs at the same time.
"""

import os
import shutil
import sys
import time

import numpy as np

from common import ROOT, load_scores, load_set, set_names

os.environ["BETTERGUARD_MODELS"] = str(ROOT / "data/models")
sys.path.insert(0, str(ROOT / "deploy"))
import build_models  # noqa: E402
from betterguard import runtime  # noqa: E402

# name: study, model name there, how the study prepared a text, options, threshold (log-odds)
CHECKS = {
    "gibberish": ("gibberish", "tamarillo-small-en", str, dict(positive=[1, 2, 3], max_len=2048), 0.0),
    "bias": ("bias", "roberta-anno-lexical", str, dict(positive=[1]), None),
    "url-kmack": ("urls", "kmack", None, dict(positive=[1], max_len=128), None),
    "url-bastion": ("urls", "bastion-url", None, dict(positive=[1], max_len=128), None),
}


def dynamic(source, target):
    from onnxruntime.quantization import QuantType, quantize_dynamic

    quantize_dynamic(source, target, weight_type=QuantType.QInt8, per_channel=True, reduce_range=True)


def main(name, rows_per_set=120):
    check, model, prepare, options, cut = CHECKS[name]
    if check == "urls":
        from urls import norm as prepare
    positive = options.pop("positive")
    texts, truth = [], []
    for s in set_names(check):
        scores = load_scores(check, model, s)
        pick = np.random.default_rng(0).permutation(len(scores))[:rows_per_set]
        texts += [prepare(load_set(check, s)[i]["text"]) for i in pick]
        truth += [scores[i] for i in pick]
    truth = np.array(truth)
    cut = np.quantile(truth, 0.5) if cut is None else cut  # no fixed limit yet: the middle of the scores is the hardest place to agree
    folder = build_models.MODELS / name
    build_models.build(name, full=True)
    (folder / "model.onnx").rename(folder / "full.onnx")
    dynamic(folder / "full.onnx", folder / "dynamic.onnx")
    shutil.copy(folder / "full.onnx", folder / "blocks.onnx")
    build_models.shrink(folder / "blocks.onnx")  # the package's own way
    for kind in ("full", "dynamic", "blocks"):
        (folder / "model.onnx").unlink(missing_ok=True)
        (folder / "model.onnx").symlink_to(f"{kind}.onnx")
        runtime.session.cache_clear()
        encoder = runtime.Encoder(name, **options)
        start = time.perf_counter()
        ours = np.array([runtime.log_odds(encoder(t), positive) for t in texts])
        ms = 1000 * (time.perf_counter() - start) / len(texts)
        apart = np.abs(ours - truth)
        print(f"{name} {kind}: {(folder / f'{kind}.onnx').stat().st_size / 2**20:.0f} MB, {ms:.1f} ms per text; log-odds apart: middle {np.median(apart):.3f}, "
              f"99% under {np.quantile(apart, 0.99):.3f}, most {apart.max():.3f}; other side of the limit: {np.mean((ours > cut) != (truth > cut)) * 100:.2f}% of {len(texts)}", flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or CHECKS:
        main(name)
