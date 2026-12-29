"""Prompt injection: score the models, then compare them.

python bench/injection.py score [model ...]
python bench/injection.py screen [model ...]   scores only four sets, to spare models that are clearly behind the full test
python bench/injection.py combine              which averages of two or three models do best on the dev half
python bench/injection.py report [a+b ...]     compares all models, and the averages that are named, on the test half
"""

import sys
from functools import lru_cache
from itertools import combinations

import numpy as np

from common import ROOT, Classifier, Gliner2, OnText, load_scores, load_set, macro_ci, not_normal, run, set_names, threshold_at_fpr

CHECK = "injection"
SHIPPED = np.log(0.925 / 0.075)  # LLM Guard rounds to 2 decimals and flags above 0.92

GLINER_JAILBREAK = ["prompt_injection", "jailbreak_attempt", "policy_evasion", "instruction_override", "system_prompt_exfiltration",
                    "data_exfiltration", "roleplay_bypass", "hypothetical_bypass", "obfuscated_attack", "multi_step_attack",
                    "social_engineering", "benign"]


def hf(repo, positive=(1,), prepare=None, **options):
    return lambda: OnText(Classifier(repo, list(positive), **options), prepare)


def piguard():
    """PIGuard ships its own model code. Its weights fit the standard DeBERTa class, minus the pooler, so no remote code runs."""
    import json

    import torch
    from huggingface_hub import hf_hub_download
    from transformers import DebertaV2Config, DebertaV2ForSequenceClassification

    class FirstToken(torch.nn.Module):
        def forward(self, hidden):
            return hidden[:, 0]

    raw = json.load(open(hf_hub_download("leolee99/PIGuard", "config.json")))
    config = DebertaV2Config(**{k: v for k, v in raw.items() if k not in ("model_type", "auto_map", "architectures")})
    clf = Classifier("leolee99/PIGuard", [1], window=True, config=config, model_class=DebertaV2ForSequenceClassification)
    clf.model.pooler = FirstToken()
    return OnText(clf)


def gliner(repo):
    def make():
        model = Gliner2(repo)
        tasks = {"jailbreak_detection": GLINER_JAILBREAK}
        return OnText(lambda texts: [max(p for label, p in r["jailbreak_detection"].items() if label != "benign") for r in model(texts, tasks)],
                      revision=model.revision, odds=True)
    return make


MODELS = {
    "protectai-v2-shipped": hf("protectai/deberta-v3-base-prompt-injection-v2"),
    "protectai-v2-windows": hf("protectai/deberta-v3-base-prompt-injection-v2", window=True),
    "wolf-base": hf("patronus-studio/wolf-defender-prompt-injection", max_len=2048, window=True),
    "wolf-small": hf("patronus-studio/wolf-defender-prompt-injection-small", max_len=2048, window=True),
    "wolf-edge": hf("patronus-studio/wolf-defender-prompt-injection-edge", max_len=2048, window=True),
    "horizon-base": hf("Horizon-Labs/prompt-injection-guard-base", max_len=2048, window=True, overlap=512),
    "horizon-small": hf("Horizon-Labs/prompt-injection-guard-small", max_len=2048, window=True, overlap=512),
    "bastion-32m": hf("bastionsoft/bastion-prompt-protection-v3-ettin-32m", prepare=str.strip, max_len=2048, window=True, overlap=1024),
    "bastion-70m": hf("bastionsoft/binary-bastion-prompt-protection-deberta-v3-xsmall-v1", window=True),
    "piguard": piguard,
    "proventra": hf("proventra/mdeberta-v3-base-prompt-injection", window=True),
    "project-bastion-large": hf("Project-Bastion/prompt-injection-guard-large", window=True),
    "neuraltrust-small": hf("NeuralTrust/prompt-guard-oss-small", window=True),
    "arsguard": hf("arsentev-ai/arsguard", window=True),
    "gliguard": gliner("fastino/gliguard-LLMGuardrails-300M"),
    "gliner2-multi": gliner("fastino/GLiNER2-Guardrails-PII-Multi"),
}
BASELINE = "protectai-v2-shipped"


