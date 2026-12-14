"""The fabric-mode interface, the registry of modes and the template cache.

A mode turns a bit-string genome into a :class:`~bgm.phenotype.model.Phenotype` (``decode``: the abstract circuit,
for the simulator and descriptors) and into a chip configuration (``compile``) using a precomputed, cached
**template**: the IO routes, the fixed long-wire paths, and for every node the local-track wiring of each possible
input choice. Building a template takes seconds to minutes (routing searches), compiling a genome with it takes
milliseconds — so templates are built once per set of mode options and cached in ``~/.cache/bgm/templates/``.
``compile`` also returns the *netlist* the read-back check verifies: for every used logic cell its LUT, flip-flop
flag and, per LUT input, the driver the tracer must find."""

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
    """Class decorator: register a mode under ``name`` so a config can select it."""

    def deco(cls):
        """Store the class in the registry and give it its name."""
        cls.name = name
        MODES[name] = cls
        return cls

    return deco


def get_mode(name: str, **options) -> Mode:
    """Create the mode registered under ``name`` with the config's ``params`` (its options)."""
    if name not in MODES:
        raise KeyError(f"unknown mode {name!r}; known: {sorted(MODES)}")
    return MODES[name](**options)


class Mode(ABC):
    """Base class of all fabric modes. ``TEMPLATE_VERSION`` is part of the cache key: raise it when a template's
    content changes, so old cached templates are not reused."""

    name = "?"
    TEMPLATE_VERSION = 1

    @property
    @abstractmethod
    def genome_length(self) -> int:
        """Number of bits in a genome of this mode (with these options); the algorithm's ``n_bits``."""
        ...

    @abstractmethod
    def options(self) -> dict:
        """The options that determine the template (layout, input choices, output, ...); they form the template cache
        key."""
        ...

    @abstractmethod
    def decode(self, genome) -> Any:
        """genome (sequence of 0/1) -> Phenotype."""

    @abstractmethod
    def build_template(self, log=print) -> dict:
        """Compute the template from scratch (routing searches; slow). Normally called through ``template``, which
        caches it."""
        ...

    @abstractmethod
    def compile(self, template: dict, genome, clocked: bool = True):
        """-> (iceconfig, netlist)."""

    def random_genome(self, rng) -> list[int]:
        """A uniformly random genome drawn from ``rng``."""
        return [rng.randint(0, 1) for _ in range(self.genome_length)]

    def safety_groups(self) -> list[list[int]]:
        """Genome bit indices whose values must be enumerated TOGETHER to find every configuration bit a genome can
        change (bgm.chip.safety_mask, docs/guide/safety-checks.md). Bits whose effect on the configuration depends on
        each other (e.g. two input choices that share routing) belong in one group; independent bits each form their
        own group. The default — every bit alone — is right only for modes whose routing is fixed; modes override it.
        Missing a dependency never makes the fast check unsafe (an unexpected bit sends the bitstream to the full
        check), it only makes it slower."""
        return [[i] for i in range(self.genome_length)]

    # ---------------------------------------------------------------- template cache
    def template_key(self) -> str:
        """A short hash of the mode name, template version and options: the template's cache file name."""
        blob = json.dumps(
            {"mode": self.name, "v": self.TEMPLATE_VERSION, **self.options()}, sort_keys=True, default=str
        )
        return hashlib.sha256(blob.encode()).hexdigest()[:16]

    def template(self, log=print, rebuild: bool = False) -> dict:
        """The template for these options: loaded from the cache, or built and saved (written to a temporary file and
        renamed, so parallel processes never read a half-written template)."""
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
