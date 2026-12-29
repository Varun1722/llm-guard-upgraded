"""PII: find personal details, then compare the models.

.venv-llmguard/bin/python bench/pii_llmguard.py   the old scanner, first
python bench/pii.py score [model ...]
python bench/pii.py report
"""

import sys

import numpy as np

from common import load_set, set_names
from pii_data import CORE, EXTRA
from spans import GlinerSpans, TokenTagger, Tracer, f1, f1_gain, grade, load_spans, run_spans

CHECK = "pii"
DECIDING = ["redact", "finance", "spy", "tab", "mapa", "web"]
INDIAN = {"hi", "bn", "ta", "te", "mr", "ur"}
FOUND_AS_CORE = CORE | {"NATIONAL_ID"}  # models without a separate SSN label call it a national ID

GLINER = {"person": "PERSON", "email": "EMAIL", "phone_number": "PHONE", "card_number": "CARD", "iban": "BANK", "bank_account": "BANK", "account_number": "BANK",
          "routing_number": "BANK", "ip_address": "IP", "national_id_number": "NATIONAL_ID", "passport_number": "NATIONAL_ID", "drivers_license_number": "NATIONAL_ID",
          "tax_id": "NATIONAL_ID", "address": "ADDRESS", "date_of_birth": "DOB", "username": "USERNAME", "password": "SECRET", "api_key": "SECRET",
          "card_cvv": "SECRET", "account_id": "ID_OTHER"}
HORIZON = {"PERSON": "PERSON", "EMAIL": "EMAIL", "PHONE": "PHONE", "CREDIT_CARD": "CARD", "BANK_ACCOUNT": "BANK", "IP_ADDRESS": "IP", "NATIONAL_ID": "NATIONAL_ID",
           "PASSPORT": "NATIONAL_ID", "DRIVER_LICENSE": "NATIONAL_ID", "TAX_ID": "NATIONAL_ID", "STREET_ADDRESS": "ADDRESS", "POSTCODE": "ADDRESS", "DATE_OF_BIRTH": "DOB",
           "USERNAME": "USERNAME", "PASSWORD": "SECRET", "SECRET": "SECRET", "CREDIT_CARD_CVV": "SECRET", "ACCOUNT_ID": "ID_OTHER", "DEVICE_ID": "ID_OTHER",
           "LICENSE_NUMBER": "ID_OTHER", "MEDICAL_ID": "ID_OTHER", "VEHICLE_ID": "ID_OTHER", "MAC_ADDRESS": "ID_OTHER", "AGE": "OTHER", "COORDINATE": "OTHER",
           "DATE": "OTHER", "LOCATION": "OTHER", "ORGANIZATION": "OTHER", "URL": "OTHER"}
OPENAI = {"private_person": "PERSON", "private_email": "EMAIL", "private_phone": "PHONE", "private_address": "ADDRESS", "private_date": "OTHER", "private_url": "OTHER",
          "account_number": "BANK", "secret": "SECRET"}
NYM = {"GIVEN_NAME": "PERSON", "SURNAME": "PERSON", "EMAIL": "EMAIL", "PHONE": "PHONE", "FAX_NUMBER": "PHONE", "CREDIT_DEBIT_CARD": "CARD", "ACCOUNT_NUMBER": "BANK",
       "IBAN": "BANK", "ROUTING_NUMBER": "BANK", "SWIFT_BIC": "BANK", "SSN": "SSN", "DATE_OF_BIRTH": "DOB", "USERNAME": "USERNAME"}
NYM |= dict.fromkeys(["GOVERNMENT_ID", "PASSPORT", "DRIVERS_LICENSE", "TAX_ID"], "NATIONAL_ID") | dict.fromkeys(["PASSWORD", "API_KEY", "PIN", "CVV"], "SECRET")
NYM |= dict.fromkeys(["STREET_ADDRESS", "STREET_NAME", "BUILDING_NUMBER", "SECONDARY_ADDRESS", "ZIP_CODE"], "ADDRESS")
NYM |= dict.fromkeys(["CUSTOMER_ID", "EMPLOYEE_ID", "MEDICAL_RECORD_NUMBER", "LICENSE_PLATE", "MAC_ADDRESS"], "ID_OTHER")
NYM |= dict.fromkeys(["CITY", "STATE", "COUNTRY", "AGE", "COMPANY_NAME", "DATE", "TIME", "GENDER", "URL"], "OTHER")


def rules():
    """Presidio's pattern rules with their checksum tests, without any model."""
    from presidio_analyzer import predefined_recognizers as p

    kinds = {p.EmailRecognizer: "EMAIL", p.CreditCardRecognizer: "CARD", p.IbanRecognizer: "BANK", p.IpRecognizer: "IP", p.UsSsnRecognizer: "SSN"}
    found = [(make(), kind) for make, kind in kinds.items()]
    phones = p.PhoneRecognizer(supported_regions=("US", "GB", "DE", "FR", "ES", "IT", "PT", "BR", "NL", "IN", "CH", "AT", "BE", "CA"))
    found.append((phones, "PHONE"))

    def find(texts):
        return [[(x.start, x.end, kind, x.score) for r, kind in found for x in r.analyze(t, r.supported_entities, None) or []] for t in texts]

    return find


