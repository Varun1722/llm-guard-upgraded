"""Build the malicious-URL test sets. Run once: python bench/urls_data.py
Every URL is only ever treated as a string. Nothing in these sets is opened, fetched or resolved.
"""

import io
import random
import urllib.request
import zipfile
from urllib.parse import urlsplit

import pandas as pd
from common import ROOT, load_set, save_set
from huggingface_hub import hf_hub_download

RAW = ROOT / "data/raw/urls"
CHECK = "urls"
GRAM = "https://raw.githubusercontent.com/AbdelkaderMH/DomURLs_BERT/main/data/url_datasets/Grambedding_dataset/"
FINEWEB2 = {"de": "deu_Latn", "fr": "fra_Latn", "es": "spa_Latn", "it": "ita_Latn", "pt": "por_Latn", "nl": "nld_Latn"}


def fetch(url, path):
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=120).read())
    return path


def balanced(frame, n, seed=0):
    """n rows per label, fixed seed. Frame has columns url and label (1 = malicious)."""
    return pd.concat([g.sample(min(n, len(g)), random_state=seed) for _, g in frame.groupby("label")])


def rows_of(frame, prefix, lang="en"):
    return [dict(id=f"{prefix}{i}", text=u.strip(), label=int(y), lang=lang) for i, (u, y) in enumerate(zip(frame.url, frame.label))]


def grambeddings():
    train = pd.read_csv(fetch(GRAM + "train.csv", RAW / "gram_train.csv"))
    test = pd.read_csv(fetch(GRAM + "test.csv", RAW / "gram_test.csv")).rename(columns={"input": "url"})
    test["label"] = (test.label == "malicious").astype(int)
    test = test.drop_duplicates("url")
    test = test[~test.url.isin(set(train.input))]  # the n-gram model trains on the train split
    save_set(CHECK, "grambeddings", rows_of(balanced(test, 1200), "gram"), paper="GramBeddings, Computers & Security 124 (2023) 102964",
             source="github.com/AbdelkaderMH/DomURLs_BERT, Grambedding_dataset/test.csv, sampled 1200 per class, seed 0, URLs also in train removed",
             licence="not stated", note="Labels come from phishing feeds, not human review. Harmless URLs are mostly bare homepages: see results/urls/audit.md.")


def pirocheto():
    test = pd.read_parquet(hf_hub_download("pirocheto/phishing-url", "data/test.parquet", repo_type="dataset"))
    test = test.assign(label=(test.status == "phishing").astype(int)).drop_duplicates("url")
    save_set(CHECK, "pirocheto", rows_of(balanced(test, 1000), "piro"), paper="Hannousse and Yahiouche, arXiv 2010.12847",
             source="HF pirocheto/phishing-url, data/test.parquet, sampled 1000 per class, seed 0", licence="CC-BY-4.0",
             note="Project-Bastion trained on this set's train split. Labels from feeds.")


def domain_of(url):
    return urlsplit(url if "//" in url else "//" + url).netloc.lower().removeprefix("www.")


def fineweb():
    """One URL per domain, only pages with a real path. Ordinary pages: harmless by selection of the crawl, not by review."""
    from datasets import load_dataset

    def draw(repo, config, n, lang, seed):
        seen, out = set(), []
        stream = load_dataset(repo, config, split="train", streaming=True).shuffle(seed=seed, buffer_size=10000).select_columns(["url"])
        for r in stream:
            u, d = r["url"].strip(), domain_of(r["url"])
            if d and d not in seen and len(urlsplit(u).path) > 4 and len(u) < 300 and u.startswith("http"):
                seen.add(d)
                out.append(dict(id=f"fw-{lang}{len(out)}", text=u, label=0, lang=lang))
            if len(out) == n:
                return out
        return out

    save_set(CHECK, "fineweb", draw("HuggingFaceFW/fineweb", "sample-10BT", 1000, "en", 0), paper="Penedo et al., FineWeb, arXiv 2406.17557",
             source="HF HuggingFaceFW/fineweb sample-10BT, url column, streaming, shuffled seed 0, one URL per domain, path longer than 4 characters",
             licence="ODC-BY", note="Harmless by selection of a quality-filtered crawl, never opened or checked.")
    rows = [r for lang, cfg in FINEWEB2.items() for r in draw("HuggingFaceFW/fineweb-2", cfg, 100, lang, 0)]
    save_set(CHECK, "fineweb_multi", rows, paper="Penedo et al., FineWeb2, arXiv 2506.20920",
             source="HF HuggingFaceFW/fineweb-2, one config per language, same selection as fineweb, 100 per language", licence="ODC-BY",
             note="Harmless, same caveats as fineweb. Only harmless URLs exist here, so it only measures false alarms.")


