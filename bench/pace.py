"""Keep the GPU partly idle: after every layer of a model, rest in proportion to the time the layer took.

bench/limit.py sets the busy share in .cache/share from the total GPU load of the computer. Two simpler ways failed:
pausing the process from outside (the GPU finishes the batch it has started, so the load stayed at 95%), and resting
after whole model calls (bursts of half a second still read as 95%). Bursts of about 30 ms never read above 70%, bursts
of 100 ms and more do, so batches must stay small.
"""

import importlib.util
import sys
import time
from pathlib import Path

SHARE = Path(__file__).resolve().parent.parent / ".cache/share"


def start():
    import torch

    call = torch.nn.Module.__call__
    layers, seen, depth, began = set(), set(), 0, 0.0  # layers: ids of the modules that sit in a ModuleList, and of their parts

    def paced(self, *args, **kwargs):
        nonlocal depth, began
        if depth == 0:
            began = time.perf_counter()
            if id(self) not in seen:
                seen.add(id(self))
                for m in self.modules():
                    if isinstance(m, torch.nn.ModuleList):
                        layers.update(id(part) for layer in m for part in (layer, *layer.children(), *(p for c in layer.children() for p in c.children())))
        depth += 1
        try:
            return call(self, *args, **kwargs)
        finally:
            depth -= 1
            if depth == 0 or id(self) in layers:
                torch.mps.synchronize()
                time.sleep((time.perf_counter() - began) * (1 / float(SHARE.read_text()) - 1))
                began = time.perf_counter()

    torch.nn.Module.__call__ = paced


class _WhenTorchLoads:
    looking = False

    def find_spec(self, name, path=None, target=None):
        if name != "torch" or self.looking:
            return None
        self.looking = True
        spec = importlib.util.find_spec("torch")
        self.looking = False
        load = spec.loader.exec_module

        def load_and_start(module):  # libraries also look torch up just to see if it is installed, so wait for the real import
            load(module)
            sys.meta_path.remove(self)
            start()

        spec.loader.exec_module = load_and_start
        return spec


def on_import():
    """Start as soon as anything imports torch, so that no script can forget it."""
    sys.meta_path.insert(0, _WhenTorchLoads())
