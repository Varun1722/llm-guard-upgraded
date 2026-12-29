"""Do 8-bit weights save time on a server? The same models with 32 and with 8 bits take turns, so other load hits both.

BETTERGUARD_MODELS=data/models32 python deploy/build_models.py --full injection-edge personal bias injection-arsguard injection-base
sh bench/speed_docker.sh bits
"""

import time
from pathlib import Path

import numpy as np
import onnxruntime

ROOT = Path(__file__).resolve().parent.parent
SIZES = (30, 210, 512)  # tokens: a short, a middle and a full text


def session(path):
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 4
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return onnxruntime.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


for folder in sorted((ROOT / "data/models32").iterdir()):
    files = {bits: ROOT / place / folder.name / "model.onnx" for bits, place in ((32, "data/models32"), (8, "deploy/models"))}
    made = {bits: session(path) for bits, path in files.items()}
    cells = []
    for size in SIZES:
        feed = dict(input_ids=np.random.default_rng(0).integers(1000, 20000, (1, size)), attention_mask=np.ones((1, size), np.int64))
        times = {bits: [] for bits in made}
        for _ in range(23):
            for bits, model in made.items():
                start = time.perf_counter()
                model.run(None, {i.name: feed.get(i.name, np.zeros((1, size), np.int64)) for i in model.get_inputs()})
                times[bits].append(1000 * (time.perf_counter() - start))
        cells.append(" -> ".join(f"{np.median(times[bits][3:]):.0f}" for bits in made) + " ms")
    print(f"| {folder.name} | {files[32].stat().st_size / 2**20:.0f} -> {files[8].stat().st_size / 2**20:.0f} MB | " + " | ".join(cells) + " |", flush=True)
