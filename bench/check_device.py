"""E00a: do the Apple GPU scores match the CPU scores? python bench/check_device.py model ..."""

import sys
import time

import numpy as np

from common import load_set
from injection import CHECK, MODELS

rows = [r for name in ("chats", "tensortrust", "agentdojo") for r in load_set(CHECK, name)[:24]]
for name in sys.argv[1:]:
    model = MODELS[name]()
    start = time.perf_counter()
    gpu = model(rows)
    middle = time.perf_counter()
    model.scorer.model.to("cpu")
    model.scorer.device = "cpu"
    cpu = model(rows)
    print(f"{name}: largest gap in log-odds {np.abs(gpu - cpu).max():.4f}, gpu {middle - start:.1f}s, cpu {time.perf_counter() - middle:.1f}s, revision {model.revision[:10]}", flush=True)
