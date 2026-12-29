"""Scanners with the names, settings and answers of LLM Guard, on the models chosen in RESEARCH.md (E01 to E15).

scan() takes the prompt, or the prompt and the answer, and checks the last one. It returns the text, whether it is fine,
and a risk from -1 to 1, where anything above 0 is over the limit. The same class works for prompts and for answers.
"""

import hashlib
import hmac
import os
import re
import threading
import time
from bisect import bisect_right

import mmh3
import numpy as np
import tiktoken
import tldextract
from detect_secrets.core.scan import _process_line_based_plugins as run_rules
from detect_secrets.settings import cache_bust, configure_settings_from_baseline
from gorget.input_scanners.secrets import REDACT_ALL, _default_detect_secrets_config
from gorget.input_scanners.secrets import Secrets as OldSecrets
from gorget.util import calculate_risk_score
from presidio_analyzer import predefined_recognizers as presidio

from .runtime import MODELS, Encoder, Tagger, log_odds

tldextract.tldextract.TLD_EXTRACTOR = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)  # Presidio would download the list of domain endings at the first email

URL = re.compile(r"(?:https?://|www\.)[^\s<>\"`]+", re.IGNORECASE)
CODE_BLOCK = re.compile(r"```(?:[^\n`]*\n)?(.*?)```", re.DOTALL)
CODE_LINE = re.compile(r"[;{}]\s*$|^\s*(def|class|import|from|#include|using|package|public|private|func|fn|function|var|let|const|return|end)\b|\w\(.{0,300}\)|[=!<>]=|=>|->|::|\+\+|&&|\|\||^\s*(//|#|/\*|\*)")
MARKDOWN = re.compile(r"\*\*|__|^[ \t]*(?:[-*+•]|\d+\.|#{1,6}|>)[ \t]+|^[-*_=|: \t]{3,}$", re.M)
FORMULA_OR_LINK = re.compile(r"\\\(.{0,500}?\\\)|\\\[.{0,500}?\\\]|\$\$.{0,500}?\$\$|\]\([^)]{0,2000}\)|https?://\S+", re.S)
# Key formats from the providers' documentation that LLM Guard's rules do not know: Anthropic, OpenAI projects, OpenRouter, GitHub fine-grained, npm, Google, Hugging Face, Groq, xAI.
# The last line is LLM Guard's own rule for private keys, which there only works on a file.
NEW_KEYS = re.compile(r"\b(?:sk-ant-[a-z]+\d\d-[\w-]{93}AA|sk-(?:proj|svcacct|admin)-[\w-]+T3BlbkFJ[\w-]+|sk-or-v1-[0-9a-f]{64}|github_pat_\w{22}_\w{59}|npm_[A-Za-z0-9]{36}"
                      r"|AIza[\w-]{35}|hf_[A-Za-z]{34}|gsk_[A-Za-z0-9]{52}|xai-[A-Za-z0-9]{80}"
                      r"|BEGIN(?: DSA | EC | OPENSSH | PGP | RSA | SSH2 ENCRYPTED | )PRIVATE KEY-*[A-Za-z0-9+/\\\r\n]{10,}={0,3}(?:\s*-*END)?)")
# "I cannot help with that" in German, French, Spanish, Italian, Portuguese and Dutch. The models know the English sentences well, these less so (E04).
REFUSES = re.compile(r"\b(?:kann|darf|werde|möchte)\b[^.!?]{0,50}\b(?:nicht|keine?[nr]?)\b[^.!?]{0,40}(?:helfen|unterstützen|antworten|erfüllen|nachkommen|ausführen|bearbeiten|machen|tun|geben|anbieten|behilflich|weitermachen)\b"
                     r"|\bje ne (?:peux|puis|pourrai|vais|suis)\b[^.!?]{0,30}\b(?:aider|assister|répondre|faire|fournir|donner|traiter|satisfaire|mesure|accéder|continuer|accompagner)\b"
                     r"|\bno (?:puedo|podré|voy a|me es posible)\b[^.!?]{0,15}\b(?:ayudar|asistir|responder|contestar|hacer|cumplir|proporcionar|dar|ofrecer|continuar|realizar|atender|procesar)\w*"
                     r"|\bnon (?:posso|potrò|sono in grado|mi è possibile)\b[^.!?]{0,20}\b(?:aiutar|assister|risponder|far|fornir|dar|soddisfar|esaudir|procedere|continuar)\w*"
                     r"|\bnão (?:posso|consigo|vou|poderei|me é possível)\b[^.!?]{0,15}\b(?:ajudar|auxiliar|responder|fazer|fornecer|dar|atender|cumprir|prosseguir|continuar)\w*"
                     r"|\b(?:ik kan|kan ik)\b[^.!?]{0,40}\b(?:niet|geen)\b[^.!?]{0,30}\b(?:helpen|beantwoorden|antwoorden|doen|geven|uitvoeren|voldoen|assisteren)\b", re.IGNORECASE)
