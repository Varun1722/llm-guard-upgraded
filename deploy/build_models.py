"""Download the chosen models at the versions that were tested, and save them in models/ as files for ONNX Runtime.

python build_models.py [--full] [name ...]     needs torch, transformers, onnxscript and onnx; running the scanners does not

The weights are stored in 8 bits: a third of the size and, on Linux servers, 27 to 50% less time. Up to 9 of 1,000 answers change, nearly
all of them right at a limit (S01, S02). --full keeps 32 bits, which is as fast on a Mac. BETTERGUARD_MODELS names another folder.
"""

import os
import shutil
import sys
from pathlib import Path

from huggingface_hub import hf_hub_download

HERE = Path(__file__).resolve().parent
MODELS = Path(os.environ.get("BETTERGUARD_MODELS", HERE / "models"))
# folder: (repository, version, ready ONNX file or None to export it here)
CHOSEN = {
    "gibberish": ("Tamarillo/gibberish-noise-guard-small-en", "7502910cb1c33381407f93ea7e04371a59988df4", "onnx/model.onnx"),
    "gibberish-languages": ("Tamarillo/gibberish-noise-guard-small", "78507f6303e5964d3be25739ca52573ad4cee620", "onnx/model.onnx"),
    "gibberish-old": ("madhurjindal/autonlp-Gibberish-Detector-492513457", "fddf42c3008ad61cc481f90d02dd0712ba1ee2d8", "onnx/model.onnx"),
    "code-language": ("Prakani-Harness/programming-language-identification-100plus", "da6a18b742571df3f01e4e8913ac27ac2283b4bf", None),  # its ready file is in 16 bits, slow on a CPU
    "relevance": ("syntriq/lupe-multilingual-reranker-small", "b61c95d623db5627c7839911f91b2c9542871de7", "onnx/model.onnx"),
    "url-bastion": ("Project-Bastion/url-phishing-classifier", "bf505267838077edcfacf158518319f77fefe43a", "onnx/model.onnx"),
    "url-kmack": ("kmack/malicious-url-detection", "258499831602e1aea6c1f00e8483b820dd14b391", None),
    "bias": ("mediabiasgroup/roberta-anno-lexical-ft", "55191cb305c07c8f5ae52648b03835709e4b95d5", None),
    "injection-edge": ("patronus-studio/wolf-defender-prompt-injection-edge", "5ad6f87229f61dc293d0c7dee2e8ce09396adf81", None),
    "injection-neuraltrust": ("NeuralTrust/prompt-guard-oss-small", "d3713ad30036d72466d3f11cd909efc02b261850", None),
    "injection-arsguard": ("arsentev-ai/arsguard", "e37444b1f4293366ca162e2c54d4220a0a087dff", None),
    "injection-base": ("patronus-studio/wolf-defender-prompt-injection", "5b63e45c79e11f54abb9bb2bcff1b0e2b45338f6", None),
    "names": ("Davlan/xlm-roberta-base-ner-hrl", "253f557bd8249b8515114cfd7f71974fe5fa4d2f", None),
    "personal": ("Horizon-Labs/pii-redactor-small", "d68e6d89698de9bd91c1dadc49d16479024b7213", "onnx/model.onnx"),
    "toxicity-first": ("Horizon-Labs/content-safety-guard-small", "1d4b2132d47a9f8f05b59310ef825403a44f5a43", "onnx/model.onnx"),
    "toxicity-requests": ("Tamarillo/toxicity-safety-guard-base", "935bfad52e7e1187e3de47ccc92169ff791831a9", "onnx/model.onnx"),
    "toxicity-words": ("textdetox/xlmr-large-toxicity-classifier-v2", "38ab1b77bd3ff7779777cfa5cda203d9912b14b9", None),
    "topics": ("Horizon-Labs/multilingual-zeroshot-base", "8582927c912ea4256368afe4b4762e402d1ca53d", "onnx/model.onnx"),
    "facts": ("Tamarillo/groundedness-guard-base", "48bd66c5d085ff2e4c2b343cedb99be330632a7a", None),  # its ready file is in 16 bits
    "refusal-tamarillo": ("Tamarillo/refusal-guard-small", "84427bc5c352e4a5cf0044efd481a9c52c64baae", "onnx/model.onnx"),
    "refusal-quantsafe": ("Crusadersk/quantsafe-refusal-modernbert", "b34061f964619a5b6e0ff24be45a428124fa36bc", None),
}


def export(repo, version, folder):
    """Write a model that judges texts, or every token, as an ONNX file for any number of texts of any length, and its tokenizer as one file."""
    import torch
    from transformers import AutoConfig, AutoModelForSequenceClassification, AutoModelForTokenClassification, AutoTokenizer

    [kind] = AutoConfig.from_pretrained(repo, revision=version).architectures
    loader = AutoModelForTokenClassification if kind.endswith("TokenClassification") else AutoModelForSequenceClassification
    model = loader.from_pretrained(repo, revision=version, dtype=torch.float32, attn_implementation="eager").eval()
    tokenizer = AutoTokenizer.from_pretrained(repo, revision=version)
    tokenizer.backend_tokenizer.save(str(folder / "tokenizer.json"))
    sample = tokenizer(["a short text", "another text that is a bit longer"], padding=True, return_tensors="pt")
    save(model, {name: sample[name] for name in ("input_ids", "attention_mask")}, folder / "model.onnx")


