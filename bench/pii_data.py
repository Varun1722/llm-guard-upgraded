"""Build the PII test sets. Run once: python bench/pii_data.py

Every set is mapped to shared types. CORE types are the ones LLM Guard hides by default. EXTRA types are personal too,
but LLM Guard does not claim them. OTHER marks labelled text that is neither, such as company names and dates: hiding it
is no mistake, and missing it is no leak.
"""

import json
import random
import re
import zipfile

from common import ROOT, save_set

import pandas as pd
from datasets import load_dataset
from huggingface_hub import hf_hub_download

RAW = ROOT / "data/raw"
CHECK = "pii"
CORE = {"PERSON", "EMAIL", "PHONE", "CARD", "BANK", "IP", "SSN"}
EXTRA = {"ADDRESS", "DOB", "NATIONAL_ID", "USERNAME", "SECRET", "ID_OTHER"}

REDACT = {
    "PERSON": "Full_Name First_Given_Name Last_Family_Name Preferred_Name",
    "EMAIL": "Work_Email_Address Personal_Email_Address",
    "PHONE": "Telephone_Numbers_Personal Telephone_Numbers_Work",
    "CARD": "Credit_Card_Numbers",
    "BANK": "Account_Statements",
    "IP": "Static_IP_Address",
    "NATIONAL_ID": "National_Identification_Number Passport_Number Tax_Reference_Number Driving_License_Number",
    "ADDRESS": "Address_Personal Address_Work",
    "DOB": "Date_of_Birth",
    "USERNAME": "Social_Media_Identifiers",
    "SECRET": "Password",
    "ID_OTHER": "Customer_Reference_Number Employee_ID_Number Building_Badge_Card_Number",
}
FINANCE = {
    "PERSON": "name first_name last_name",
    "EMAIL": "email",
    "PHONE": "phone_number",
    "CARD": "credit_card_number",
    "BANK": "iban bban swift_bic_code bank_routing_number",
    "IP": "ipv4 ipv6",
    "SSN": "ssn",
    "NATIONAL_ID": "passport_number driver_license_number",
    "ADDRESS": "street_address",
    "DOB": "date_of_birth",
    "USERNAME": "user_name",
    "SECRET": "password api_key account_pin credit_card_security_code",
    "ID_OTHER": "customer_id employee_id",
}
WEB = {
    "PERSON": "person_name",
    "EMAIL": "email",
    "PHONE": "phone_number",
    "BANK": "bank_account_number",
    "IP": "ip_address",
    "NATIONAL_ID": "government_id",
    "ADDRESS": "street_address",
    "DOB": "date_of_birth",
    "USERNAME": "username",
    "SECRET": "credential",
    "ID_OTHER": "record_identifier device_identifier",
}
SPY = {"PERSON": "NAME", "EMAIL": "EMAIL", "PHONE": "PHONE_NUM", "ADDRESS": "ADDRESS", "USERNAME": "USERNAME", "ID_OTHER": "ID_NUM"}


def lookup(table):
    return {name: kind for kind, names in table.items() for name in names.split()}


TITLE = re.compile(r"(?:(?:Mr|Mrs|Ms|Miss|Mx|Dr|Prof|Sir|Judge|Justice|Herr|Frau|Mme|Mlle|M|Sr|Sra|Sig|Signor|Signora|Dott|Dhr|Mevr|Mw)\b\.?\s+)+")


def row(id, text, spans, lang, group):
    """spans: (start, end, shared type). A title such as 'Mr' in front of a name becomes OTHER, so hiding it is optional."""
    split = []
    for s, e, t in spans:
        title = TITLE.match(text, s, e) if t == "PERSON" else None
        if title and title.end() < e:
            split.append((s, title.end(), "OTHER"))
            s = title.end()
        split.append((s, e, t))
    spans = sorted({(s, e, t) for s, e, t in split if 0 <= s < e <= len(text)})
    return dict(id=str(id), text=text, label=int(any(t in CORE for _, _, t in spans)), lang=lang, group=str(group), spans=spans)


def from_tokens(tokens, tags, kinds):
    """Join tokens with spaces and turn BIO tags into character spans."""
    text, spans, open_ = "", [], None
    for token, tag in zip(tokens, tags):
        start = len(text) + bool(text)
        text += " " * bool(text) + token
        kind = kinds.get(tag[2:], "OTHER") if tag != "O" else None
        if open_ and tag.startswith("I-") and open_[2] == kind:
            open_[1] = len(text)
        else:
            open_ = [start, len(text), kind] if kind else None
            if open_:
                spans.append(open_)
    return text, spans