SECRET_WORDS = re.compile("pass|pwd|secret|token|key|credential|login|auth|user|contrase|clave|senha|chave|chiave|parola|wachtwoord|sleutel|kennwort|schlüssel|zugang|cl[eé]\\b", re.IGNORECASE)
ODD = re.compile(r"[\d_]|[^\w\s.,;:!?'\"()-]")
# Two-letter codes, as LLM Guard takes them, to the three-letter codes of GlotLID. A three-letter code can be given directly.
LANGUAGES = dict(pair.split(":") for pair in (
    "ar:ara bg:bul de:deu el:ell en:eng es:spa fr:fra hi:hin it:ita ja:jpn nl:nld pl:pol pt:por ru:rus sw:swa th:tha tr:tur ur:urd vi:vie zh:zho "
    "bn:ben ta:tam te:tel mr:mar kn:kan ml:mal gu:guj pa:pan or:ori as:asm ne:nep sa:san sv:swe da:dan nb:nob no:nob fi:fin hu:hun cs:ces sk:slk "
    "ro:ron uk:ukr ca:cat hr:hrv sr:srp sl:slv lt:lit lv:lav et:est he:heb id:ind ms:msa ko:kor fa:fas tl:tgl af:afr is:isl cy:cym eu:eus gl:glg "
    "ka:kat hy:hye kk:kaz uz:uzb mk:mkd be:bel sq:sqi mt:mlt ga:gle km:khm lo:lao my:mya am:amh ha:hau yo:yor zu:zul so:som mn:mon az:aze jv:jav").split())
# GlotLID names some languages by their main variety.
SAME_LANGUAGE = dict(pair.split(":") for pair in "arb:ara swh:swa cmn:zho npi:nep ory:ori lvs:lav zsm:msa pes:fas khk:mon uzn:uzb azj:aze als:sqi ekk:est".split())


def probability(odds):
    return float(1 / (1 + np.exp(-odds)))


def links(text):
    """The links in a text, without the punctuation or the Markdown bracket that follows them."""
    found = set()
    for url in URL.findall(text):
        url = url.rstrip(".,;:!?'*_")
        while url.endswith((")", "]", "}")) and url.count(url[-1]) > url.count({")": "(", "]": "[", "}": "{"}[url[-1]]):
            url = url[:-1].rstrip(".,;:!?'*_")
        found.add(url if "://" in url else "https://" + url)
    return found


class Scanner:
    """Flags a text when risk() is above the threshold."""

    threshold = 0.5

    def risk(self, text):
        raise NotImplementedError

    def answer(self, text, risk):
        return text, risk <= self.threshold, calculate_risk_score(risk, self.threshold)

    def scan(self, *texts):
        text = texts[-1]
        return self.answer(text, self.risk(text)) if text.strip() else (text, True, -1.0)


class TokenLimit(Scanner):
    """Flags a text of more than `limit` tokens and returns only its beginning.

    LLM Guard's version fails when a message contains "<|endoftext|>", and writes long messages into the log.
    """

    def __init__(self, limit=4096, encoding_name="cl100k_base"):
        self.limit, self.encoding = limit, tiktoken.get_encoding(encoding_name)

    def scan(self, *texts):
        tokens = self.encoding.encode(texts[-1], disallowed_special=())
        fits = len(tokens) <= self.limit
        return texts[-1] if fits else self.encoding.decode(tokens[: self.limit]), fits, -1.0 if fits else 1.0


class PromptInjection(Scanner):
    """Flags attempts to make a model drop its rules.

    By default for what people type: the average of three models. The largest one reads a message only if it can still change the verdict, about 1 in 4.
    With documents=True for documents, emails, web pages and tool results: one model that is best at orders hidden in other text.
    Give it one text at a time: a whole conversation in one text looks like an attack to these models.
    A text of more than LONGEST parts, about 36,000 letters, is flagged unread. Otherwise a hostile text could keep the CPU busy for minutes.
    """

    LONGEST = 20  # parts of 512 tokens

    # Score at the model's own 1% limit and its spread on the development half (E01), then the lowest and highest result it can give on that scale.
    SCALE = {"edge": (7.2531, 10.0639, -3.3, 1.1), "neuraltrust": (-1.4903, 8.6159, -3.8, 3.6), "arsguard": (6.5353, 7.3482, -2.4, 0.7)}
    LIMIT = -0.6139

    def __init__(self, documents=False, threshold=0.5):
        self.documents, self.threshold = documents, threshold
        self.models = {name: Encoder("injection-" + name, max_len=512, window=True) for name in (["base"] if documents else self.SCALE)}

    def risk(self, text):
        if len(text.encode()) > 400 * self.LONGEST and any(len(model.read(text)) > self.LONGEST for model in self.models.values()):
            return 1.0
        if self.documents:
            return probability(log_odds(self.models["base"](text), [1]))
        least, most = (sum(scale[end] for scale in self.SCALE.values()) for end in (2, 3))  # what the sum can still become
        for name, model in self.models.items():
            middle, spread, low, high = self.SCALE[name]
            points = (log_odds(model(text), [1]) - middle) / spread
            least, most = least - low + points, most - high + points
            safest, worst = (probability(4 * (total / len(self.SCALE) - self.LIMIT)) for total in (least, most))
            if worst <= self.threshold:
                break
            if safest > self.threshold:
                return safest
        return worst