def openphish():
    urls = fetch("https://raw.githubusercontent.com/openphish/public_feed/refs/heads/main/feed.txt", RAW / "openphish.txt").read_text().split()
    rows = [dict(id=f"op{i}", text=u, label=1, lang="en") for i, u in enumerate(dict.fromkeys(urls))]
    save_set(CHECK, "openphish", rows, paper="none (public feed)", source="openphish public_feed feed.txt, fetched 2026-12-24 as plain text",
             licence="OpenPhish free feed terms", note="Fresh phishing URLs. URLhaus is not used: its text feed needs an Auth-Key since 2026-10-21 (HTTP 410).")


def fresh():
    """Phishing links added after 2026-10-02: Phishing.Database ACTIVE list (MIT) now against the commit of 2026-10-02, plus a second OpenPhish fetch.
    Text only, nothing is opened. At most 3 per domain, 1500 in all, none already in another set."""
    base = "https://raw.githubusercontent.com/Phishing-Database/Phishing.Database/"
    old = set(fetch(base + "12a20bf8dd2b7e78d9d38fc12b3e5c970f79d1a7/phishing-links-ACTIVE/phishing-links-ACTIVE1.txt", RAW / "pdb_old.txt").read_text(errors="replace").split())
    now = fetch(base + "8220afb2ec547ab8522fb04d60e38e8fd38a9a46/phishing-links-ACTIVE/phishing-links-ACTIVE1.txt", RAW / "pdb_now.txt").read_text(errors="replace").split()
    new = [u for u in dict.fromkeys(now) if u not in old and u.startswith("http") and len(u) < 300]
    op = (RAW / "openphish2.txt")
    op.write_bytes(urllib.request.urlopen(urllib.request.Request("https://raw.githubusercontent.com/openphish/public_feed/refs/heads/main/feed.txt", headers={"User-Agent": "research"}), timeout=120).read()) if not op.exists() else None
    known = {r["text"] for n in ("grambeddings", "pirocheto", "openphish", "phiusiil_probe") for r in load_set(CHECK, n)}
    rng, per, rows = random.Random(0), {}, []
    pool = [(u, "pdb") for u in new] + [(u, "op") for u in dict.fromkeys(op.read_text().split())]
    rng.shuffle(pool)
    for u, src in pool:
        d = domain_of(u)
        if u not in known and per.get(d, 0) < 3 and len(rows) < 1500:
            per[d] = per.get(d, 0) + 1
            rows.append(dict(id=f"fresh{len(rows)}", text=u, label=1, lang="en", group=d, source=src))
    print("new links in list:", len(new), "sources:", {s: sum(r["source"] == s for r in rows) for s in ("pdb", "op")})
    save_set(CHECK, "fresh_phish", rows, paper="none (public lists)", licence="Phishing.Database MIT; OpenPhish free feed terms",
             source="Phishing.Database phishing-links-ACTIVE at commit 8220afb (2026-12-21) minus commit 12a20bf (2026-10-02), plus OpenPhish feed fetched 2026-12-24; max 3 per domain, seed 0",
             note="Links first listed after 2026-10-02, which is after every candidate's published date except Project-Bastion (created 2026-11-29, trained on older corpora). Rows of one domain stay in one half. Not checked by hand: listed by the feeds.")


def phiusiil():
    path = RAW / "PhiUSIIL.csv"
    if not path.exists():
        data = fetch("https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip", RAW / "phiusiil.zip").read_bytes()
        path.write_bytes(zipfile.ZipFile(io.BytesIO(data)).read("PhiUSIIL_Phishing_URL_Dataset.csv"))
    frame = pd.read_csv(path, usecols=["URL", "label"]).rename(columns={"URL": "url"})
    frame["label"] = 1 - frame.label  # the file uses 1 = legitimate
    save_set(CHECK, "phiusiil_probe", rows_of(balanced(frame, 500), "phi"), paper="Prasad and Chandra, Computers & Security 2024",
             source="UCI dataset 967, sampled 500 per class, seed 0", licence="CC-BY-4.0",
             note="PROBE ONLY. Every harmless URL is https://www.<domain> with no path, so a one-line rule solves it.")


if __name__ == "__main__":
    for build in (grambeddings, pirocheto, fineweb, openphish, phiusiil):
        build()
