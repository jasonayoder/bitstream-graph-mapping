"""Stream protocol of the XOR time-delay networks (``design5.py``).

Why: as ``frames4.py`` for the first design — one place that turns trials into stream bits and cuts the captured
samples out of the sampled output, shared by the simulation and the board runner (``xres.py``).

Cycle layout (checked by the simulation in ``tests/slow/test_pulse_decay.py``):
  frame:  start bit 1, clear, go, read = 4 cycles; a frame with go = 1 continues with the input sequence, L steps of
          B bits (step 0 first; within a step channel 0 first).
  trial:  frame clear → ``HOLD`` idle cycles → frame go with the sequence (played at 48 MHz; capture runs S cycles)
          → ``wait`` idle cycles → frame read → the captured bits, one per cycle, the first in the read frame's
          last cycle: sample 0 of all signals (in the order of ``design5.signals``), then sample 1, …"""

from __future__ import annotations

import design5
from frames import HOLD

T_SAMPLE_NS = 1000 / 48


def frame(variant: str, clear=0, go=0, read=0, word="") -> str:
    """The input bits of one command frame; ``word`` (only with go): the sequence as a string of B × L bits in play
    order, padded with 0."""
    w = design5.word_bits(variant) * design5.channels(variant)
    return f"1{clear}{go}{read}" + (word.ljust(w, "0") if go else "")


def trial_bits(variant: str, word: str) -> tuple[str, int]:
    """Input bits of one trial; returns (bits, cycle of the first captured bit within the trial)."""
    v = variant
    n = len(design5.signals(v)) * design5.samples(v)
    wait = int(design5.samples(v) * T_SAMPLE_NS / 1000) + 2
    bits = frame(v, clear=1) + "0" * HOLD + frame(v, go=1, word=word) + "0" * wait + frame(v, read=1)
    return bits + "0" * (n - 1), len(bits) - 1


def stream(variant: str, words: list[str], lead: int = 2) -> tuple[str, list[int]]:
    """Input bits of a stream of trials; per trial the stream cycle of its first captured bit."""
    bits, at = "0" * lead, []
    for w in words:
        b, a = trial_bits(variant, w)
        at.append(len(bits) + a)
        bits += b
    return bits, at


def decode(variant: str, out: str, at: int) -> list[str]:
    """One trial's samples: per signal (in the order of ``design5.signals``) its S samples in the order of capture."""
    s, n = design5.samples(variant), len(design5.signals(variant))
    return [out[at + j : at + n * s : n] for j in range(n)]
