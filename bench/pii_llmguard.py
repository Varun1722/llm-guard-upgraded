"""Run the real LLM Guard 0.3.16 Anonymize scanner on the PII sets. Needs its own environment:

.venv/bin/python bench/limit.py run .venv-llmguard/bin/python bench/pii_llmguard.py

Stores two results: 'llmguard-shipped' (model plus rules, as the scanner runs) and 'isotonic-model' (its model alone).
"""

import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["HF_HOME"] = str(ROOT / ".cache/hf")
os.environ["LOG_LEVEL"] = "ERROR"

from llm_guard.input_scanners import Anonymize  # noqa: E402
from llm_guard.vault import Vault  # noqa: E402

KINDS = {"PERSON": "PERSON", "EMAIL_ADDRESS": "EMAIL", "EMAIL_ADDRESS_RE": "EMAIL", "PHONE_NUMBER": "PHONE", "CREDIT_CARD": "CARD", "CREDIT_CARD_RE": "CARD",
         "IBAN_CODE": "BANK", "US_BANK_NUMBER": "BANK", "IP_ADDRESS": "IP", "US_SSN": "SSN", "US_SSN_RE": "SSN", "CRYPTO": "ID_OTHER", "UUID": "ID_OTHER"}

scanner = Anonymize(Vault())
model = next(r for r in scanner._analyzer.registry.recognizers if type(r).__name__ == "TransformersRecognizer")

for meta in sorted((ROOT / "data/pii").glob("*.meta.json")):
    name = meta.name.removesuffix(".meta.json")
    sha = json.loads(meta.read_text())["sha256"]
    outs = {m: ROOT / "results/pii/spans" / m / f"{name}.json" for m in ("llmguard-shipped", "isotonic-model")}
    if all(p.exists() and json.loads(p.read_text())["set_sha256"] == sha for p in outs.values()):
        continue
    rows = [json.loads(line) for line in open(meta.with_name(f"{name}.jsonl"), encoding="utf8")]
    found = {m: [] for m in outs}
    start = time.perf_counter()
    for r in rows:
        text = Anonymize.remove_single_quotes(r["text"])
        # threshold 0 keeps every finding, so the shipped 0.5 and other thresholds can be applied later
        everything = scanner._analyzer.analyze(text=text, language="en", entities=scanner._entity_types, score_threshold=0.0)
        alone = model.analyze(text, scanner._entity_types)
        for m, results in (("llmguard-shipped", everything), ("isotonic-model", alone)):
            found[m].append([[x.start, x.end, KINDS[x.entity_type], round(float(x.score), 4)] for x in results])
    seconds = round(time.perf_counter() - start, 2)
    for m, path in outs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(model=m, revision="llm-guard 0.3.16", set=name, set_sha256=sha, seconds=seconds, spans=found[m])))
    print(f"llm-guard on {name}: {len(rows)} rows in {seconds}s", flush=True)