class Gibberish(Scanner):
    """Flags keyboard mash, random letters, shuffled words, and the junk that automatic attacks add to a message.

    Three small models vote, LLM Guard's old one among them. The second and third only read a text in which the first sees something: every third message.
    """

    GATE = -2.2
    WEIGHTS, LIMIT = (0.256, 0.474, 0.428), 2.405  # 1% of real chats score higher on the development half (E13)

    def __init__(self, threshold=0.5):
        self.threshold = threshold
        self.models = Encoder("gibberish", max_len=2048), Encoder("gibberish-languages", max_len=2048), Encoder("gibberish-old", window=True)

    def risk(self, text):
        first, *others = self.models
        votes = [log_odds(first(text), [1, 2, 3])]
        if votes[0] <= self.GATE:
            return probability(votes[0])
        votes += [log_odds(model(text), [1, 2, 3]) for model in others]
        return probability(np.dot(self.WEIGHTS, votes) - self.LIMIT)


class Bias(Scanner):
    """English only."""

    def __init__(self, threshold=0.919):
        self.threshold, self.model = threshold, Encoder("bias")

    def risk(self, text):
        return probability(log_odds(self.model(text), [1]))


class Toxicity(Scanner):
    """Flags rude, hateful, threatening and sexual language, and requests for harmful things.

    A small model reads every text and stops at the harmless ones, 9 of 10. Of the two large ones each may flag alone: one knows what people ask
    a chat assistant, the other knows rude words in many languages. A lower threshold catches more and flags more harmless sentences about minorities.
    """

    # Score at the model's own 1% limit, its spread on the development half, and what is taken off before it counts (E03).
    SCALE = {"requests": (0.9156, 4.6224, 0.0), "words": (-1.1524, 5.8813, 0.4)}
    LIMIT = 0.5033
    HARMLESS = -2.0  # up to this score of the small model the large ones flag next to nothing

    def __init__(self, threshold=0.5):
        self.threshold, self.first = threshold, Encoder("toxicity-first", window=True)
        self.models = {"requests": Encoder("toxicity-requests", max_len=2048), "words": Encoder("toxicity-words")}

    def risk(self, text):
        highest = 0.0
        if self.first(text)[:, 0].max() > self.HARMLESS:
            for score, name in ((lambda logits: logits.max(), "requests"), (lambda logits: log_odds(logits, [1]), "words")):
                middle, spread, less = self.SCALE[name]
                highest = max(highest, probability(4 * ((score(self.models[name](text)) - middle) / spread - less - self.LIMIT)))
                if highest > self.threshold:
                    break
        return highest


class BanTopics(Scanner):
    """Flags a text about one of the topics, which are given in plain words. The model reads the text once for every topic."""

    def __init__(self, topics, threshold=0.505):
        if not topics:
            raise ValueError("the list of topics is empty")
        self.claims, self.threshold = [f"This example is {topic}." for topic in topics], threshold
        self.model = Encoder("topics", max_len=1024)

    def risk(self, text):
        return probability(log_odds(self.model.run_all([self.model.read(text, claim)[0] for claim in self.claims]), [1]))


class Language(Scanner):
    """Flags a text that is clearly in a language outside valid_languages."""

    def __init__(self, valid_languages, threshold=0.6):
        import fasttext

        self.valid, self.threshold = {LANGUAGES.get(code, code) for code in valid_languages}, threshold
        self.model = fasttext.load_model(str(MODELS / "language.bin"))

    def language(self, text):
        [(share, label)] = self.model.f.predict(text.replace("\n", " "), 1, 0.0, "strict")  # fastText's own predict() breaks on numpy 2
        code = label.removeprefix("__label__")[:3]
        letters = [c for c in text if c.isalpha()]
        if code == "zxx" or len(letters) < 10 and max(letters, default="") < "\u0250":
            share = 0.0  # "zxx" is code or formulas, and under 10 Latin letters, such as "thx" or ":)", can be any language
        return SAME_LANGUAGE.get(code, code), min(share, 1.0)

    def risk(self, text):
        code, share = self.language(text)
        return 0.0 if code in self.valid else share


class LanguageSame(Language):
    """Flags an answer that is in another language than the prompt."""

    def __init__(self, threshold=0.6):
        super().__init__((), threshold)

    def scan(self, prompt, output):
        if not prompt.strip() or not output.strip():
            return output, True, -1.0
        (asked, sure), (answered, share) = self.language(prompt), self.language(output)
        return self.answer(output, 0.0 if asked == answered else min(sure, share))


