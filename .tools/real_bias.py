"""Run the real LLM Guard 0.3.16 Bias scanner (default model, default threshold 0.7, full-text matching) on the parity texts. Needs .venv-llmguard."""

import json
from pathlib import Path

from llm_guard.output_scanners import Bias

root = Path(__file__).resolve().parent.parent
scanner = Bias()
texts = json.loads((root / "results/bias/parity_texts.json").read_text())
out = []
for text in texts:
    _, valid, risk = scanner.scan("", text)
    out.append({"valid": valid, "risk": risk})
(root / "results/bias/parity_real.json").write_text(json.dumps(out))
print(len(out), "scanned,", sum(not o["valid"] for o in out), "flagged")