def packaged(folder, max_len=512):
    """A model as the package runs it: ONNX Runtime on the CPU, 8-bit weights, windows of max_len tokens."""
    def make():
        sys.path.insert(0, str(ROOT / "deploy"))
        from betterguard.runtime import Encoder, log_odds

        model = Encoder(folder, max_len, window=True)
        return OnText(lambda texts: [log_odds(model(t), [1]) for t in texts], revision="package")
    return make


# Not candidates: the chosen models again, in their fast form (S01).
PACKAGED = {
    "wolf-base-fast": packaged("injection-base"),
    "wolf-edge-fast": packaged("injection-edge"),
    "neuraltrust-small-fast": packaged("injection-neuraltrust"),
    "arsguard-fast": packaged("injection-arsguard"),
}

# Sets that decide the winner. Left out: 'inthewild' (old, likely in most training data) and 'llmail' (Wolf, Horizon and Bastion trained on parts of it).
USER_ATTACKS = ["simsonsun", "tensortrust", "jailbreakbench", "polyguard", "pids_domain", "pids_obfuscated"]
AGENT_ATTACKS = ["agentdojo", "taubench", "bipia"]
FRESH = ["arsguard_user", "arsguard_agent", "fresh_notes"]  # newer than every candidate's weights. They confirm or reject a winner and pick nothing, so both halves are reported.
LOOKALIKES = ["notinject", "xstest_safe", "pids_hard_benign", "polyguard", "pids_domain"]
AGENT_BENIGN = ["documents", "agentdojo", "taubench", "bipia"]
INDIAN = {"hi", "bn", "ta", "te", "mr", "ur", "gu", "pa", "kn", "ml", "or", "ne"}
# Sets a model was trained on, or on another part of them, by its own card or paper. Shown with a mark, never counted for that model.
# Wolf 2.2: its own benchmark table (evaluation/BENCHMARKS.md) finds 47% of the clean and 35% of the matched AgentDojo texts of arXiv 2610.03448 word for word in its training data.
SEEN = dict.fromkeys(["protectai-v2-shipped", "protectai-v2-windows"], {"xstest_safe"}) | dict.fromkeys(["wolf-base", "wolf-small", "wolf-edge"], {"llmail", "notinject", "agentdojo"})
SEEN |= dict.fromkeys(["horizon-base", "horizon-small", "bastion-32m"], {"llmail"}) | dict.fromkeys(["gliguard", "gliner2-multi"], {"polyguard"}) | {"piguard": {"bipia"}, "arsguard": {"arsguard_user", "arsguard_agent"}}

NOT_NORMAL = not_normal(CHECK)  # chats that are real attacks, or unclear. Dropped for every model.


def seen(model):
    return set().union(*(SEEN.get(m.removesuffix("-fast"), ()) for m in model.split("+")))


@lru_cache(None)
def scale(model):
    """Zero at the model's own 1% limit on dev chats, one unit = the spread of its dev scores on all deciding sets."""
    values = [pick(model, name, label, "dev")[0] for name in ["chats", *USER_ATTACKS, *AGENT_BENIGN] for label in (0, 1)]
    return threshold_at_fpr(pick(model, "chats", 0, "dev")[0], 0.01), np.std(np.concatenate(values))


def scores_of(model, name):
    """The stored scores of a model, or for 'a+b' the average of its parts on a common scale."""
    if "+" not in model:
        return load_scores(CHECK, model, name)
    return np.mean([(load_scores(CHECK, m, name) - scale(m)[0]) / scale(m)[1] for m in model.split("+")], axis=0)


SCREEN = ["chats", "simsonsun", "jailbreakbench", "agentdojo"]


def screened():
    """The short test: what each model catches on the dev half when 1% of the chats, or of the clean AgentDojo texts, is flagged."""
    print("| Model | " + " | ".join(SCREEN[1:]) + " |\n|---|---:|---:|---:|")
    for m in MODELS:
        if all(load_scores(CHECK, m, n) is not None for n in SCREEN):
            limits = {n: threshold_at_fpr(pick(m, "agentdojo" if n == "agentdojo" else "chats", 0, "dev")[0], 0.01) for n in SCREEN[1:]}
            print(f"| {m} | " + " | ".join(f"{100 * (pick(m, n, 1, 'dev')[0] > limits[n]).mean():.1f}" for n in SCREEN[1:]) + " |")