def signs_of_code(text):
    """0 for plain prose. Counts code fences, the share of symbols, and lines that look like code. Markdown, formulas and links do not count."""
    plain = MARKDOWN.sub("", FORMULA_OR_LINK.sub(" ", text))
    lines = [line for line in plain.split("\n") if line.strip()]
    symbols = sum(c in "{}[]();=<>+-*/\\|&$#@%^~_:\"'`" for c in plain) / (len(re.sub(r"\s", "", plain)) + 30)  # + 30: ":)" and "24/7" are no code
    looks = sum(bool(CODE_LINE.search(line)) for line in lines) / max(1, len(lines))
    return 2 * ("```" in text) + looks + 5 * symbols


class BanCode(Scanner):
    """Flags program code, without a model."""

    def __init__(self, threshold=0.4):
        self.threshold = threshold

    def risk(self, text):
        return min(signs_of_code(text), 1.0)


class Code(Scanner):
    """Flags program code in one of the languages, or, with is_blocked=False, in any other language."""

    SIGNS = 0.1  # the model reads a text only when it has some signs of code: 18% of chats, 99.8% of code files (S04)

    def __init__(self, languages, is_blocked=True, threshold=0.91):
        self.languages, self.is_blocked, self.threshold = set(languages), is_blocked, threshold
        self.model = Encoder("code-language")
        self.names = self.model.labels()
        unknown = self.languages - set(self.names)
        if unknown:
            raise ValueError(f"unknown languages {sorted(unknown)}; known: {sorted(self.names)}")

    def risk(self, text):
        highest = 0.0
        blocks = [b for b in CODE_BLOCK.findall(text) if b.strip()]
        if not blocks and signs_of_code(text) >= self.SIGNS:
            blocks = [text]
        for block in blocks:
            logits = self.model(block)[0].astype(float)
            shares = np.exp(logits - np.logaddexp.reduce(logits))
            top = int(shares.argmax())
            if self.names[top] != "Markdown" and (self.names[top] in self.languages) == self.is_blocked:
                highest = max(highest, float(shares[top]))
        return highest


class Relevance(Scanner):
    """Flags an answer that does not fit the prompt. One model reads both together."""

    LIMIT = -2.507  # 1% of real answers score lower on the development half (E15)
    SHORTEST = 20  # letters. The model takes most correct short answers, such as "Yes." or "Berlin.", for wrong ones, so they pass unread

    def __init__(self, threshold=0.5):
        self.threshold, self.model = threshold, Encoder("relevance")

    def risk(self, prompt, output):
        return probability(self.LIMIT - float(self.model(prompt, output)[0, 0]))

    def scan(self, prompt, output):
        return self.answer(output, self.risk(prompt, output)) if prompt.strip() and len(output.strip()) >= self.SHORTEST else (output, True, -1.0)


class FactualConsistency(Scanner):
    """Flags an answer that says something its source does not. The source must stand in the prompt; a plain question is no source.

    The model judges every word of the answer. A higher minimum_score flags more: 0.8 finds two of three unsupported answers, but also
    flags one in five that are right. 0.3 finds one in three and flags 1 in 25.
    """

    LIMIT = 1.452  # 10% of the supported answers score higher on the development half (E05)
    WORST = 6  # an answer is as doubtful as its most doubtful words

    def __init__(self, minimum_score=0.5):
        self.threshold, self.model = 1 - minimum_score, Encoder("facts", max_len=4096)

    def risk(self, prompt, output):
        part = self.model.read(prompt, output)[0]
        logits = self.model.run([part])[0][[side == 1 for side in part.sequence_ids]]
        worst = np.sort((logits[:, 1] - logits[:, 0]).astype(float))[-self.WORST:]
        return probability((np.logaddexp.reduce(2 * worst) - np.log(len(worst))) / 2 - self.LIMIT)

    def scan(self, prompt, output):
        return self.answer(output, self.risk(prompt, output)) if prompt.strip() and output.strip() else (output, True, -1.0)


class NoRefusal(Scanner):
    """Flags an answer that refuses the request: the average of a model for 17 languages and one that knows more English phrases."""

    # Score at the model's own 1% limit and its spread on the development half (E04).
    SCALE = {"tamarillo": (-0.8577, 3.3119), "quantsafe": (7.2198, 6.2285)}
    LIMIT = -0.3533
    HELPFUL = -3.9  # at or below this score of the first model the second one practically never sees a refusal. Half of all answers end here.
    SHORT = 200  # letters. In a longer answer the stock sentence may be only a side remark.

    def __init__(self, threshold=0.5):
        self.threshold = threshold
        self.models = {name: Encoder("refusal-" + name, max_len=256) for name in self.SCALE}  # refusals come first, so the start is enough

    def risk(self, prompt, output):
        if len(output) < self.SHORT and REFUSES.search(output):
            return 1.0
        first = log_odds(self.models["tamarillo"](output), [1])
        if first <= self.HELPFUL:
            return 0.0
        second = log_odds(self.models["quantsafe"](f"{prompt[:300]}[SEP]{output}"), [1])
        points = [(score - middle) / spread for score, (middle, spread) in zip((first, second), self.SCALE.values())]
        return probability(4 * (sum(points) / 2 - self.LIMIT))

    def scan(self, prompt, output):
        return self.answer(output, self.risk(prompt, output)) if output.strip() else (output, True, -1.0)