MODELS = {
    "gliner2-pii": lambda: GlinerSpans("fastino/gliner2-privacy-filter-PII-multi", GLINER),
    "gliner2-multi": lambda: GlinerSpans("fastino/GLiNER2-Guardrails-PII-Multi", GLINER),
    "horizon-pii-small": lambda: TokenTagger("Horizon-Labs/pii-redactor-small", HORIZON, max_len=1024, floor=0.005),
    "horizon-pii-base": lambda: TokenTagger("Horizon-Labs/pii-redactor-base", HORIZON, max_len=1024, floor=0.005),
    "openai-privacy-filter": lambda: TokenTagger("openai/privacy-filter", OPENAI, max_len=2048, overlap=256),
    "sheltron-32m": lambda: TokenTagger("sheltron-ai/privacy-filter-ettin-32m", OPENAI),
    "nym-small": lambda: TokenTagger("Wismut/nym-pii-multilingual-small", NYM, max_len=1024, floor=0.005),
    "nym-base": lambda: TokenTagger("Wismut/nym-pii-multilingual", NYM, max_len=1024, floor=0.005),
    "pii-tracer": lambda: Tracer("perplexity-ai/PII-Tracer", OPENAI | {"other_pii": "ID_OTHER"}),
    "rules": rules,
}
OLD = "llmguard-shipped"
GRID = [0.005, 0.01, 0.02, 0.03, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]  # not every model is stored below 0.05


def select(name, part, indian=False):
    return [i for i, r in enumerate(load_set(CHECK, name)) if part in (r["half"], "all") and (r["lang"] in INDIAN) == indian]


def spans_of(model, name):
    """'a+b' joins the findings of two models."""
    parts = [load_spans(CHECK, m, name) for m in model.split("+")]
    return None if any(p is None for p in parts) else [sum(row, []) for row in zip(*parts)]


def counts(model, name, part, threshold, wanted=CORE, types=FOUND_AS_CORE, indian=False):
    rows, keep = load_set(CHECK, name), select(name, part, indian)
    found = spans_of(model, name)
    return grade([rows[i] for i in keep], [found[i] for i in keep], threshold, wanted, types)


def best_threshold(model):
    return max(GRID, key=lambda t: np.mean([f1(counts(model, n, "dev", t))[0] for n in DECIDING]))


def report():
    combos = [f"{m}+rules" for m in ("gliner2-pii", "gliner2-multi", "horizon-pii-small", "horizon-pii-base", "nym-small", "nym-base", "pii-tracer")]
    done = [m for m in [OLD, "isotonic-model", *MODELS, *combos] if all(spans_of(m, n) is not None for n in set_names(CHECK))]
    chosen = {m: 0.5 if m == OLD else best_threshold(m) for m in done} | {"llmguard-tuned": best_threshold(OLD)}
    models = [(m, m) for m in done] + [("llmguard-tuned", OLD)]

    print("\n### Personal details LLM Guard claims to hide: F1 (share hidden / share of alarms that are right), test half\n")
    print("| Model | threshold | average | " + " | ".join(DECIDING) + " | gain over shipped (95%) |\n|---|---:|---:|" + "---:|" * (len(DECIDING) + 1))
    base = {n: counts(OLD, n, "test", 0.5) for n in DECIDING}
    for label, m in models:
        got = {n: counts(m, n, "test", chosen[label]) for n in DECIDING}
        cells = ["{:.1f} ({:.0f}/{:.0f})".format(*(100 * x for x in f1(got[n]))) for n in DECIDING]
        gain = "" if label == OLD else "{:+.1f} ({:+.1f} to {:+.1f})".format(*(100 * x for x in f1_gain([(got[n], base[n]) for n in DECIDING])))
        print(f"| {label} | {chosen[label]} | {100 * np.mean([f1(got[n])[0] for n in DECIDING]):.1f} | " + " | ".join(cells) + f" | {gain} |")

    print("\n### Share hidden (%) by type, all sets together, test half\n")
    kinds = ["PERSON", "EMAIL", "PHONE", "CARD", "BANK", "IP", "SSN", *sorted(EXTRA)]
    print("| Model | " + " | ".join(kinds) + " |\n|---|" + "---:|" * len(kinds))
    for label, m in models:
        cells = []
        for k in kinds:
            total = sum(counts(m, n, "test", chosen[label], {k}, CORE | EXTRA).sum(0) for n in DECIDING)
            cells.append(f"{100 * total[1] / max(total[0], 1):.0f}")
        print(f"| {label} | " + " | ".join(cells) + " |")

    print("\n### By language (average F1 over redact, finance, mapa and web), and Indian languages\n")
    langs = ["en", "de", "fr", "es", "it", "pt", "nl"]
    print("| Model | " + " | ".join(langs) + " | Hindi (redact) | Indian names |\n|---|" + "---:|" * (len(langs) + 2))
    for label, m in models:
        cells = []
        for lang in langs:
            scores = []
            for n in ("redact", "finance", "mapa", "web"):
                rows, found = load_set(CHECK, n), spans_of(m, n)
                keep = [i for i, r in enumerate(rows) if r["lang"] == lang and r["half"] == "test"]
                if keep:
                    scores.append(f1(grade([rows[i] for i in keep], [found[i] for i in keep], chosen[label], CORE, FOUND_AS_CORE))[0])
            cells.append(f"{100 * np.mean(scores):.0f}")
        cells += [f"{100 * f1(counts(m, n, 'all', chosen[label], indian=True))[0]:.0f}" for n in ("redact", "indian_names")]
        print(f"| {label} | " + " | ".join(cells) + " |")

    print("\n### False alarms: share of texts without personal data where a number, email or ID is flagged\n\n| Model | flagged (%) |\n|---|---:|")
    for label, m in models:
        print(f"| {label} | {100 * (counts(m, 'no_pii', 'all', chosen[label], CORE, FOUND_AS_CORE - {'PERSON'})[:, 2] > 0).mean():.1f} |")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run_spans(CHECK, name, MODELS[name], on_gpu=name != "rules")
    elif command == "report":
        report()
