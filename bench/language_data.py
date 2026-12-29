"""Build the language-identification test sets. Run once: python bench/language_data.py

Gold labels are ISO 639-3, with macro-language codes where the models disagree (arb/cmn/pes/... -> ara/zho/fas/...).
"""

import gzip
import json
import random
import re

import pandas as pd
from common import save_set  # before huggingface_hub: it sets the download folder
from huggingface_hub import hf_hub_download, list_repo_files

CHECK = "language"
# iso-639-1, FLORES-200 code (SIB-200 config), kind: 'known' = one of the 20 languages of papluca, 'indian', 'other'
TABLE = """
ar arb_Arab known; bg bul_Cyrl known; de deu_Latn known; el ell_Grek known; en eng_Latn known; es spa_Latn known; fr fra_Latn known
hi hin_Deva known; it ita_Latn known; ja jpn_Jpan known; nl nld_Latn known; pl pol_Latn known; pt por_Latn known; ru rus_Cyrl known
sw swh_Latn known; th tha_Thai known; tr tur_Latn known; ur urd_Arab known; vi vie_Latn known; zh zho_Hans known
bn ben_Beng indian; ta tam_Taml indian; te tel_Telu indian; mr mar_Deva indian; kn kan_Knda indian; ml mal_Mlym indian; gu guj_Gujr indian
pa pan_Guru indian; or ory_Orya indian; as asm_Beng indian; ne npi_Deva indian; sa san_Deva indian; mai mai_Deva indian; bho bho_Deva indian
sv swe_Latn other; da dan_Latn other; nb nob_Latn other; fi fin_Latn other; hu hun_Latn other; cs ces_Latn other; sk slk_Latn other
ro ron_Latn other; uk ukr_Cyrl other; ca cat_Latn other; hr hrv_Latn other; sr srp_Cyrl other; sl slv_Latn other; lt lit_Latn other
lv lvs_Latn other; et est_Latn other; he heb_Hebr other; id ind_Latn other; ms zsm_Latn other; ko kor_Hang other; fa pes_Arab other
tl tgl_Latn other; af afr_Latn other; is isl_Latn other; cy cym_Latn other; eu eus_Latn other; gl glg_Latn other; ka kat_Geor other
hy hye_Armn other; kk kaz_Cyrl other; uz uzn_Latn other; mk mkd_Cyrl other; be bel_Cyrl other; sq als_Latn other; mt mlt_Latn other
ga gle_Latn other; km khm_Khmr other; lo lao_Laoo other; my mya_Mymr other; am amh_Ethi other; ha hau_Latn other; yo yor_Latn other
zu zul_Latn other; so som_Latn other; mn khk_Cyrl other; az azj_Latn other; jv jav_Latn other
"""
MERGE = {"arb": "ara", "swh": "swa", "cmn": "zho", "npi": "nep", "ory": "ori", "lvs": "lav", "zsm": "msa", "pes": "fas", "khk": "mon",
         "uzn": "uzb", "azj": "aze", "als": "sqi", "ekk": "est", "ydd": "yid", "plt": "mlg", "gaz": "orm", "fuv": "ful", "ayr": "aym", "quy": "que"}
EU7 = {"en", "de", "fr", "es", "it", "pt", "nl"}


def canon(code3):
    return MERGE.get(code3, code3)


LANGS = {}  # iso-1 -> (flores, canonical 639-3, kind)
for item in TABLE.replace("\n", ";").split(";"):
    if item.strip():
        iso1, flores, kind = item.split()
        LANGS[iso1] = (flores, canon(flores[:3]), kind)


def sib_rows():
    """Sentences of SIB-200 (FLORES-200 sentences, professionally translated), test split."""
    rng, rows = random.Random(0), []
    for iso1, (flores, lang, kind) in LANGS.items():
        df = pd.read_csv(hf_hub_download("Davlan/sib200", f"data/{flores}/test.tsv", repo_type="dataset"), sep="\t")
        df = df.dropna(subset=["text"])
        for _, r in df.iloc[rng.sample(range(len(df)), 40 if iso1 in EU7 else 25)].iterrows():
            rows.append(dict(id=f"sib-{flores}-{r.index_id}", text=r.text.strip(), label=lang, lang=lang, kind=kind, group=f"sib{r.index_id}"))
    return rows