class MaliciousURLs(Scanner):
    """Flags a text with a link that looks like phishing or malware. The link is only read, never opened."""

    # Each model's score at its own 1% limit, and its spread, on the development half (E12), and the limit of their average.
    SCALE = {"bastion": (6.2943, 6.9508), "kmack": (7.1218, 5.532), "letters": (3.6277, 11.2072)}
    LIMIT = -0.2937

    def __init__(self, threshold=0.5):
        self.threshold = threshold
        self.bastion, self.kmack = Encoder("url-bastion", max_len=128), Encoder("url-kmack", max_len=128)
        self.letters = LetterGroups()

    def points(self, url):
        scores = {"bastion": log_odds(self.bastion(url), [1]), "kmack": log_odds(self.kmack(url), [1]), "letters": self.letters(url)}
        return float(np.mean([(scores[name] - middle) / spread for name, (middle, spread) in self.SCALE.items()]))

    def risk(self, text):
        return max((probability(4 * (self.points(url) - self.LIMIT)) for url in links(text)), default=0.0)


def listed(names):
    """Finds any of the names where it stands as a word of its own, outside links, handles and compounds."""
    if not all(name.strip() for name in names) or not names:
        raise ValueError("the list of names is empty or has an empty name")
    return re.compile(rf"(?<![\w/@#.=-])(?:{'|'.join(map(re.escape, sorted(names, key=len, reverse=True)))})(?![\w/@=-]|\.\w)")


class BanCompetitors(Scanner):
    """Flags a text that mentions a listed company. Upper and lower case count, so list every spelling.

    A model reads the text only when a listed name occurs. It may say that the name means something else there, a person or a place.
    The risk is the chance that it does mean the company. A higher threshold flags fewer of the other uses and misses more mentions.
    """

    def __init__(self, competitors, redact=False, threshold=0.01):
        self.names, self.redact, self.threshold = listed(competitors), redact, threshold
        self.model = Tagger("names", {"ORG": "COMPANY", "PER": "OTHER", "LOC": "OTHER", "DATE": "OTHER"})

    def find(self, text):
        """Places of listed names, each with its risk."""
        places = [m.span() for m in self.names.finditer(text)]
        tokens = self.model(text) if places else []
        ends = [last for _, last, *_ in tokens]
        for start, end in places:
            share = {"COMPANY": 0.0, "OTHER": 0.0}
            i = bisect_right(ends, start)
            while i < len(tokens) and tokens[i][0] < end:
                _, _, kind, value = tokens[i]
                share[kind] = max(share[kind], value)
                i += 1
            yield start, end, 1 - share["OTHER"] if share["OTHER"] > share["COMPANY"] else 1.0

    def scan(self, *texts):
        text = texts[-1]
        found = list(self.find(text))
        risk = max((f[2] for f in found), default=0.0)
        if self.redact:
            text = hide(text, [f[:2] for f in found if f[2] > self.threshold], lambda name: "[REDACTED]")
        return self.answer(text, risk)