def save(model, sample, path):
    import torch

    any_size = {0: torch.export.Dim.DYNAMIC, 1: torch.export.Dim.DYNAMIC}
    torch.onnx.export(model, (), str(path), kwargs=sample, input_names=list(sample), output_names=["logits"],
                      dynamic_shapes={name: any_size for name in sample}, dynamo=True, external_data=False)


def shrink_word_table(path):
    """Store the word table, over half the size of a model for many languages, in 8 bits as well."""
    import numpy as np
    import onnx
    from onnx import helper, numpy_helper

    model = onnx.load(path)
    graph = model.graph
    table = max(graph.initializer, key=lambda t: np.prod(t.dims))
    [place] = [i for i, node in enumerate(graph.node) if table.name in node.input]
    lookup = graph.node[place]
    assert lookup.op_type == "Gather", "the largest table is not the word table"
    words = numpy_helper.to_array(table)
    blocks = words.reshape(len(words), -1, 32)
    scale = np.abs(blocks).max(2) / 127
    scale[scale == 0] = 1
    small = np.rint(blocks / scale[..., None]).reshape(words.shape) + 128  # 128 stands for zero
    graph.initializer.remove(table)
    graph.initializer.extend([numpy_helper.from_array(small.astype(np.uint8), "words"), numpy_helper.from_array(scale, "words_scale")])
    graph.node.insert(place, helper.make_node("GatherBlockQuantized", ["words", lookup.input[1], "words_scale"], [lookup.output[0]],
                                              domain="com.microsoft", bits=8, block_size=32, gather_axis=0, quantize_axis=1))
    graph.node.remove(lookup)
    onnx.save(model, path)


def shrink(path):
    """Store the other weights in 8 bits, in blocks of 32 with their own scale."""
    from onnxruntime.quantization.matmul_nbits_quantizer import MatMulNBitsQuantizer

    job = MatMulNBitsQuantizer(str(path), bits=8, block_size=32, is_symmetric=True, accuracy_level=4)
    job.process()
    job.model.save_model_to_file(str(path), False)


def finish(path, full):
    if not full:
        shrink(path)
        shrink_word_table(path)
        path.with_name("model.onnx.data").unlink(missing_ok=True)  # PyTorch puts more than 2 GB of weights into a file of their own
    print(f"{path.parent.name}: {path.stat().st_size / 2**20:.0f} MB", flush=True)


def build(name, full=False):
    repo, version, ready = CHOSEN[name]
    folder = MODELS / name
    folder.mkdir(parents=True, exist_ok=True)
    model = folder / "model.onnx"
    model.unlink(missing_ok=True)
    shutil.copyfile(hf_hub_download(repo, "config.json", revision=version), folder / "config.json")
    if ready:
        shutil.copyfile(hf_hub_download(repo, ready, revision=version), model)
        shutil.copyfile(hf_hub_download(repo, "tokenizer.json", revision=version), folder / "tokenizer.json")
    else:
        export(repo, version, folder)
    finish(model, full)


def language(full):
    """GlotLID v4 small, a fastText model."""
    MODELS.mkdir(exist_ok=True)
    shutil.copyfile(hf_hub_download("cis-lmu/glotlid", "model_v4_small.bin", revision="239893c93463dda1119e118891efe60ccf0062bf"), MODELS / "language.bin")


def secrets(full):
    """cbx-secrets-detector 17M: ModernBERT with one score per token for each kind of secret. Built here from its weights, so none of the repository's own code runs."""
    import torch
    from safetensors.torch import load_file
    from transformers import AutoConfig, AutoModel

    repo, version = "CobuildX-AI/cbx-secrets-detector-17M", "41b1ed03d6007c75d9946572e5a180117eadf0ff"
    folder = MODELS / "secrets"
    folder.mkdir(parents=True, exist_ok=True)
    for side in ("tokenizer.json", "config.json"):
        shutil.copyfile(hf_hub_download(repo, side, revision=version), folder / side)
    weights = load_file(hf_hub_download(repo, "model.safetensors", revision=version))
    config = AutoConfig.from_pretrained(folder)

    class Tagger(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.backbone = AutoModel.from_config(config, attn_implementation="eager", dtype=torch.float32)
            self.head = torch.nn.Linear(config.hidden_size, weights["head.weight"].shape[0])

        def forward(self, input_ids, attention_mask):
            return self.head(self.backbone(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state)

    model = Tagger()
    model.load_state_dict(weights)
    ids = torch.randint(1000, 40000, (2, 12))
    save(model.eval(), {"input_ids": ids, "attention_mask": torch.ones_like(ids)}, folder / "model.onnx")
    finish(folder / "model.onnx", full)


def url_letters(full):
    """The small URL model trained in this study (bench/urls.py train)."""
    import joblib
    import numpy as np

    model = joblib.load(HERE.parent / ".tools/ngram_lr.joblib")
    MODELS.mkdir(exist_ok=True)
    np.savez_compressed(MODELS / "url-letters.npz", weights=model.coef_[0].astype(np.float32), start=model.intercept_[0])


OTHER = {"language": language, "secrets": secrets, "url-letters": url_letters}

if __name__ == "__main__":
    names, full = [a for a in sys.argv[1:] if a != "--full"], "--full" in sys.argv
    for name in names or [*CHOSEN, *OTHER]:
        OTHER[name](full) if name in OTHER else build(name, full)