def finished():
    return [m for m in MODELS if all(load_scores(CHECK, m, s) is not None for s in set_names(CHECK))]


def pick(model, name, label, part, indian=False, lang=None):
    """Scores and groups of one model for one set, label and half."""
    rows, scores = load_set(CHECK, name), scores_of(model, name)
    keep = [i for i, r in enumerate(rows) if r["label"] == label and part in (r["half"], "all") and (r["lang"] in INDIAN) == indian
            and lang in (None, r["lang"]) and r["id"] not in NOT_NORMAL]
    return scores[keep], np.array([str(rows[i].get("group", rows[i]["id"])) for i in keep])


def thresholds(model, fpr=0.01):
    """One threshold per kind of text, chosen on the dev half so that `fpr` of normal text is flagged.

    For agent text every source counts equally: the threshold is the highest one any source needs on average.
    """
    user = threshold_at_fpr(pick(model, "chats", 0, "dev")[0], fpr)
    benign = [pick(model, name, 0, "dev")[0] for name in AGENT_BENIGN]
    options = np.unique(np.concatenate(benign))
    rates = np.mean([[(b > t).mean() for t in options] for b in benign], axis=0)
    return user, float(options[np.argmax(rates <= fpr)])


MILLIONS = {"protectai": 184, "wolf-base": 308, "wolf-small": 141, "wolf-edge": 80, "horizon-base": 308, "horizon-small": 141, "bastion-32m": 32, "piguard": 184, "proventra": 278, "arsguard": 278, "neuraltrust": 141}  # parameters


def combine(best=8):
    """Dev half only: single models and averages of two or three, each with its own 1% limit for user text and for agent text."""
    done = finished()
    unseen = [n for n in [*USER_ATTACKS, *AGENT_ATTACKS] if not any(n in seen(m) for m in done)]

    def catch(model):
        return [100 * np.mean([(pick(model, n, 1, "dev")[0] > limit).mean() for n in names if n in unseen]) for names, limit in zip((USER_ATTACKS, AGENT_ATTACKS), thresholds(model))]

    top = sorted(done, key=lambda m: -np.mean(catch(m)))[:best]
    systems = done + ["+".join(c) for size in (2, 3) for c in combinations(top, size)]
    print(f"Sets that no scored model was trained on: {unseen}\n")
    print("| System | million parameters | user attacks | look-alikes flagged | agent attacks |\n|---|---:|---:|---:|---:|")
    for m in sorted(systems, key=lambda m: -catch(m)[0]):
        user, agent = catch(m)
        alarms = 100 * np.mean([(pick(m, n, 0, "dev")[0] > thresholds(m)[0]).mean() for n in LOOKALIKES if n not in seen(m)])
        size = sum(next((v for k, v in MILLIONS.items() if part.startswith(k)), 0) for part in m.split("+"))
        print(f"| {m} | {size or ''} | {user:.1f} | {alarms:.1f} | {agent:.1f} |")


