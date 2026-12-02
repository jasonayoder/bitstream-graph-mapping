"""Fabric-mode interface, registry and template cache.

A mode turns a bit-string genome into a :class:`~bgm.phenotype.model.Phenotype` (``decode``) and into a
configuration (``compile``) using a precomputed, cached template (IO routes, fixed span paths, per-node local
track tables). ``compile`` also returns the *netlist* the hardware verifier checks: for every used LC its LUT,
DFF flag and, per LUT pin, the driver the tracer must find.
"""

from __future__ import annotations

import hashlib
import json
import os
import pickle
from abc import ABC, abstractmethod
from typing import Any

from bgm.route.nets import CACHE_DIR

MODES: dict[str, type[Mode]] = {}


def register(name: str):
    def deco(cls):
        cls.name = name
        MODES[name] = cls
        return cls

    return deco


def get_mode(name: str, **options) -> Mode:
    if name not in MODES:
        raise KeyError(f"unknown mode {name!r}; known: {sorted(MODES)}")
    return MODES[name](**options)


class Mode(ABC):
    name = "?"
    TEMPLATE_VERSION = 1

    @property
    @abstractmethod
    def genome_length(self) -> int: ...

    @abstractmethod
    def options(self) -> dict: ...

    @abstractmethod
    def decode(self, genome) -> Any:
        """genome (sequence of 0/1) -> Phenotype."""

    @abstractmethod
    def build_template(self, log=print) -> dict: ...

    @abstractmethod
    def compile(self, template: dict, genome, clocked: bool = True):
        """-> (iceconfig, netlist)."""

    def random_genome(self, rng) -> list[int]:
        return [rng.randint(0, 1) for _ in range(self.genome_length)]

    # ---------------------------------------------------------------- template cache
    def template_key(self) -> str:
        blob = json.dumps(
            {"mode": self.name, "v": self.TEMPLATE_VERSION, **self.options()}, sort_keys=True, default=str
        )
        return hashlib.sha256(blob.encode()).hexdigest()[:16]

    def template(self, log=print, rebuild: bool = False) -> dict:
        d = os.path.join(CACHE_DIR, "templates")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f"{self.name}_{self.template_key()}.pkl")
        if not rebuild and os.path.exists(path):
            with open(path, "rb") as f:
                return pickle.load(f)
        t = self.build_template(log)
        with open(path + ".tmp", "wb") as f:
            pickle.dump(t, f)
        os.replace(path + ".tmp", path)
        return t


def finish_template(mode: Mode, tmpl: dict, log=print, seed: int = 1) -> None:
    """Replace tmpl["ic"] by the zero genome (unclocked) after icebox_colbuf column-buffer repair (global clock to
    every used column), then check that a random clocked genome needs no further repair (colbuf invariance)."""
    import random
    import tempfile

    from bgm.phenotype.pack import apply_colbuf, colbuf_ok, read_bin, write_bin

    with tempfile.TemporaryDirectory() as td:
        ic0, _ = mode.compile(tmpl, [0] * mode.genome_length, clocked=False)
        # pack + unpack round trip, as the hardware sees it
        tmpl["ic"] = read_bin(write_bin(apply_colbuf(ic0, td), os.path.join(td, "template")), td)
        ic1, _ = mode.compile(tmpl, mode.random_genome(random.Random(seed)), clocked=True)
        if not colbuf_ok(ic1, td):
            raise RuntimeError(f"{mode.name}: a random genome changes the column buffers (colbuf invariance)")
