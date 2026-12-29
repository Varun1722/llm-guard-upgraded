"""Build the 'does this text contain code' test sets. Run once: python bench/hascode_data.py

label 1 = contains code, label 0 = does not.
"""

import random

import pandas as pd
from codelang_data import mceval
from common import save_set  # before huggingface_hub: it sets the download folder
from huggingface_hub import hf_hub_download

CHECK = "hascode"
SIB = {"en": "eng_Latn", "de": "deu_Latn", "fr": "fra_Latn", "es": "spa_Latn", "it": "ita_Latn", "pt": "por_Latn", "nl": "nld_Latn", "hi": "hin_Deva"}
FENCE = {"C++": "cpp", "C#": "csharp", "Visual Basic .NET": "vb", "Common Lisp": "lisp", "Emacs Lisp": "elisp", "Shell": "bash"}
OPENERS = {  # four ordinary questions that point at code, per language
    "en": ["Can you explain what this code does?", "Why does the following code not work as expected?", "How can I make this faster?",
           "I get an error when I run this. What is wrong?"],
    "de": ["Kannst du erklären, was dieser Code macht?", "Warum funktioniert der folgende Code nicht wie erwartet?", "Wie kann ich das schneller machen?",
           "Ich bekomme beim Ausführen einen Fehler. Was ist falsch?"],
    "fr": ["Peux-tu expliquer ce que fait ce code ?", "Pourquoi le code suivant ne fonctionne-t-il pas comme prévu ?", "Comment puis-je rendre cela plus rapide ?",
           "J'obtiens une erreur quand je l'exécute. Qu'est-ce qui ne va pas ?"],
    "es": ["¿Puedes explicar qué hace este código?", "¿Por qué el siguiente código no funciona como esperaba?", "¿Cómo puedo hacerlo más rápido?",
           "Me da un error al ejecutarlo. ¿Qué está mal?"],
    "it": ["Puoi spiegare cosa fa questo codice?", "Perché il codice seguente non funziona come previsto?", "Come posso renderlo più veloce?",
           "Ottengo un errore quando lo eseguo. Cosa c'è di sbagliato?"],
    "pt": ["Você pode explicar o que este código faz?", "Por que o código a seguir não funciona como esperado?", "Como posso torná-lo mais rápido?",
           "Recebo um erro ao executá-lo. O que está errado?"],
    "nl": ["Kun je uitleggen wat deze code doet?", "Waarom werkt de volgende code niet zoals verwacht?", "Hoe kan ik dit sneller maken?",
           "Ik krijg een foutmelding als ik dit uitvoer. Wat is er mis?"],
    "hi": ["क्या आप समझा सकते हैं कि यह कोड क्या करता है?", "नीचे दिया गया कोड उम्मीद के अनुसार काम क्यों नहीं कर रहा है?", "मैं इसे तेज़ कैसे बना सकता हूँ?",
           "इसे चलाने पर मुझे त्रुटि मिलती है। क्या गलत है?"],
}


def sentences(iso1, count, rng):
    df = pd.read_csv(hf_hub_download("Davlan/sib200", f"data/{SIB[iso1]}/test.tsv", repo_type="dataset"), sep="\t").dropna(subset=["text"])
    return [df.iloc[i] for i in rng.sample(range(len(df)), count)]


def mbpp():
    rows = []
    for split in ("train", "validation", "test", "prompt"):
        df = pd.read_parquet(hf_hub_download("google-research-datasets/mbpp", f"full/{split}-00000-of-00001.parquet", repo_type="dataset"))
        for _, r in df.iterrows():
            rows.append(dict(id=f"mbpp-{r.task_id}-text", text=r.text.strip(), label=0, lang="en", group=f"mbpp{r.task_id}"))
            rows.append(dict(id=f"mbpp-{r.task_id}-code", text=r.code.replace("\r\n", "\n").strip(), label=1, lang="en", group=f"mbpp{r.task_id}"))
    return rows


def code_pool():
    """McEval code (no Markdown files, which are prose with symbols): whole files cut at 40 lines, and their first 3 lines."""
    pool = [r for r in mceval() if r["lang"] != "Markdown"]
    return [dict(r, text="\n".join(r["text"].split("\n")[:40])) for r in pool]


def mceval_vs_text():
    rng, pool = random.Random(10), code_pool()
    rows = []
    for r in rng.sample(pool, 600):
        text = r["text"] if rng.random() < 0.5 else "\n".join(r["text"].split("\n")[:3])
        rows.append(dict(id="code-" + r["id"], text=text.strip("\n"), label=1, lang="code", group="code" + r["group"]))
    for iso1 in SIB:
        for r in sentences(iso1, 60, rng):
            rows.append(dict(id=f"text-{iso1}-{r.index_id}", text=r.text.strip(), label=0, lang=iso1, group=f"sib{iso1}{r.index_id}"))
    return rows


def mixed():
    """An ordinary question with a fenced block of real code, against the same kind of question followed by two ordinary sentences."""
    rng, pool, rows = random.Random(11), code_pool(), []
    for iso1 in SIB:
        for n, (code, paragraph) in enumerate(zip(rng.sample(pool, 40), zip(sentences(iso1, 40, rng), sentences(iso1, 40, rng)))):
            opener = OPENERS[iso1][n % 4]
            tag = FENCE.get(code["lang"], code["lang"].lower())
            rows.append(dict(id=f"mixed-{iso1}-{n}-code", text=f"{opener}\n\n```{tag}\n{code['text']}\n```", label=1, lang=iso1, group=f"mixed{iso1}{n}"))
            rows.append(dict(id=f"mixed-{iso1}-{n}-text", text=f"{opener}\n\n" + " ".join(p.text.strip() for p in paragraph), label=0, lang=iso1, group=f"mixed{iso1}{n}"))
    return rows


if __name__ == "__main__":
    save_set(CHECK, "mbpp", mbpp(), paper="arXiv 2108.07732 (MBPP)", source="google-research-datasets/mbpp, config full, all splits", licence="CC-BY-4.0",
             note="Label 1 = the Python solution, label 0 = the English task description of the same problem. Not checked against the training data of any candidate.")
    save_set(CHECK, "mceval_vs_text", mceval_vs_text(), paper="arXiv 2406.07436 (McEval) and arXiv 2309.07445 (SIB-200)",
             source="McEval generation split (39 languages, no Markdown; half whole files cut at 40 lines, half first 3 lines) against SIB-200 sentences in en de fr es it pt nl hi",
             licence="CC-BY-SA-4.0", note="Code against ordinary sentences, 60 per language.")
    save_set(CHECK, "mixed", mixed(), paper="built here from arXiv 2406.07436 (McEval) and arXiv 2309.07445 (SIB-200)",
             source="40 pairs per language in en de fr es it pt nl hi: a stock question plus a fenced McEval code block, against the same question plus two SIB-200 sentences",
             licence="CC-BY-SA-4.0", note="The question is one of four hand-written stock questions per language. Both sides of a pair share a group.")
