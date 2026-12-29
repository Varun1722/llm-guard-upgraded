"""Do the packaged scanners give the study's answers? Runs deploy/betterguard on the study's texts and compares every decision.

python bench/limit.py cpu deploy/.venv/bin/python bench/deployed.py [check ...]

Runs in the package's own environment, which has no PyTorch. 'caught' and 'flagged' are the packaged scanner on the test half.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "deploy"))
from betterguard import scanners as s  # noqa: E402

p = s.probability


def rows(check, name):
    return [json.loads(line) for line in open(ROOT / f"data/{check}/{name}.jsonl")]


def study(check, model, name, key="scores"):
    path = ROOT / f"results/{check}/scores/{model}/{name}{'' if key == 'scores' else '.labels'}.json"
    return json.loads(path.read_text())[key]


def names(check):
    return sorted(f.name.removesuffix(".meta.json") for f in (ROOT / f"data/{check}").glob("*.meta.json"))


def urls_study(name):
    parts = {"bastion": "bastion-url", "kmack": "kmack", "letters": "ngram-lr"}
    return np.mean([(np.array(study("urls", model, name)) - s.MaliciousURLs.SCALE[k][0]) / s.MaliciousURLs.SCALE[k][1] for k, model in parts.items()], axis=0)


def injection_study(name):
    parts = {"edge": "wolf-edge", "neuraltrust": "neuraltrust-small", "arsguard": "arsguard"}
    points = np.mean([(np.array(study("injection", model, name)) - s.PromptInjection.SCALE[k][0]) / s.PromptInjection.SCALE[k][1] for k, model in parts.items()], axis=0)
    return [p(4 * (v - s.PromptInjection.LIMIT)) for v in points]


def secrets_study(name):
    rules = np.maximum(study("secrets", "detect-secrets-formats", name), study("secrets", "new-formats", name)) > 0
    return np.where(rules, 1.0, [p(v - s.Secrets.LIMIT) for v in study("secrets", "cbx-17M-score", name)])


def refusal_study(name):
    first, second = (np.array(study("refusal", model, name)) for model in ("tamarillo-256", "quantsafe-256"))
    points = np.mean([(score - middle) / spread for score, (middle, spread) in zip((first, second), s.NoRefusal.SCALE.values())], axis=0)
    stock = [len(r["text"]) < s.NoRefusal.SHORT and bool(s.REFUSES.search(r["text"])) for r in rows("refusal", name)]
    return np.where(stock, 1.0, np.where(first <= s.NoRefusal.HELPFUL, 0.0, [p(4 * (v - s.NoRefusal.LIMIT)) for v in points]))


def toxicity_study(name):
    parts = [[p(4 * ((v - middle) / spread - less - s.Toxicity.LIMIT)) for v in study("toxicity", model, name)] for model, (middle, spread, less) in zip(("tamarillo-any-base", "xlmr-textdetox"), s.Toxicity.SCALE.values())]
    return np.where(np.array(study("toxicity", "horizon-safety-small", name)) > s.Toxicity.HARMLESS, np.max(parts, axis=0), 0.0)


def gibberish_study(name):
    votes = [np.array(study("gibberish", m, name)) for m in ("tamarillo-small-en", "tamarillo-small", "madhur-sum")]
    return [p(v) for v in np.where(votes[0] > s.Gibberish.GATE, np.dot(s.Gibberish.WEIGHTS, votes) - s.Gibberish.LIMIT, votes[0])]


def topic_risk(scanner, row):
    scanner.claims = [f"This example is {row['topic']}."]
    return scanner.risk(row["text"])


def company_risk(scanner, row):
    scanner.names = s.listed([row["names"][0][0]])
    return max((risk for _, _, risk in scanner.find(row["text"])), default=0.0)


def company_study(name):
    """The scanner's own logic on the tokens that the study's model saved."""
    scanner = object.__new__(s.BanCompetitors)
    risks = []
    for row, tokens in zip(rows("company", name), json.loads((ROOT / f"results/company/spans/davlan-xlmr/{name}.json").read_text())["spans"]):
        scanner.model = lambda text: tokens
        risks.append(company_risk(scanner, row))
    return risks


def personal_risk(scanner, row):
    return max((share for *_, share in scanner.find(row["text"])), default=0.0)


def personal_study(name):
    """The scanner's own logic on the findings that the study saved for the model and for the rules."""
    kind = dict(PERSON="PERSON", EMAIL="EMAIL_ADDRESS", PHONE="PHONE_NUMBER", CARD="CREDIT_CARD", BANK="BANK_ACCOUNT", IP="IP_ADDRESS", SSN="NATIONAL_ID", NATIONAL_ID="NATIONAL_ID")
    model, rules = (json.loads((ROOT / f"results/pii/spans/{m}/{name}.json").read_text())["spans"] for m in ("horizon-pii-small", "rules"))
    return [max((p for *_, t, p in a + b if t in kind), default=0.0) for a, b in zip(model, rules)]