def massive_rows(per=50, short=False):
    """Utterances of MASSIVE (human translations of Alexa-style commands), test split. short=True keeps only texts under 20 characters."""
    rng, rows = random.Random(1), []
    locales = sorted(f[5:].removesuffix(".json.gz") for f in list_repo_files("mteb/amazon_massive_scenario", repo_type="dataset") if f.startswith("test/"))
    for locale in locales:
        iso1 = locale.split("-")[0]
        flores, lang, kind = LANGS[iso1]
        path = hf_hub_download("mteb/amazon_massive_scenario", f"test/{locale}.json.gz", repo_type="dataset")
        items = [json.loads(line) for line in gzip.open(path, "rt", encoding="utf8")]
        items = [i for i in items if i["text"].strip() and (len(i["text"].strip()) < 20) == short]
        for i in rng.sample(items, min(per, len(items))):
            rows.append(dict(id=f"massive-{locale}-{i['id']}", text=i["text"].strip(), label=lang, lang=lang, kind=kind, group=f"massive{i['id']}"))
    return rows


def wili_rows():
    """Wikipedia paragraphs of WiLI-2018, test split. Labelled by the Wikipedia edition, not by hand."""
    path = hf_hub_download("MartinThoma/wili_2018", "WiLI-2018 dataset/test-00000-of-00001.parquet", repo_type="dataset")
    readme = open(hf_hub_download("MartinThoma/wili_2018", "README.md", repo_type="dataset"), encoding="utf8").read()
    names = {int(k): v for k, v in re.findall(r"^\s+'(\d+)': (\S+)$", readme.split("names:")[1].split("splits:")[0], re.M)}
    df = pd.read_parquet(path)
    df["code"] = df.label.map(names)
    rng, rows = random.Random(2), []
    for iso1, (flores, lang, kind) in LANGS.items():
        part = df[df.code == lang]
        if len(part) == 0:
            print("WiLI has no", lang)
            continue
        for j in rng.sample(range(len(part)), min(len(part), 40 if iso1 in EU7 else 20)):
            rows.append(dict(id=f"wili-{lang}-{part.index[j]}", text=part.iloc[j].sentence.strip(), label=lang, lang=lang, kind=kind))
    return rows


def short_rows():
    """Under 20 characters: real short MASSIVE commands, plus the first words of SIB-200 sentences cut to 19 characters or less."""
    rows = massive_rows(per=20, short=True)
    rng = random.Random(3)
    for r in sib_rows():
        if rng.random() < 0.5:
            cut = r["text"][:19]
            if " " in cut and len(r["text"]) > 19 and r["text"][19] != " ":
                cut = cut.rsplit(" ", 1)[0]  # no half words in spaced scripts
            elif len(r["text"]) > 19 and " " not in cut:
                cut = r["text"][:10]  # unspaced scripts (and long words): ten characters
            rows.append(dict(r, id="short-" + r["id"], text=cut.strip()))
    return rows


if __name__ == "__main__":
    sets = {
        "sib200": (sib_rows, dict(paper="arXiv 2309.07445 (SIB-200)", source="Davlan/sib200, test split, sentences of FLORES-200", licence="CC-BY-SA-4.0",
                                  note="Professionally translated sentences, so the language is known by construction. 25 sentences per language, 40 for English, German, French, Spanish, Italian, Portuguese, Dutch.")),
        "massive": (massive_rows, dict(paper="arXiv 2204.08582 (MASSIVE)", source="mteb/amazon_massive_scenario, test split", licence="Apache-2.0",
                                       note="Short human-translated commands, 50 per language, 51 languages. Hindi, Urdu, Bengali, Tamil, Telugu, Kannada, Malayalam are Indian; Marathi is missing.")),
        "wili": (wili_rows, dict(paper="arXiv 1801.07779 (WiLI-2018)", source="MartinThoma/wili_2018, test split", licence="ODbL",
                                 note="Wikipedia paragraphs, labelled by edition (not checked by hand). The candidates that trained on Wikipedia may have seen these texts. Reported, never decides.")),
        "short": (short_rows, dict(paper="arXiv 2204.08582 and 2309.07445", source="MASSIVE commands under 20 characters, plus SIB-200 sentences cut to under 20 characters",
                                   licence="Apache-2.0 / CC-BY-SA-4.0", note="Very short group. The cut SIB texts end where the cut falls, ten characters for unspaced scripts.")),
    }
    for name, (build, about) in sets.items():
        rows = build()
        assert all(r["text"] for r in rows)
        save_set(CHECK, name, rows, **about)
