"""Run the real LLM Guard 0.3.16 MaliciousURLs scanner on the parity texts. Needs .venv-llmguard plus .tools/pylib (optimum, onnxruntime).

The original DunnBC22 repository is deleted, so tokenizer and model both come from the ONNX repository the scanner points to, at its pinned revision.
"""

import json
from pathlib import Path

from llm_guard.model import Model
from llm_guard.output_scanners import MaliciousURLs

root = Path(__file__).resolve().parent.parent
model = Model(
    path="ProtectAI/codebert-base-Malicious_URLs-onnx",
    revision="7bc4fa926eeae5e752d0790cc42faa24eb32fa64",
    onnx_path="ProtectAI/codebert-base-Malicious_URLs-onnx",
    onnx_revision="7bc4fa926eeae5e752d0790cc42faa24eb32fa64",
    pipeline_kwargs={"top_k": None, "return_token_type_ids": False, "max_length": 128, "truncation": True},
)
scanner = MaliciousURLs(model=model, use_onnx=True)
texts = json.loads((root / "results/urls/parity_texts.json").read_text())
out = []
for text in texts:
    _, valid, risk = scanner.scan("", text)
    out.append({"valid": valid, "risk": risk})
(root / "results/urls/parity_real.json").write_text(json.dumps(out))
print(len(out), "scanned,", sum(not o["valid"] for o in out), "blocked")
