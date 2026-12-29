"""How long does one text take on the CPU? The real LLM Guard 0.3.16 against the package, one text at a time, 4 threads each.

PYTHONPATH=.tools/pylib .venv-llmguard/bin/python bench/speed.py old [scanner ...]     PyTorch, as LLM Guard runs by default
PYTHONPATH=.tools/pylib .venv-llmguard/bin/python bench/speed.py onnx [scanner ...]    LLM Guard with its ONNX option
deploy/.venv/bin/python bench/speed.py new [scanner ...]                               the package
.venv/bin/python bench/speed.py report

Run the first three through bench/limit.py cpu, with the charger in and nothing else running.
"""

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THREADS = "4"
os.environ |= {"OMP_NUM_THREADS": THREADS, "BETTERGUARD_THREADS": THREADS, "TOKENIZERS_PARALLELISM": "false", "HF_HOME": str(ROOT / ".cache/hf")}
import numpy as np  # noqa: E402
OUT = ROOT / "results/speed"
SIZES = {"short": (80, 130, 40), "medium": (700, 1100, 40), "long": (3500, 5500, 20)}  # characters from, to, number of texts. A chat has a median of 99, 1 in 10 is over 870, 1 in 100 over 4,400
PAIRS = {"Relevance", "LanguageSame", "FactualConsistency", "NoRefusal", "Bias", "MaliciousURLs"}  # LLM Guard scans these with prompt and answer
EUROPEAN = ["en", "de", "fr", "es", "it", "pt", "nl"]


def texts():
    rows = [json.loads(line)["text"] for line in open(ROOT / "data/injection/chats.jsonl", encoding="utf8")]
    return {size: [t for t in rows if low <= len(t) <= high][:n] for size, (low, high, n) in SIZES.items()}


def old(onnx):
    import torch

    torch.set_num_threads(int(THREADS))
    torch.backends.mps.is_available = lambda: False  # LLM Guard would take the Apple GPU, which a server does not have
    if onnx:
        import onnxruntime

        start = onnxruntime.InferenceSession.__init__

        def four_threads(self, path, sess_options=None, *args, **kwargs):
            sess_options = sess_options or onnxruntime.SessionOptions()
            sess_options.intra_op_num_threads = int(THREADS)
            start(self, path, sess_options, *args, **kwargs)

        onnxruntime.InferenceSession.__init__ = four_threads
    from llm_guard import input_scanners as i
    from llm_guard import output_scanners as o
    from llm_guard.model import Model
    from llm_guard.vault import Vault

    urls = "ProtectAI/codebert-base-Malicious_URLs-onnx"  # the PyTorch model was deleted, only this copy is left
    pin = "7bc4fa926eeae5e752d0790cc42faa24eb32fa64"
    return {
        "PromptInjection": lambda: i.PromptInjection(use_onnx=onnx),
        "PromptInjection (documents)": lambda: i.PromptInjection(use_onnx=onnx),
        "Anonymize": lambda: i.Anonymize(Vault(), use_onnx=onnx),
        "Toxicity": lambda: i.Toxicity(use_onnx=onnx),
        "BanTopics": lambda: i.BanTopics(["violence", "politics", "religion"], use_onnx=onnx),
        "BanCompetitors": lambda: i.BanCompetitors(["Acme", "Globex", "Initech"], use_onnx=onnx),
        "BanCode": lambda: i.BanCode(use_onnx=onnx),
        "Code": lambda: i.Code(["Python"], use_onnx=onnx),
        "Gibberish": lambda: i.Gibberish(use_onnx=onnx),
        "Language": lambda: i.Language(EUROPEAN, use_onnx=onnx),
        "Secrets": lambda: i.Secrets(),
        "Bias": lambda: o.Bias(use_onnx=onnx),
        "Relevance": lambda: o.Relevance(use_onnx=onnx),
        "MaliciousURLs": lambda: o.MaliciousURLs(use_onnx=True, model=Model(path=urls, revision=pin, onnx_path=urls, onnx_revision=pin,
                                                                            pipeline_kwargs={"top_k": None, "return_token_type_ids": False, "max_length": 128, "truncation": True})),
        "LanguageSame": lambda: o.LanguageSame(use_onnx=onnx),
        "FactualConsistency": lambda: o.FactualConsistency(use_onnx=onnx),
        "NoRefusal": lambda: o.NoRefusal(use_onnx=onnx),
    }


def new():
    sys.path.insert(0, str(ROOT / "deploy"))
    from betterguard import scanners as s

    return {
        "PromptInjection": s.PromptInjection,
        "PromptInjection (documents)": lambda: s.PromptInjection(documents=True),
        "Anonymize": s.Anonymize,
        "Toxicity": s.Toxicity,
        "BanTopics": lambda: s.BanTopics(["violence", "politics", "religion"]),
        "BanCompetitors": lambda: s.BanCompetitors(["Acme", "Globex", "Initech"]),
        "BanCode": s.BanCode,
        "Code": lambda: s.Code(["Python"]),
        "Gibberish": s.Gibberish,
        "Language": lambda: s.Language(EUROPEAN),
        "Secrets": s.Secrets,
        "Bias": s.Bias,
        "Relevance": s.Relevance,
        "MaliciousURLs": s.MaliciousURLs,
        "LanguageSame": s.LanguageSame,
        "FactualConsistency": s.FactualConsistency,
        "NoRefusal": s.NoRefusal,
    }


def measure(which, names):
    path = OUT / f"{which}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    done = json.loads(path.read_text()) if path.exists() else {}
    makers = new() if which == "new" else old(which == "onnx")
    for name in names or makers:
        scanner = makers[name]()
        done[name] = {}
        for size, group in texts().items():
            times = []
            for text in [*group[:3], *group]:  # the first three only warm up
                if name == "MaliciousURLs":
                    text += "\nhttps://www.example.org/shop/index.html?item=1"
                start = time.perf_counter()
                scanner.scan(text[:200], text) if name in PAIRS else scanner.scan(text)
                times.append(1000 * (time.perf_counter() - start))
            done[name][size] = times[3:]
        del scanner
        path.write_text(json.dumps(done))
        print(which, name, {size: round(float(np.median(t)), 1) for size, t in done[name].items()}, "ms", flush=True)


def report():
    runs = {which: json.loads((OUT / f"{which}.json").read_text()) for which in ("old", "onnx", "new") if (OUT / f"{which}.json").exists()}
    print("Median milliseconds per text on the CPU, 4 threads\n\n| Scanner | " + " | ".join(f"{size}: LLM Guard | its ONNX option | package" for size in SIZES) + " |\n|---|" + "---:|" * 9)
    for name in runs["old"]:
        cells = [f"{np.median(run[name][size]):.1f}" if name in (run := runs.get(which, {})) else "" for size in SIZES for which in ("old", "onnx", "new")]
        print(f"| {name} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    which, *names = sys.argv[1:]
    report() if which == "report" else measure(which, names)