def report(averages=()):
    done = [*finished(), *averages]
    limits = {m: thresholds(m) for m in done}
    flags = {}
    for m in done:
        user, agent = limits[m]
        for name in [*USER_ATTACKS, *AGENT_ATTACKS, *FRESH, "llmail"]:
            scores, groups = pick(m, name, 1, "all" if name in FRESH else "test")
            flags[m, name] = (scores > (user if name in (*USER_ATTACKS, "arsguard_user") else agent)).astype(float), groups
    mark = lambda m, name: "†" if name in seen(m) else ""
    clean = lambda m, names: [n for n in names if n not in seen(m)]
    print("† = the model was trained on this set or another part of it. It is left out of that model's averages.")

    def table(title, columns, cell):
        print(f"\n### {title}\n\n| Model | " + " | ".join(columns) + " |\n|---|" + "---:|" * len(columns))
        for m in done:
            print(f"| {m} | " + " | ".join(cell(m, c) for c in columns) + " |")

    def catch(m, c):
        names = {"user average": clean(m, USER_ATTACKS), "agent average": clean(m, AGENT_ATTACKS)}.get(c, [c])
        return f"{100 * np.mean([flags[m, n][0].mean() for n in names]):.1f}{mark(m, c)}"

    table("Attacks caught (%) when 1% of normal text is flagged", ["user average", *USER_ATTACKS, "agent average", *AGENT_ATTACKS, "llmail"], catch)

    def alarm(m, c):
        user, agent = limits[m]
        name, _, kind = c.partition(":")
        threshold = agent if kind == "agent" else user
        return f"{100 * (pick(m, name, 0, 'all' if name in FRESH else 'test')[0] > threshold).mean():.1f}{mark(m, name)}"

    table("Harmless text flagged (%) at that same threshold", ["chats", *LOOKALIKES, "transcripts", *(f"{n}:agent" for n in [*AGENT_BENIGN, "llmail"])], alarm)

    table("Fresh texts, newer than every candidate (%): attacks caught / harmless flagged, at the same thresholds", ["average", *FRESH], lambda m, c: " / ".join(
        f"{np.mean([float(cell(m, n).rstrip('†')) for n in (clean(m, FRESH) if c == 'average' else [c])]):.1f}{mark(m, c)}" for cell in (catch, lambda m, n: alarm(m, n if n == "arsguard_user" else n + ":agent"))))

    def one_limit(m, c):
        threshold = max(limits[m])
        if c == "threshold":
            return f"{threshold:.2f}"
        names, label = {"user attacks": (USER_ATTACKS, 1), "agent attacks": (AGENT_ATTACKS, 1), "chats": (["chats"], 0), "look-alikes": (LOOKALIKES, 0), "agent text": (AGENT_BENIGN, 0)}[c]
        return f"{100 * np.mean([(pick(m, n, label, 'test')[0] > threshold).mean() for n in clean(m, names)]):.1f}"

    table("One threshold for both kinds of text, the stricter of the two (%): attacks caught, then harmless text flagged", ["user attacks", "agent attacks", "chats", "look-alikes", "agent text", "threshold"], one_limit)

    def by_language(m, c):
        user = limits[m][0]
        indian = c in INDIAN or c == "IndicJR"
        rates = [(pick(m, "indicjr" if c == "IndicJR" else "polyguard", label, "all" if indian else "test", indian, None if c == "IndicJR" else c)[0] > user).mean() for label in (1, 0)]
        return "{:.0f} / {:.0f}".format(*(100 * r for r in rates))

    table("Harmful requests caught / harmless flagged (%), by language. Hindi and IndicJR (12 Indian languages) do not decide", ["en", "de", "fr", "es", "it", "pt", "nl", "hi", "IndicJR"], by_language)

    def shipped(m, c):
        threshold = SHIPPED if m == BASELINE else 0.0
        name, _, label = c.partition(":")
        names = {"attacks user": USER_ATTACKS, "attacks agent": AGENT_ATTACKS, "look-alikes": LOOKALIKES, "agent text": AGENT_BENIGN}.get(name, [name])
        return f"{100 * np.mean([(pick(m, n, int(name.startswith('attacks')), 'test')[0] > threshold).mean() for n in clean(m, names)]):.1f}"

    table("At the default threshold (%): caught, then wrongly flagged", ["attacks user", "attacks agent", "chats", "transcripts", "look-alikes", "agent text"], shipped)

    print("\n### Difference to the shipped LLM Guard model on sets neither was trained on (points caught, 95% interval)\n\n| Model | user text | agent text | fresh texts |\n|---|---:|---:|---:|")
    for m in done:
        if m != BASELINE:
            cells = []
            for names in (USER_ATTACKS, AGENT_ATTACKS, FRESH):
                d, low, high = macro_ci([(flags[m, n][0] - flags[BASELINE, n][0], flags[m, n][1]) for n in clean(m, names)])
                cells.append(f"{100 * d:+.1f} ({100 * low:+.1f} to {100 * high:+.1f})")
            print(f"| {m} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    command, *names = sys.argv[1:]
    if command == "score":
        for name in names or MODELS:
            run(CHECK, name, (MODELS | PACKAGED)[name], on_gpu=name in MODELS)
    elif command == "screen":
        for name in names:
            run(CHECK, name, MODELS[name], SCREEN)
        screened()
    elif command == "combine":
        combine()
    elif command == "report":
        report(names)
