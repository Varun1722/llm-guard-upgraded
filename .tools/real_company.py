"""The real LLM Guard BanCompetitors scanner on 150 study pairs, to check that the study's copy of it is right. Run by hand, see E10."""
import json, logging, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; os.environ["HF_HOME"] = str(ROOT / ".cache/hf")
import numpy as np, structlog, torch
structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.ERROR)); torch.backends.mps.is_available = lambda: False
from llm_guard.input_scanners import BanCompetitors
pairs = []
for name in ("finer_ord", "wnut17", "conll2002", "mapa", "multinerd", "ambiguous"):
    rows = [json.loads(l) for l in open(ROOT / f"data/company/{name}.jsonl", encoding="utf8")]
    spans = json.loads((ROOT / f"results/company/spans/nuner-shipped/{name}.json").read_text())["spans"]
    pairs += [(r["text"], n, any(t == "COMPANY" and p >= .5 and r["text"][s:e].strip() == n for s, e, t, p in f)) for r, f in zip(rows, spans) for n, _ in r["names"]]
pick = np.random.default_rng(0).choice(len(pairs), 150, replace=False); scanner = BanCompetitors([], threshold=.5); same = 0
for i in pick:
    text, name, ours = pairs[i]; scanner._competitors = [name]; ok = not scanner.scan(text)[1]; same += ok == ours
    if ok != ours: print("differs:", repr(name), "real", ok, "copy", ours, repr(text[:120]))
print(f"{same} of {len(pick)} decisions equal, {sum(pairs[i][2] for i in pick)} of them flagged by the copy")