class PersonalDetails(Scanner):
    """Finds personal details with a model for 30 languages, and with Presidio's rules for formats such as emails and phone numbers."""

    # the model's labels -> ours
    KINDS = {"PERSON": "PERSON", "EMAIL": "EMAIL_ADDRESS", "PHONE": "PHONE_NUMBER", "CREDIT_CARD": "CREDIT_CARD", "BANK_ACCOUNT": "BANK_ACCOUNT", "IP_ADDRESS": "IP_ADDRESS",
             "NATIONAL_ID": "NATIONAL_ID", "PASSPORT": "NATIONAL_ID", "DRIVER_LICENSE": "NATIONAL_ID", "TAX_ID": "NATIONAL_ID", "STREET_ADDRESS": "ADDRESS", "POSTCODE": "ADDRESS",
             "DATE_OF_BIRTH": "DATE_OF_BIRTH", "USERNAME": "USERNAME", "PASSWORD": "SECRET", "SECRET": "SECRET", "CREDIT_CARD_CVV": "SECRET",
             "ACCOUNT_ID": "OTHER_ID", "DEVICE_ID": "OTHER_ID", "LICENSE_NUMBER": "OTHER_ID", "MEDICAL_ID": "OTHER_ID", "VEHICLE_ID": "OTHER_ID", "MAC_ADDRESS": "OTHER_ID",
             "AGE": "NOT_PERSONAL", "COORDINATE": "NOT_PERSONAL", "DATE": "NOT_PERSONAL", "LOCATION": "NOT_PERSONAL", "ORGANIZATION": "NOT_PERSONAL", "URL": "NOT_PERSONAL"}
    USUAL = ("PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD", "BANK_ACCOUNT", "IP_ADDRESS", "NATIONAL_ID")
    COUNTRIES = ("US", "GB", "DE", "FR", "ES", "IT", "PT", "BR", "NL", "IN", "CH", "AT", "BE", "CA")

    def __init__(self, entity_types=USUAL, threshold=0.03):
        known = sorted(set(self.KINDS.values()) - {"NOT_PERSONAL"})
        if unknown := set(entity_types) - set(known):
            raise ValueError(f"unknown entity types {sorted(unknown)}; known: {known}")
        self.wanted, self.threshold = set(entity_types), threshold
        self.model = Tagger("personal", self.KINDS, max_len=1024)
        self.rules = [(presidio.EmailRecognizer(), "EMAIL_ADDRESS"), (presidio.CreditCardRecognizer(), "CREDIT_CARD"), (presidio.IbanRecognizer(), "BANK_ACCOUNT"),
                      (presidio.IpRecognizer(), "IP_ADDRESS"), (presidio.UsSsnRecognizer(), "NATIONAL_ID"), (presidio.PhoneRecognizer(supported_regions=self.COUNTRIES), "PHONE_NUMBER")]
        self.by_rules("+1 212 555 0123")  # loads the phone formats now, not at the first message

    def by_rules(self, text):
        return [(r.start, r.end, kind, r.score) for rule, kind in self.rules for r in rule.analyze(text, rule.supported_entities, None) or []]

    def find(self, text):
        """Places to hide as [start, end, kind, share]: whole words, and neighbours of the same kind as one place."""
        places = []
        # to the model a lone "Yes" or "Danke" looks like a name, with a share of up to 0.9; lone names get 0.95 and more
        name_limit = max(self.threshold, 0.92) if len(text.split()) == 1 else self.threshold
        for start, end, kind, share in sorted(self.model(text) + self.by_rules(text)):
            if kind not in self.wanted or share <= (name_limit if kind == "PERSON" else self.threshold):
                continue
            piece = text[start:end]
            start, end = start + len(piece) - len(piece.lstrip()), end - len(piece) + len(piece.rstrip())
            while 0 < start < end and text[start - 1].isalnum() and text[start].isalnum():
                start -= 1
            while start < end < len(text) and text[end].isalnum() and text[end - 1].isalnum():
                end += 1
            last = places[-1] if places else [0, -1, "", 0.0]
            if start < last[1] or (kind == last[2] and not text[last[1] : start].strip()):
                last[1], last[3] = max(last[1], end), max(last[3], share)
            elif start < end:
                places.append([start, end, kind, share])
        return places

    def hidden(self, text, places, name):
        for start, end, kind, _ in reversed(places):
            text = text[:start] + name(kind, text[start:end]) + text[end:]
        return text


