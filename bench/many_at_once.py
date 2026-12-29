"""How does the server do when many people write at the same time? Prompt checks of the default list, first 60 messages one after the other, then 200 real messages, eight at a time.

python bench/limit.py cpu .venv/bin/python bench/many_at_once.py 8g [-e BETTERGUARD_RUNS=4 ...]     the image betterguard:test with 4 CPUs and this much memory
"""

import json
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
NAME, PORT = "many-at-once", 8123


def docker(*command):
    return subprocess.run(["docker", *command], capture_output=True, text=True).stdout.strip()


def memory():
    found = re.match(r"([\d.]+)(\w+)", docker("stats", "--no-stream", "--format", "{{.MemUsage}}", NAME))
    return float(found[1]) / (1 if found[2] == "GiB" else 1024) if found else 0.0


def scan(text):
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}/scan/prompt", json.dumps(dict(prompt=text)).encode(), {"Content-Type": "application/json", "Authorization": "Bearer t"})
    start = time.perf_counter()
    try:
        urllib.request.urlopen(request, timeout=90).read()
        problem = ""
    except urllib.error.HTTPError as error:
        problem = f"error {error.code}"
    except OSError as error:
        problem = type(error).__name__
    return time.perf_counter() - start, problem


def main(limit, *settings):
    texts = [json.loads(line)["text"] for line in open(ROOT / "data/injection/chats.jsonl", encoding="utf8")][:260]
    docker("rm", "-f", NAME)
    docker("run", "-d", "--name", NAME, "--cpus", "4", "--memory", limit, "--memory-swap", limit, "-p", f"127.0.0.1:{PORT}:8000", "-e", "AUTH_TOKEN=t", *settings, "betterguard:test")
    try:
        for _ in range(200):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/readyz", timeout=2)
                break
            except OSError:
                time.sleep(0.5)
        print(limit, *settings, f"{memory():.1f} GB at the start", flush=True)
        times = [scan(text)[0] for text in texts[200:]]
        print(f"  one at a time: median {1000 * np.median(times):.0f} ms, 95% under {1000 * np.percentile(times, 95):.0f} ms", flush=True)
        peak, done = [0.0], threading.Event()

        def watch():
            while not done.is_set():
                peak[0] = max(peak[0], memory())

        watcher = threading.Thread(target=watch)
        watcher.start()
        start = time.perf_counter()
        with ThreadPoolExecutor(8) as pool:
            answers = list(pool.map(scan, texts[:200]))
        seconds = time.perf_counter() - start
        done.set()
        watcher.join()
        times, problems = [t for t, _ in answers], [p for _, p in answers if p]
        print(f"  eight at a time: median {np.median(times):.2f} s, 95% under {np.percentile(times, 95):.1f} s, longest {max(times):.1f} s, {200 / seconds:.1f} per second, up to {peak[0]:.1f} GB, without an answer: {len(problems)} {sorted(set(problems))}")
    finally:
        docker("rm", "-f", NAME)


if __name__ == "__main__":
    main(*sys.argv[1:])