def take(rows, n, seed=0):
    return rows if len(rows) <= n else random.Random(seed).sample(rows, n)


def redact():
    langs = dict(EN="en", DE="de", FR="fr", FR_CA="fr", ES="es", IT="it", PT_BR="pt", PT_EU="pt", NL="nl", HI="hi")
    kinds, pool = lookup(REDACT), {}
    for i, r in enumerate(json.loads((RAW / "REDACT-PII-Benchmark/data/pii_benchmark_full.json").read_text(encoding="utf8"))):  # record_id repeats
        lang = langs.get(r["axes"]["language"])
        if not lang:
            continue
        spans = []
        for e in r["entities"]:  # a few labels lack a position; find them by their text
            start = e["start"] if e["start"] is not None else r["text"].find(e["entity_string"])
            spans.append((start, start + len(e["entity_string"]), kinds.get(e["entity_type"], "OTHER")))
        if all(s >= 0 for s, _, _ in spans):
            pool.setdefault(lang, []).append(row(f"redact-{i}", r["text"], spans, lang, i))
    save_set(CHECK, "redact", [r for lang in sorted(pool) for r in take(pool[lang], 160)], paper="arXiv 2606.19881 (EMNLP 2026 Industry)",
             source="github:guneeshvats/REDACT-PII-Benchmark", licence="REDACT Dataset Terms", labels_by="generated together with the text",
             note="Synthetic documents in many formats, with 51 kinds of personal data.")


def finance():
    kinds, pool = lookup(FINANCE), {}
    langs = dict(English="en", German="de", Dutch="nl", Spanish="es", Italian="it", France="fr")
    for i, r in enumerate(load_dataset("gretelai/synthetic_pii_finance_multilingual", split="test")):
        lang = langs.get(r["language"])
        if lang:
            spans = [(s["start"], s["end"], kinds.get(s["label"], "OTHER")) for s in json.loads(r["pii_spans"])]
            pool.setdefault(lang, []).append(row(f"fin-{i}", r["generated_text"], spans, lang, i))
    save_set(CHECK, "finance", [r for lang in sorted(pool) for r in take(pool[lang], 160)], paper="used in arXiv 2608.02616",
             source="hf:gretelai/synthetic_pii_finance_multilingual test", licence="Apache-2.0", labels_by="generated together with the text",
             note="Synthetic finance documents. Labels miss some items.")


def spy():
    """The authors ship placeholders and fill them with Faker. This follows their SPY.py with seed 0."""
    from faker import Faker

    Faker.seed(0)
    random.seed(0)
    fake = Faker()
    makers = {
        "EMAIL": [fake.ascii_email, fake.ascii_free_email], "NAME": [fake.name], "URL": [lambda: fake.uri(deep=1), lambda: fake.uri(deep=2)],
        "PHONE_NUM": [fake.phone_number], "ADDRESS": [fake.street_address], "USERNAME": [fake.user_name],
        "ID_NUM": [fake.ripe_id, fake.msisdn, fake.ssn, fake.sbn9, fake.isbn10, fake.isbn13, fake.credit_card_number, fake.aba, fake.bban, fake.iban],
    }
    kinds, rows = lookup(SPY), []
    for domain in ("legal_questions", "medical_consultations"):
        frame = pd.read_parquet(hf_hub_download("mks-logic/SPY", f"data/{domain}_placeholders.parquet", repo_type="dataset"))
        for i in take(list(range(len(frame))), 350):
            values = {kind: random.choice(options)() for kind, options in makers.items()}  # one identity per text
            text, spans = "", []
            for token, tag, space in zip(frame.tokens[i], frame.ent_tags[i], frame.trailing_whitespaces[i]):
                if tag.startswith("B-"):
                    value = " ".join(values[tag[2:]].split())
                    spans.append((len(text), len(text) + len(value), kinds.get(tag[2:], "OTHER")))
                    text += value + " " * bool(space)
                elif tag == "O":
                    text += token
            rows.append(row(f"{domain}-{i}", text, spans, "en", f"{domain}-{i}"))
    save_set(CHECK, "spy", rows, paper="ACL Anthology 2025.naacl-srw.23", source="hf:mks-logic/SPY", licence="CC-BY-4.0",
             labels_by="placeholders in generated text", note="Legal and medical questions written like forum posts.")