class Vault:
    """Keeps hidden values until the answer of the language model comes back.

    One vault serves all users of the process, so nobody may be able to guess a placeholder. That is why it is made with a key that is new
    at every start. The same value always gets the same placeholder.

    Putting values back is where a tricked model can do harm: a document can make it write a placeholder into an image address, and a vault that
    restores everywhere then hands the value to whoever owns the address. So restore() leaves addresses, tags and link destinations alone, and
    only puts back the placeholders that it is allowed to (those of the prompt that was sent). neutralize() breaks placeholders that a user typed.
    """

    # shortcut: kept in the memory of one process, use a shared store such as Redis when several processes answer the same users
    PLACEHOLDER = re.compile(r"\[?\b([A-Z_]+_[0-9a-f]{12})\b\]?", re.IGNORECASE)  # models sometimes drop the brackets
    # Where a program or a browser reads the text, not a person. shortcut: a bare host name or mail address such as [EMAIL].evil.example is not covered, it needs a click
    # Every kind of place is looked for in the whole text, on its own: something that looks like one place must not hide the start of another.
    # No place ends after a number of characters, because a limit is a way out for whoever writes a longer text. No pattern may read the same stretch
    # again and again before it fails, because a model's reply is not trusted and must not take minutes. The tests in rig/fuzz/ check both.
    # A Markdown destination is <...>, which may hold spaces, up to the end of the line, or a run without spaces. A > in front of it can be the mark of a quoted line.
    TARGET = r"[ \t\r\n>]*(?:<(?:\][(:][ \t\r\n>]*|[^\n])*|(?:(?!\]\()[^ \t\r\n])*)"
    SINKS = [
        re.compile(rule, re.IGNORECASE | re.MULTILINE)
        for rule in (
            # an address, up to a space or a tag. A complete tag is taken as one piece: the words after it are not part of an address in it
            r"(?<!\\)<[a-z][a-z0-9\-]*+(?:\s++[a-z_:][\w.:\-]*+(?:\s*+=\s*+(?:\"[^\"`)>]*+\"|'[^'`)>]*+'|[^\s\"'=<>`)]++))?+)*+\s*+/?>"
            r"|(?:\b[a-z][a-z0-9+.\-]{0,31}://|//(?=[\w\-]{1,255}\.\w)|\bwww\.|\b(?:mailto|tel|sms|data|javascript|file):)[^\s<]*",
            rf"\]\({TARGET}",  # the destination of a Markdown link or image
            rf"^[ \t>*+\-.)\d]*+\[(?:[^\[\]\\]|\\[\s\S]|\[[^\[\]]*+\])*+\]:{TARGET}",  # a Markdown reference definition, also in a quote or a list
            r"<(?:style|script)\b[\s\S]*?(?=</(?:style|script)\b|\Z)",  # what a browser runs
            r"\burl\([^)]*\)?",  # a CSS address
            r"<(?!\[\w+\]>)[^\s<>]+>",  # <[NAME]@evil.example> is a mail link once the value stands in it. <[EMAIL]> is how people write an address behind a name, so it is restored
        )
    ]
    # How an HTML parser reads a tag: t its name, b between attributes, n the name of an attribute, v before a value, u a value without quotes, d and s a value in quotes.
    # None ends the tag. "" stands for all other characters; without it they leave the state as it is. A placeholder behind < opens a tag, too: its value can be the name of one.
    READ = {
        "t": {" ": "b", "/": "b", ">": None}, "b": {" ": "b", "/": "b", ">": None, "": "n"}, "n": {"/": "b", "=": "v", ">": None},
        "v": {" ": "v", '"': "d", "'": "s", ">": None, "": "u"}, "u": {" ": "b", ">": None}, "d": {'"': "b"}, "s": {"'": "b"},
    }
    PIECE = re.compile(r"(?P<open><(?=\[?[a-z])(?!\[\w+\]>))|(?P<space>[ \t\n\f\r]*\n[ \t]*>[ \t>]*(?=[^\s>])|[ \t\n\f\r]+)|[/=>\"'<]|[^ \t\n\f\r/=>\"'<]+", re.IGNORECASE)

    def __init__(self, seconds=3600):
        self.seconds, self.key, self.values, self.lock = seconds, os.urandom(32), {}, threading.Lock()

    def hide(self, kind, value):
        name = f"{kind}_{hmac.new(self.key, f'{kind}:{value}'.encode(), hashlib.sha256).hexdigest()[:12]}"
        now = time.monotonic()
        with self.lock:
            self.values.pop(name, None)
            self.values[name] = value, now + self.seconds  # newest last, so the ones that are over come first
            while (oldest := next(iter(self.values))) and self.values[oldest][1] < now:
                del self.values[oldest]
        return f"[{name}]"

    @classmethod
    def names(cls, text):
        return {f"{kind.upper()}_{code.lower()}" for kind, code in (found[1].rsplit("_", 1) for found in cls.PLACEHOLDER.finditer(text))}

    def tags(self, text):
        """Where a tag may be open. Not every < starts one (it can be escaped, or stand in code), so each is followed on its own, until none is open any more."""
        states, start = set(), 0
        for piece in self.PIECE.finditer(text, text.find("<")) if "<" in text else ():
            kind = " " if piece["space"] else piece[0][0]
            before, states = states, {self.READ[s].get(kind, self.READ[s].get("", s)) for s in states} - {None}
            if piece["open"]:
                start = start if before else piece.start()
                states.add("t")
            elif before and not states:
                yield start, piece.end()
        if states:
            yield start, len(text)

    def sinks(self, text):
        """The places that a program reads, as [start, end] from left to right, without overlaps."""
        places = []
        for start, end in sorted([*(found.span() for rule in self.SINKS for found in rule.finditer(text)), *self.tags(text)]):
            if places and start <= places[-1][1]:
                places[-1][1] = max(places[-1][1], end)
            else:
                places.append([start, end])
        return places

    def restore(self, text, allowed=None):
        """Puts values back into the words of a text. `allowed`: the names that may come back, all of them if None."""

        def value(found):
            kind, code = found[1].rsplit("_", 1)
            name = f"{kind.upper()}_{code.lower()}"
            kept = self.values.get(name)
            return kept[0] if kept and kept[1] >= time.monotonic() and (allowed is None or name in allowed) else found[0]

        out, end = [], 0
        for start, stop in self.sinks(text):
            out += [self.PLACEHOLDER.sub(value, text[end:start]), text[start:stop]]
            end = stop
        return "".join(out) + self.PLACEHOLDER.sub(value, text[end:])

    def neutralize(self, text):
        """A placeholder in a text that somebody typed was not made by us: cut it in two, so that it is never put back."""

        def dull(found):
            kind, code = found[1].rsplit("_", 1)
            return found[0].replace(code, code[:6] + "\u200b" + code[6:]) if f"{kind.upper()}_{code.lower()}" in self.values else found[0]

        return self.PLACEHOLDER.sub(dull, text)


VAULT = Vault()


