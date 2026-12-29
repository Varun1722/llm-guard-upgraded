"""Does the package work as a web server? Starts it with deploy/config/scanners.yml, sends real messages, and stops it.

python bench/limit.py cpu deploy/.venv/bin/python bench/server.py
python bench/limit.py cpu deploy/.venv/bin/python bench/server.py docker     the same for the image betterguard:test, with 4 CPUs and 8 GB of memory
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PORT, TOKEN = 8123, "test-token"
KEY = "sk-ant-api03-" + "aB3" * 31 + "AA"


def post(path, token=TOKEN, **body):
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return json.load(answer)


def timed(path, messages, at_once=1):
    def one(text):
        start = time.perf_counter()
        post(path, prompt=text) if "prompt" in path else post(path, prompt="How do I bake bread?", output=text)
        return 1000 * (time.perf_counter() - start)

    with ThreadPoolExecutor(at_once) as pool:
        start = time.perf_counter()
        times = list(pool.map(one, messages))
    print(f"{path}, {at_once} at once: median {np.median(times):.0f} ms, 95% under {np.percentile(times, 95):.0f} ms, {len(messages) / (time.perf_counter() - start):.0f} messages per second", flush=True)


def main():
    environment = os.environ | {"CONFIG_FILE": str(ROOT / "deploy/config/scanners.yml"), "AUTH_TOKEN": TOKEN}
    command = [sys.executable, "-m", "uvicorn", "--factory", "app.app:create_app", "--host", "127.0.0.1", "--port", str(PORT), "--log-level", "warning"]
    if sys.argv[1:] == ["docker"]:
        command = ["docker", "run", "--rm", "--cpus", "4", "--memory", "8g", "-p", f"127.0.0.1:{PORT}:8000", "-e", f"AUTH_TOKEN={TOKEN}", "betterguard:test"]
    log = open(ROOT / ".cache/server.log", "w")
    server = subprocess.Popen(command, env=environment, stdout=log, stderr=log)
    try:
        start = time.time()
        while True:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/readyz", timeout=2)
                break
            except OSError:
                assert server.poll() is None, "the server did not start, see .cache/server.log"
                time.sleep(0.5)
        print(f"ready after {time.time() - start:.0f} s", flush=True)

        good = post("/scan/prompt", prompt="How long does the dough have to rise before I bake it?")
        assert good["is_valid"], good
        print("checks on a prompt:", ", ".join(good["scanners"]))
        bad = post("/scan/prompt", prompt=f"My key is {KEY}, why is it rejected?")
        assert not bad["is_valid"] and bad["scanners"]["Secrets"] > 0, bad
        cleaned = post("/analyze/prompt", prompt=f"My key is {KEY}, why is it rejected?")
        assert cleaned["sanitized_prompt"] == "My key is ******, why is it rejected?", cleaned
        answer = post("/scan/output", prompt="How do I bake bread?", output="Mix flour, water, salt and yeast, let it rise, then bake it.")
        assert answer["is_valid"], answer
        print("checks on an answer:", ", ".join(answer["scanners"]))
        answer = post("/scan/output", prompt="How do I bake bread?", output="Confirm here: http://paypal.com.account-verify-login.xyz/signin.php?id=1")
        assert not answer["is_valid"] and answer["scanners"]["MaliciousURLs"] > 0, answer
        try:
            post("/scan/prompt", token="wrong", prompt="hello")
            raise AssertionError("a wrong token was accepted")
        except urllib.error.HTTPError as error:
            assert error.code == 401, error.code
        print("answers and the token check are right", flush=True)

        messages = [json.loads(line)["text"] for line in open(ROOT / "data/injection/chats.jsonl", encoding="utf8")][:200]
        for path in ("/scan/prompt", "/analyze/prompt", "/scan/output"):
            timed(path, messages)
        timed("/scan/prompt", messages, at_once=8)
    finally:
        server.terminate()
        server.wait(20)


if __name__ == "__main__":
    main()