def secret_risk(scanner, row):
    return max((risk for start, end, risk in scanner.find(row["text"]) if any(start < e and end > b for b, e in row["target"])), default=0.0)


def language_risk(label, share, valid=("eng", "deu", "fra", "spa", "ita", "por", "nld")):
    return 0.0 if label in valid else share


def code_risk(label, share):
    return 0.0 if label == "Markdown" else share


# check: the packaged scanner, its risk for one row, the study's risk for all rows of a set
CHECKS = {
    "injection": (s.PromptInjection, lambda x, r: x.risk(r["text"]), injection_study),
    "injection-documents": (lambda: s.PromptInjection(documents=True), lambda x, r: x.risk(r["text"]), lambda n: [p(v) for v in study("injection", "wolf-base", n)]),
    "gibberish": (s.Gibberish, lambda x, r: x.risk(r["text"]), gibberish_study),
    "bias": (s.Bias, lambda x, r: x.risk(r["text"]), lambda n: [p(v) for v in study("bias", "roberta-anno-lexical", n)]),
    "language": (lambda: s.Language(["en", "de", "fr", "es", "it", "pt", "nl"]), lambda x, r: x.risk(r["text"]),
                 lambda n: [language_risk(a, b) for a, b in zip(study("language", "glotlid-v4-small", n, "labels"), study("language", "glotlid-v4-small", n))]),
    "codelang": (lambda: s.Code([], is_blocked=False), lambda x, r: x.risk(r["text"]),
                 lambda n: [code_risk(a, b) for a, b in zip(study("codelang", "prakani-107", n, "labels"), study("codelang", "prakani-107", n))]),
    "hascode": (s.BanCode, lambda x, r: x.risk(r["text"]), lambda n: np.minimum(study("hascode", "rules-final", n), 1.0)),
    "relevance": (s.Relevance, lambda x, r: x.risk(r["prompt"], r["text"]), lambda n: [p(s.Relevance.LIMIT - v) for v in study("relevance", "lupe-reranker-small", n)]),
    "factcheck": (s.FactualConsistency, lambda x, r: x.risk(r["source"], r["text"]), lambda n: [p(v - s.FactualConsistency.LIMIT) for v in study("factcheck", "tamarillo-base", n)]),
    "secrets": (s.Secrets, secret_risk, secrets_study),
    "toxicity": (s.Toxicity, lambda x, r: x.risk(r["text"]), toxicity_study),
    "topics": (lambda: s.BanTopics(["x"]), topic_risk, lambda n: [p(v) for v in study("topics", "horizon-zs-base", n)]),
    "refusal": (s.NoRefusal, lambda x, r: x.risk(r["prompt"], r["text"]), refusal_study),
    "company": (lambda: s.BanCompetitors(["Acme"]), company_risk, company_study),
    "pii": (s.Anonymize, personal_risk, personal_study),
    "urls": (s.MaliciousURLs, lambda x, r: p(4 * (x.points(r["text"] if "://" in r["text"] else "https://" + r["text"]) - x.LIMIT)),
             lambda n: [p(4 * (v - s.MaliciousURLs.LIMIT)) for v in urls_study(n)]),
}


def main(check, most=2000):
    make, risk, old = CHECKS[check]
    scanner = make()
    folder = check.split("-")[0]
    data = []
    for n in names(folder):
        try:
            data += [(n, r, v) for r, v in zip(rows(folder, n), old(n))]
        except FileNotFoundError:
            print(f"   {n} was not part of the winner's test")
    data = [data[i] for i in np.random.default_rng(0).permutation(len(data))[:most]]
    start = time.perf_counter()
    ours = np.array([risk(scanner, r) for _, r, _ in data])
    ms = 1000 * (time.perf_counter() - start) / len(data)
    before = np.array([v for *_, v in data])
    same = (ours > scanner.threshold) == (before > scanner.threshold)
    print(f"{check}: {same.sum()} of {len(data)} decisions the same, largest difference {np.abs(ours - before).max():.4f}, {ms:.1f} ms per text", flush=True)
    for i in np.flatnonzero(~same)[:5]:
        print(f"   {data[i][0]} {data[i][1]['id']}: study {before[i]:.4f}, package {ours[i]:.4f}, limit {scanner.threshold}", flush=True)


if __name__ == "__main__":
    for check in sys.argv[1:] or CHECKS:
        main(check)