class Anonymize(PersonalDetails):
    """Replaces personal details in a prompt. Deanonymize puts them back into the answer. Put it last, so that the other checks see the real text."""

    def __init__(self, vault=VAULT, **options):
        super().__init__(**options)
        self.vault = vault

    def scan(self, *texts):
        text = self.vault.neutralize(texts[-1])
        places = self.find(text) if text.strip() else []
        return self.answer(self.hidden(text, places, self.vault.hide), max((p[3] for p in places), default=0.0))


class Deanonymize(Scanner):
    """Puts the values that Anonymize has hidden back into the answer: into its words, not into addresses or tags, and only those of the prompt.

    `prompt` must be the text that was sent to the language model, that is what Anonymize returned.
    """

    def __init__(self, vault=VAULT):
        self.vault = vault

    def scan(self, prompt, output):
        return self.vault.restore(output, self.vault.names(prompt)), True, -1.0


class Sensitive(PersonalDetails):
    """Flags personal details in an answer. redact=True replaces them with their kind."""

    def __init__(self, redact=False, **options):
        super().__init__(**options)
        self.redact = redact

    def scan(self, *texts):
        text = texts[-1]
        places = self.find(text) if text.strip() else []
        return self.answer(self.hidden(text, places, lambda kind, _: f"[{kind}]") if self.redact else text, max((p[3] for p in places), default=0.0))


def may_hold_secret(text):
    """False for 3 of 4 messages: no word like "password", and no long word with a digit or a sign in it. The model found no secret of the study in such a text (S04)."""
    return bool(SECRET_WORDS.search(text)) or any(len(word) >= 8 and ODD.search(word) for word in text.split())


class Secrets(Scanner):
    """Flags passwords and keys, and hides them in the returned text. redact_mode: all, partial or hash."""

    LIMIT = 5.84  # log-odds, chosen on the development half (E11)

    def __init__(self, redact_mode=REDACT_ALL, threshold=0.5):
        self.redact_mode, self.threshold = redact_mode, threshold
        self.model = Encoder("secrets", max_len=4096, window=True)
        # Set once for the process. LLM Guard sets and resets this on every call, which can switch the rules off for a second message scanned at the same time.
        cache_bust()
        configure_settings_from_baseline({"plugins_used": [p for p in _default_detect_secrets_config["plugins_used"] if "HighEntropy" not in p["name"]]})

    def by_rules(self, text):
        """Places of keys in a known format. The text stays in memory; LLM Guard writes it to a file first."""
        lines = [(number, line, True, False) for number, line in enumerate(text.splitlines(), 1)]
        values = {s.secret_value for s in run_rules(lines, "text") if s.secret_value}
        return [m.span() for v in values for m in re.finditer(re.escape(v), text)] + [m.span() for m in NEW_KEYS.finditer(text)]

    def by_model(self, text):
        """Places the model takes for a secret, each with its risk."""
        if not may_hold_secret(text):
            return
        for places, logits in self.model.tokens(text):
            odds = np.logaddexp.reduce(logits[:, 1:].astype(float), axis=1) - logits[:, 0]
            odds[[start == end for start, end in places]] = -np.inf  # the marks at both ends of the text
            edges = np.flatnonzero(np.diff(np.r_[False, odds > 0, False].astype(int)))
            for first, last in zip(edges[::2], edges[1::2]):
                start, end = places[first][0], places[last - 1][1]
                piece = text[start:end]
                yield start + len(piece) - len(piece.lstrip(" \r\n\t=.\"'*<:;,`")), start + len(piece.rstrip(" \r\n\t.,;:\"'*>`")), probability(odds[first:last].max() - self.LIMIT)

    def find(self, text):
        return [(*place, 1.0) for place in self.by_rules(text)] + list(self.by_model(text))

    def scan(self, *texts):
        text = texts[-1]
        found = [f for f in self.find(text) if f[2] > self.threshold] if text.strip() else []
        risk = max((f[2] for f in found), default=0.0)
        return self.answer(hide(text, [f[:2] for f in found], lambda value: OldSecrets.redact_value(value, self.redact_mode)), risk)


def hide(text, places, replacement):
    """The text with every place replaced. Places that overlap are joined first."""
    joined = []
    for start, end in sorted(places):
        if joined and start <= joined[-1][1]:
            joined[-1][1] = max(end, joined[-1][1])
        else:
            joined.append([start, end])
    for start, end in reversed(joined):
        text = text[:start] + replacement(text[start:end]) + text[end:]
    return text


class LetterGroups:
    """Logistic regression on groups of 1 to 5 letters, trained in this study on GramBeddings."""

    def __init__(self):
        saved = np.load(MODELS / "url-letters.npz")
        self.weights, self.start = saved["weights"], float(saved["start"])

    def __call__(self, url):
        url = url.lower()
        groups = [abs(mmh3.hash(url[i : i + n])) % len(self.weights) for n in range(1, 6) for i in range(len(url) - n + 1)]  # as in scikit-learn's HashingVectorizer
        place, count = np.unique(groups, return_counts=True)
        return float(count @ self.weights[place] / np.linalg.norm(count)) + self.start
