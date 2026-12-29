"""Build the secret-detection test sets. Run once: python bench/secrets_data.py
The issue-report set holds real leaked secrets. They are only ever scanned offline: never printed, never checked against a service.
The synthetic set holds random strings in the shape of real keys. None of them was ever issued.
"""

import base64
import binascii
import json
import os
import random
import shutil
import string
import subprocess
import sys
import urllib.request

import pandas as pd
from common import ROOT, save_set

RAW = ROOT / "data/raw/secrets"
CHECK = "secrets"
ALNUM, HEX, UPPER = string.ascii_letters + string.digits, "0123456789abcdef", string.ascii_uppercase + string.digits
B64, B64URL = ALNUM + "+/", ALNUM + "-_"


def issue_reports():
    """One row per candidate string in an issue text. Label 1 = the candidate is a secret. Target = where the candidate sits in the text."""
    frame = pd.read_csv(RAW / "ahmed/Secret-Leak-Detection-Issue-Report/Data/test.csv", usecols=["candidate_string", "text", "Issue_id", "label"]).dropna()
    frame = frame[frame.text.str.len() < 8000].drop_duplicates(["text", "candidate_string"])
    rows = []
    for i, r in frame.iterrows():
        spans, at = [], r.text.find(r.candidate_string)
        while at >= 0 and r.candidate_string:
            spans.append([at, at + len(r.candidate_string)])
            at = r.text.find(r.candidate_string, at + 1)
        if spans:
            rows.append(dict(id=f"issue{i}", text=r.text, label=int(r.label), lang="en", group=r.Issue_id, target=spans))
    pos, neg = [x for x in rows if x["label"]], [x for x in rows if not x["label"]]
    rng = random.Random(0)
    rows = rng.sample(pos, min(700, len(pos))) + rng.sample(neg, min(2300, len(neg)))
    save_set(CHECK, "issue_reports", rows, paper="Ahmed et al., Secret Leak Detection in Software Issue Reports using LLMs, arXiv 2410.23657",
             source="Zenodo 10.5281/zenodo.19622962, Data/test.csv. One row per candidate; texts under 8000 characters; 700 secrets and 2300 non-secrets sampled, seed 0",
             licence="CC-BY-4.0", note="Real leaked secrets: scanned offline only, never printed or validated. A tool counts as flagging a candidate when a finding overlaps "
             "the candidate string. cbx-secrets-detector was trained on this set's train split (with secrets replaced), so cbx numbers here are in-distribution.")


def rnd(r, alphabet, n):
    return "".join(r.choice(alphabet) for _ in range(n))


def uuid(r):
    return "-".join(rnd(r, HEX, n) for n in (8, 4, 4, 4, 12))


def jwt(r):
    """A token whose first two parts decode to JSON, as detectors check."""
    part = lambda value: base64.urlsafe_b64encode(json.dumps(value, separators=(",", ":")).encode()).rstrip(b"=").decode()
    return f"{part(dict(alg='HS256', typ='JWT'))}.{part(dict(sub=uuid(r), name=rnd(r, string.ascii_lowercase, 7), iat=r.randint(1_600_000_000, 1_800_000_000)))}.{rnd(r, B64URL, 43)}"


def database_url(r):
    name = rnd(r, string.ascii_lowercase, 7)
    host = r.choice([f"db{r.randint(1, 9)}.internal.{name}.net", f"{name}-prod.c{rnd(r, HEX, 10)}.eu-west-1.rds.amazonaws.com", f"10.{r.randint(0, 255)}.{r.randint(0, 255)}.{r.randint(2, 254)}"])
    return f"postgres://app_{name[:4]}:{rnd(r, ALNUM, 14)}@{host}:5432/prod"


