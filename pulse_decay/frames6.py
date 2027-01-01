"""Stream protocol of the configurable reservoir (``design6.py``).

Why: as ``frames5.py`` — one place that turns trials into stream bits and cuts the captured samples out of the
sampled output — plus the configuration frame that makes the bitstream one particular network.

Cycle layout (checked by the simulation in ``tests/slow/test_pulse_decay.py``):
  frame:  start bit 1, clear, go, read, cfg = 5 cycles; with cfg = 1 the configuration bits follow (bit 0 first),
          with go = 1 the input sequence (step 0 first).
  stream: ``lead`` idle cycles → configuration frame (clear = 1: the FPGA is reloaded for every stream, so every
          stream configures the network first) → the trials.
  trial:  frame clear → ``HOLD`` idle cycles → frame go with the sequence → ``wait`` idle cycles → frame read → the
          captured bits, one per cycle, the first in the read frame's last cycle: sample 0 of all nodes, sample 1, …"""

from __future__ import annotations

import design6
from frames import HOLD

T_SAMPLE_NS = 1000 / 48


def frame(variant: str, clear=0, go=0, read=0, cfg=0, payload="") -> str:
    """The input bits of one command frame; ``payload`` (with cfg or go): the configuration or the input sequence,
    padded with 0."""
    n = design6.config_len(variant) if cfg else design6.word_bits(variant) if go else 0
    return f"1{clear}{go}{read}{cfg}" + payload.ljust(n, "0")[:n]


def trial_bits(variant: str, word: str) -> tuple[str, int]:
    """Input bits of one trial; returns (bits, cycle of the first captured bit within the trial)."""
    v = variant
    n = len(design6.signals(v)) * design6.samples(v)
    wait = int(design6.samples(v) * T_SAMPLE_NS / 1000) + 2
    bits = frame(v, clear=1) + "0" * HOLD + frame(v, go=1, payload=word) + "0" * wait + frame(v, read=1)
    return bits + "0" * (n - 1), len(bits) - 1


def stream(variant: str, words: list[str], lead: int = 2, config: str | None = None) -> tuple[str, list[int]]:
    """Input bits of a stream — the configuration (default: all 0, every node constant 0), then the trials; per
    trial the stream cycle of its first captured bit."""
    bits, at = "0" * lead + frame(variant, clear=1, cfg=1, payload=config or "") + "0" * 2, []
    for w in words:
        b, a = trial_bits(variant, w)
        at.append(len(bits) + a)
        bits += b
    return bits, at


def decode(variant: str, out: str, at: int) -> list[str]:
    """One trial's samples: per node its S samples in the order of capture."""
    s, n = design6.samples(variant), len(design6.signals(variant))
    return [out[at + j : at + n * s : n] for j in range(n)]