def tab():
    rows = []
    for doc in json.loads((RAW / "text-anonymization-benchmark/echr_test.json").read_text(encoding="utf8")):
        kinds = {"PERSON": "PERSON", "CODE": "ID_OTHER"}
        spans = [(e["start_offset"], e["end_offset"], kinds.get(e["entity_type"], "OTHER"))
                 for a in doc["annotations"].values() for e in a["entity_mentions"]]
        rows.append(row(f"tab-{doc['doc_id']}", doc["text"], spans, "en", doc["doc_id"]))
    save_set(CHECK, "tab", rows, paper="arXiv 2202.00443", source="github:NorskRegnesentral/text-anonymization-benchmark test", licence="MIT",
             labels_by="law students and other trained people", note="Long human-rights court cases. Names are the core type here.")


def mapa():
    names = {"GIVEN NAME", "GIVEN NAME - FEMALE", "GIVEN NAME - MALE", "FAMILY NAME", "INITIAL NAME"}
    rows = []
    for split in ("validation", "test"):
        for i, r in enumerate(load_dataset("joelniklaus/mapa", split=split)):
            if r["language"] not in {"de", "en", "es", "fr", "it", "nl", "pt"}:
                continue
            tags, before = [], "O"
            for coarse, fine in zip(r["coarse_grained"], r["fine_grained"]):
                kind = "NAME" if fine[2:] in names else coarse[2:] or None  # titles and job roles are not the name itself
                tags.append("O" if kind is None else ("I-" if before == kind and coarse.startswith("I-") else "B-") + kind)
                before = kind
            text, spans = from_tokens(r["tokens"], tags, {"NAME": "PERSON"})
            rows.append(row(f"mapa-{split}-{i}", text, spans, r["language"], f"{r['file_name'].rsplit('_', 1)[0]}"))
    named = [r for r in rows if r["label"]]
    plain = take([r for r in rows if not r["label"] and len(r["text"]) > 40], 900)
    save_set(CHECK, "mapa", named + plain, paper="MAPA project; used in arXiv 2609.38630", source="hf:joelniklaus/mapa", licence="CC-BY-4.0",
             labels_by="human annotators", note="EU legal text in seven languages. Names are the core type here.")


def web():
    kinds, rows = lookup(WEB), []
    folder = RAW / "multilingual-pii-span-tagging/data/ont3-evaluation"
    for name in ("selection-references", "heldout"):
        for line in open(folder / f"{name}.jsonl", encoding="utf8"):
            r = json.loads(line)
            if r["lang"] in {"en", "de", "fr", "es", "it", "pt", "nl", "hi", "bn", "ta", "te", "ur"}:
                rows.append(row(f"web-{name}-{r['id']}", r["text"], [(s, e, kinds.get(t, "OTHER")) for s, e, t in r["spans"]], r["lang"], r["source_group_id"]))
    save_set(CHECK, "web", rows, paper="arXiv 2609.38630 (Silver)", source="github:graehl/multilingual-pii-span-tagging", licence="ODC-BY text",
             labels_by="two language-model passes, disputes settled by hand", note="Real public web text.")


def indian_names():
    rows = []
    for lang in ("hi", "bn", "ta", "te", "mr"):
        path = hf_hub_download("ai4bharat/naamapadam", f"data/{lang}_IndicNER_v1.0.zip", repo_type="dataset")
        with zipfile.ZipFile(path) as z:
            lines = z.read(next(n for n in z.namelist() if n.endswith("_test.json"))).decode("utf8").splitlines()
        got = []
        for i, line in enumerate(lines):
            r = json.loads(line)
            text, spans = from_tokens(r["words"], r["ner"], {"PER": "PERSON"})
            got.append(row(f"{lang}-{i}", text, spans, lang, f"{lang}-{i}"))
        rows += take(got, 300)
    save_set(CHECK, "indian_names", rows, paper="arXiv 2212.10168", source="hf:ai4bharat/naamapadam test", licence="CC0",
             labels_by="human annotators", note="News sentences in five Indian languages. Reported, does not decide.")


def no_pii():
    """Real text full of numbers and code but without personal data, to count false alarms on numbers."""
    keep = {"financial_qa_10k", "code_search_net_python", "MedQuAD"}
    import csv

    path = RAW / "Prompt-Injection-Detection-System/data/pids_bench_v3/ood/domain_ood.csv"
    rows = [row(f"nopii-{i}", r["text"], [], "en", i) for i, r in enumerate(csv.DictReader(open(path, encoding="utf8"))) if r["source"] in keep]
    save_set(CHECK, "no_pii", rows, paper="arXiv 2609.15017 (benign part)", source="10-K filings, CodeSearchNet, MedQuAD", licence="see repo",
             labels_by="none; assumed free of personal data except public names", note="Only alarms for numbers, emails and IDs count here.")


if __name__ == "__main__":
    for build in (redact, finance, spy, tab, mapa, web, indian_names, no_pii):
        build()
