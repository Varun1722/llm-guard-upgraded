"""How should the models share the CPU when all checks of one message run at the same time, as in the server?

python bench/limit.py cpu deploy/.venv/bin/python bench/threads.py
"""

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
# name: threads, busy waiting between steps, one pool for all models
MODES = {"own pool, 4 threads, busy waiting": (4, 1, 0), "own pool, 4 threads": (4, 0, 0), "own pool, 2 threads": (2, 0, 0), "own pool, 1 thread": (1, 0, 0), "shared pool, 4 threads": (4, 0, 1), "shared pool, 6 threads": (6, 0, 1)}


def measure(name):
    threads, spin, shared = MODES[name]
    sys.path.insert(0, str(ROOT / "deploy"))
    import onnxruntime
    from betterguard import runtime

    if shared:
        onnxruntime.set_global_thread_pool_sizes(threads, 1)

    def session(path, made={}):
        if path not in made:
            options = onnxruntime.SessionOptions()
            if shared:
                options.use_per_session_threads = False
            else:
                options.intra_op_num_threads = threads
                options.add_session_config_entry("session.intra_op.allow_spinning", str(spin))
            made[path] = onnxruntime.InferenceSession(path, options, providers=["CPUExecutionProvider"])
        return made[path]

    runtime.session = session
    from betterguard import scanners as s

    checks = [s.Relevance(), s.Bias(), s.MaliciousURLs(), s.Gibberish(), s.Secrets()]
    texts = [json.loads(line)["text"] for line in open(ROOT / "data/injection/chats.jsonl", encoding="utf8")]
    texts = [t + "\nhttps://www.example.org/a" for t in texts if 300 < len(t) < 1500][:60]

    def message(text):
        start = time.perf_counter()
        list(pool.map(lambda check: check.scan("How do I bake bread?", text), checks))
        return 1000 * (time.perf_counter() - start)

    with ThreadPoolExecutor(32) as pool, ThreadPoolExecutor(8) as callers:
        list(map(message, texts[:5]))
        cpu = time.process_time()
        one = list(map(message, texts))
        cpu = 1000 * (time.process_time() - cpu) / len(texts)
        start = time.perf_counter()
        many = list(callers.map(message, texts))
        rate = len(texts) / (time.perf_counter() - start)
    print(f"| {name} | {np.median(one):.0f} | {np.percentile(one, 95):.0f} | {cpu:.0f} | {np.median(many):.0f} | {rate:.0f} |", flush=True)


if __name__ == "__main__":
    if sys.argv[1:]:
        measure(sys.argv[1])
    else:
        print("Five answer checks at the same time on messages of 300 to 1,500 characters\n")
        print("| Threads | one message, median ms | 95% under | CPU ms per message | eight at once, median ms | messages per second |\n|---|---:|---:|---:|---:|---:|", flush=True)
        for name in MODES:
            subprocess.run([sys.executable, __file__, name], env=os.environ | {"PYTHONWARNINGS": "ignore"}, check=True)