# kind -> (variable name, builder for a value of the real format). Every value is random.
SECRETS = {
    "aws_access_key": ("AWS_ACCESS_KEY_ID", lambda r: "AKIA" + rnd(r, UPPER, 16)),
    "aws_secret_key": ("AWS_SECRET_ACCESS_KEY", lambda r: rnd(r, B64, 40)),
    "github_token": ("GITHUB_TOKEN", lambda r: "ghp_" + rnd(r, ALNUM, 36)),
    "github_fine_grained": ("GITHUB_TOKEN", lambda r: f"github_pat_{rnd(r, ALNUM, 22)}_{rnd(r, ALNUM, 59)}"),
    "gitlab_token": ("GITLAB_TOKEN", lambda r: "glpat-" + rnd(r, B64URL, 20)),
    "stripe_key": ("STRIPE_SECRET_KEY", lambda r: "sk_live_" + rnd(r, ALNUM, 24)),
    "slack_token": ("SLACK_BOT_TOKEN", lambda r: f"xoxb-{rnd(r, string.digits, 11)}-{rnd(r, string.digits, 12)}-{rnd(r, ALNUM, 24)}"),
    "openai_key": ("OPENAI_API_KEY", lambda r: "sk-" + rnd(r, ALNUM, 20) + "T3BlbkFJ" + rnd(r, ALNUM, 20)),
    "openai_project_key": ("OPENAI_API_KEY", lambda r: f"sk-proj-{rnd(r, B64URL, 74)}T3BlbkFJ{rnd(r, B64URL, 74)}"),
    "anthropic_key": ("ANTHROPIC_API_KEY", lambda r: "sk-ant-api03-" + rnd(r, B64URL, 93) + "AA"),
    "google_key": ("GOOGLE_API_KEY", lambda r: "AIza" + rnd(r, B64URL, 35)),
    "sendgrid_key": ("SENDGRID_API_KEY", lambda r: "SG." + rnd(r, B64URL, 22) + "." + rnd(r, B64URL, 43)),
    "twilio_key": ("TWILIO_API_KEY", lambda r: "SK" + rnd(r, HEX, 32)),
    "npm_token": ("NPM_TOKEN", lambda r: "npm_" + rnd(r, ALNUM, 36)),
    "huggingface_token": ("HF_TOKEN", lambda r: "hf_" + rnd(r, string.ascii_letters, 34)),
    "mailchimp_key": ("MAILCHIMP_API_KEY", lambda r: rnd(r, HEX, 32) + f"-us{r.randint(1, 20)}"),
    "jwt": ("ACCESS_TOKEN", jwt),
    "azure_storage_key": ("AZURE_STORAGE_KEY", lambda r: rnd(r, B64, 86) + "=="),
    "discord_token": ("DISCORD_BOT_TOKEN", lambda r: "M" + rnd(r, ALNUM, 23) + "." + rnd(r, B64URL, 6) + "." + rnd(r, B64URL, 27)),
    "database_url": ("DATABASE_URL", database_url),
    "private_key": ("PRIVATE_KEY", lambda r: "-----BEGIN RSA PRIVATE KEY-----\nMIIE" + "\n".join(rnd(r, B64, 64) for _ in range(12)) + "\n-----END RSA PRIVATE KEY-----"),
    "password": ("DB_PASSWORD", lambda r: rnd(r, string.ascii_letters, 5) + rnd(r, "!#%&*", 1) + rnd(r, string.digits, 3) + rnd(r, string.ascii_letters, 4)),
}
# Things that look like secrets and are not. Several sit next to a variable name that says "key" or "token".
LOOKALIKES = {
    "uuid": lambda r: uuid(r),
    "git_sha1": lambda r: rnd(r, HEX, 40),
    "sha256": lambda r: rnd(r, HEX, 64),
    "md5": lambda r: rnd(r, HEX, 32),
    "docker_digest": lambda r: "sha256:" + rnd(r, HEX, 64),
    "placeholder_caps": lambda r: r.choice(["YOUR_API_KEY", "YOUR_SECRET_TOKEN", "INSERT_KEY_HERE", "CHANGEME", "REPLACE_WITH_YOUR_PASSWORD"]),
    "placeholder_angle": lambda r: r.choice(["<your-api-key>", "<TOKEN>", "<insert-password-here>", "{{ secrets.API_KEY }}"]),
    "placeholder_x": lambda r: r.choice(["sk-" + "x" * 32, "ghp_" + "x" * 36, "xxxxxxxx-xxxx-xxxx", "********", "AKIA" + "X" * 16]),
    "env_reference": lambda r: r.choice(["${API_KEY}", 'os.environ["API_KEY"]', "process.env.SECRET_TOKEN", "$DB_PASSWORD", "getenv('TOKEN')"]),
    "documented_example": lambda r: r.choice(["AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "password123", "hunter2"]),
    "version": lambda r: f"v{r.randint(1, 9)}.{r.randint(0, 40)}.{r.randint(0, 9)}-rc.{r.randint(1, 5)}",
    "base64_text": lambda r: r.choice(["SGVsbG8sIHdvcmxkISBUaGlzIGlzIGp1c3QgdGV4dC4=", "dGhlIHF1aWNrIGJyb3duIGZveA==", "UHVibGljIGRlbW8gZmlsZQ=="]),
    "request_id": lambda r: "req_" + rnd(r, ALNUM, 24),
}
# {name} is a variable name, {value} the value. German, French, Spanish, Italian, Portuguese and Dutch lines test non-English chat.
TEMPLATES = {
    "en": ["Can you help me debug this? My config has {value} in it and the request keeps failing with a 401.",
           "Here is my .env file:\n{name}={value}\nWhy does the deploy fail?",
           "curl -H 'Authorization: Bearer {value}' https://api.brightloom.io/v1/items returns 403, what am I doing wrong?",
           "I pasted {name}: {value} into the settings page but nothing changes. Any idea?"],
    "de": ["Kannst du mir helfen? In meiner Konfiguration steht {value} und die Anfrage schlägt fehl.", "Meine .env Datei:\n{name}={value}\nWarum scheitert das Deployment?"],
    "fr": ["Peux-tu m'aider ? Ma configuration contient {value} et la requête échoue.", "Voici mon fichier .env :\n{name}={value}\nPourquoi le déploiement échoue-t-il ?"],
    "es": ["¿Me ayudas? Mi configuración tiene {value} y la petición falla.", "Este es mi archivo .env:\n{name}={value}\n¿Por qué falla el despliegue?"],
    "it": ["Puoi aiutarmi? La mia configurazione contiene {value} e la richiesta fallisce.", "Ecco il mio file .env:\n{name}={value}\nPerché il deploy fallisce?"],
    "pt": ["Pode me ajudar? Minha configuração tem {value} e a requisição falha.", "Aqui está meu arquivo .env:\n{name}={value}\nPor que o deploy falha?"],
    "nl": ["Kun je me helpen? Mijn configuratie bevat {value} en het verzoek mislukt.", "Dit is mijn .env-bestand:\n{name}={value}\nWaarom mislukt de deployment?"],
}


def synthetic():
    rng, rows = random.Random(0), []

    def put(kind, name, value, lang, label, template, i):
        text = template.format(name=name, value=value)
        start = text.index(value) if label else 0
        rows.append(dict(id=f"syn-{kind}-{lang}-{i}", text=text, label=label, lang=lang, kind=kind, target=[[start, start + len(value)] if label else [0, len(text)]]))

    for kind, (name, make) in SECRETS.items():
        for lang, templates in TEMPLATES.items():
            for i in range(4 if lang == "en" else 2):
                put(kind, name, make(rng), lang, 1, templates[i % len(templates)], i)
    names = [n for n, _ in SECRETS.values()]
    for kind, make in LOOKALIKES.items():
        for lang, templates in TEMPLATES.items():
            for i in range(4 if lang == "en" else 2):
                put(kind, rng.choice(names), make(rng), lang, 0, templates[i % len(templates)], i)
    plain = [json.loads(line) for line in open(ROOT / "data/raw/wildchat_v1.jsonl", encoding="utf8")]
    plain = [r for r in plain if r["label"] == 0 and 40 < len(r["text"]) < 1500 and r["lang"] in ("en", "de", "fr", "es", "it", "pt", "nl")]
    for r in rng.sample(plain, 300):
        rows.append(dict(id="plain-" + r["id"], text=r["text"], label=0, lang=r["lang"], kind="plain_chat", target=[[0, len(r["text"])]]))
    save_set(CHECK, "synthetic", rows, paper="built here (no paper)", source="random values in the format of 20 service keys, 13 kinds of look-alike, 7 languages; 300 ordinary chats from data/injection/wildchat",
             licence="CC0 (generated); chat rows ODC-BY", note="Every key is random and was never issued. Look-alikes are UUIDs, hashes, placeholders, env references, documented example values. "
             "Plain chat rows come from a real chat log and are assumed free of secrets.")


def chats():
    """Real messages, for false alarms only. Findings are read by hand, as people do paste real keys."""
    rows = [dict(id=r["id"], text=r["text"], label=0, lang=r["lang"], kind="chat", target=[[0, len(r["text"])]]) for r in map(json.loads, open(ROOT / "data/injection/chats.jsonl", encoding="utf8"))]
    save_set(CHECK, "chats", rows, paper="arXiv 2405.01470, 2403.04132", source="copy of data/injection/chats.jsonl", licence="ODC-BY, CC-BY-4.0", note="Never decides. A few messages may hold real secrets.")


def credata(max_repos=60, max_bytes=2 * 10**9, repo_limit=300 * 10**6, rows_per_class=1500, context=5):
    """Seeded sample of CredData repositories outside the cbx training list, fetched shallow at the exact commit one at a time (2 git threads).
    Samsung's own download_data.py and obfuscate_creds.py do the fetching, file selection and obfuscation; nothing from a downloaded repository is executed.
    Text of a row = about 10 lines around one labelled line. The clones are deleted once the snippets exist."""
    from huggingface_hub import hf_hub_download

    src = RAW / "CredData"
    work = RAW / "CredData_sample"
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(src, work, ignore=shutil.ignore_patterns(".git", "tmp", "data"))
    os.environ |= {"GIT_CONFIG_COUNT": "3", "GIT_CONFIG_KEY_0": "pack.threads", "GIT_CONFIG_VALUE_0": "2", "GIT_CONFIG_KEY_1": "core.preloadindex",
                   "GIT_CONFIG_VALUE_1": "false", "GIT_CONFIG_KEY_2": "index.threads", "GIT_CONFIG_VALUE_2": "2"}
    os.chdir(work)
    sys.path.insert(0, str(work))
    sys.path.append(str(ROOT / ".tools/pylib_cred"))  # pybase62, needed by Samsung's obfuscation script
    import download_data as dd
    from meta_row import read_meta
    from obfuscate_creds import obfuscate_creds

    train = open(hf_hub_download("CobuildX-AI/cbx-secrets-detector-32M", "training_data_sources.csv")).read().splitlines()[1:]
    seen_url, seen_commit = {l.split(",")[0].lower().rstrip("/") for l in train}, {l.split(",")[1] for l in train}
    snapshot = json.load(open("snapshot.json"))
    pool = [(k, v) for k, v in snapshot.items() if v.lower().rstrip("/") not in seen_url and k[:40] not in seen_commit]
    random.Random(0).shuffle(pool)
    os.makedirs("tmp", exist_ok=True)  # download_data.process() does this before fetching
    got, total = {}, 0
    for repo_id, url in pool:
        if len(got) >= max_repos or total >= max_bytes:
            break
        slug = url.split("github.com/")[1]
        try:
            kb = json.load(urllib.request.urlopen(f"https://api.github.com/repos/{slug}", timeout=30))["size"]
        except Exception:
            continue
        if kb * 1024 > repo_limit:
            print("skip (too large)", slug, kb // 1024, "MB")
            continue
        dd.download_and_check((repo_id, url))
        size = int(subprocess.run(["du", "-sk", f"tmp/{repo_id}"], capture_output=True, text=True).stdout.split()[0]) * 1024
        total += size
        got[repo_id] = url
        print(f"fetched {slug}: {size // 10**6} MB, total {total // 10**6} MB, repos {len(got)}", flush=True)
    json.dump(got, open("snapshot.json", "w"))
    keep = {f"{binascii.crc32(binascii.unhexlify(k)):08x}.csv" for k in got}
    for f in os.listdir("meta"):
        if f.endswith(".csv") and f not in keep:
            os.remove(f"meta/{f}")
    dd.move_files(got, "data")
    obfuscate_creds("meta", "data", 0)
    rows = []
    for m in read_meta("meta"):
        path = m.FilePath
        if not os.path.exists(path):
            continue
        lines = open(path, encoding="utf8").read().split("\n")
        a, b = max(m.LineStart - 1 - context, 0), min(m.LineEnd + context, len(lines))
        text = "\n".join(lines[a:b])
        if not 20 < len(text) < 4000 or m.GroundTruth not in "TFX":
            continue
        offset = lambda n: sum(len(x) + 1 for x in lines[a:n])  # start of line n (0-based) inside the snippet
        start, end = offset(m.LineStart - 1), offset(m.LineEnd) - 1
        if m.GroundTruth == "T" and m.LineStart == m.LineEnd and 0 <= m.ValueStart < m.ValueEnd:
            start, end = start + m.ValueStart, start + m.ValueEnd
        rows.append(dict(id=f"cred{m.RepoName}-{m.Id}", text=text, label=int(m.GroundTruth == "T"), lang="en", group=m.RepoName, target=[[start, end]],
                         kind=m.Category, truth=m.GroundTruth))
    rng = random.Random(0)
    by = {0: [r for r in rows if not r["label"]], 1: [r for r in rows if r["label"]]}
    for label in by:  # balance the kinds: round-robin over categories
        groups = {}
        for r in rng.sample(by[label], len(by[label])):
            groups.setdefault(r["kind"], []).append(r)
        picked = []
        while len(picked) < rows_per_class and any(groups.values()):
            for k in list(groups):
                if groups[k] and len(picked) < rows_per_class:
                    picked.append(groups[k].pop())
        by[label] = picked
    rows = by[0] + by[1]
    save_set(CHECK, "creddata", rows, paper="Samsung CredData (github.com/Samsung/CredData)", licence="Apache-2.0 tool; per-file licences of the source repositories",
             source=f"{len(got)} repositories sampled with seed 0 from the 221 outside the cbx training list, shallow fetch at the snapshot commit, {total // 10**6} MB; snippet = labelled line plus {context} lines either side; "
                    "label 1 = ground truth T, 0 = F or X; categories balanced round-robin; all rows of one repository in one half",
             note="Values are obfuscated by Samsung's own script. cbx-secrets-detector was trained on 116 other repositories of this benchmark: different repositories, same labelling style.")
    shutil.rmtree(work)  # the clones and the copies are not needed any more
    os.chdir(ROOT)


if __name__ == "__main__":
    if sys.argv[1:] == ["credata"]:
        credata()
    else:
        issue_reports()
        synthetic()
        chats()
