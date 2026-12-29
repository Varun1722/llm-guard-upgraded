"""Run the real LLM Guard 0.3.16 Secrets scanner (default rules) on texts. Needs .venv-llmguard.

python real_secrets.py in.json out.json [formats]     in: list of texts. out: {"spans": [[[start, end], ...] per text], "decisions_equal": n}
With `formats` only the rules for a fixed format run, not the two that guess from the randomness of a string.
Decisions come from scanner.scan(). Offsets come from the same detect-secrets run the scanner makes, located the way the scanner does (first occurrence).
"""

import json
import os
import sys
import tempfile

from detect_secrets.core.secrets_collection import SecretsCollection
from detect_secrets.settings import transient_settings
from llm_guard.input_scanners.secrets import Secrets, _default_detect_secrets_config

texts = json.load(open(sys.argv[1]))
config = _default_detect_secrets_config
if sys.argv[3:] == ["formats"]:
    config = config | {"plugins_used": [p for p in config["plugins_used"] if "HighEntropy" not in p["name"]]}
scanner = Secrets()
scanner._detect_secrets_config = config
spans, equal = [], 0
for text in texts:
    found = []
    if text.strip():
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(text.encode("utf-8"))
        collection = SecretsCollection()
        with transient_settings(config):
            collection.scan_file(f.name)
        os.remove(f.name)
        for file in collection.files:
            for secret in collection[file]:
                if secret.secret_value is not None:
                    start = text.find(secret.secret_value)
                    found.append([start, start + len(str(secret.secret_value))])
    _, valid, _ = scanner.scan(text)
    equal += valid == (not found)
    spans.append(found)
json.dump({"spans": spans, "decisions_equal": equal, "texts": len(texts)}, open(sys.argv[2], "w"))
print(f"{equal}/{len(texts)} scanner decisions equal to the offset run")
