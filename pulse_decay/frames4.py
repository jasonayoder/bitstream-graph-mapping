"""Stream protocol of the XOR time-delay reservoirs (``design4.py``).

Why: one place that turns trials (an input word each) into the bits of a stream and cuts the captured samples out of
the sampled output, shared by the simulation and the board runner (``xres.py``).

Cycle layout (checked by the simulation in ``tests/slow/test_pulse_decay.py``):
  frame:  start bit 1, then clear, go, read, and the word bits in the order they are played (five: 9 cycles).
  trial:  frame clear → ``HOLD`` idle cycles (the reservoirs settle in their fixed point 0) → frame go with the word
          (the node is released and the word played at 48 MHz; capture runs ``S`` 48 MHz cycles) → ``wait`` idle
          cycles → frame read → the captured bits, one per cycle, the first in the read frame's last cycle.
  order:  the signals of ``design4.signals`` last to first; within a signal the samples in the order of capture.
          Sample j of a signal is its value about (j − 1) × 20.8 ns after the first word bit reached the nodes."""

from __future__ import annotations

import design4
from frames import HOLD

T_SAMPLE_NS = 1000 / 48  # one 48 MHz cycle


def frame(variant: str, clear=0, go=0, read=0, word="") -> str:
    """The input bits of one command frame (``word``: bits in play order, padded with 0)."""
    return f"1{clear}{go}{read}" + word.ljust(design4.word_bits(variant), "0")


def wait_cycles(variant: str) -> int:
    """Idle stream cycles that cover the capture (S cycles of 48 MHz) with a margin."""
    return int(design4.VARIANTS[variant][1] * T_SAMPLE_NS / 1000) + 2


def trial_bits(variant: str, word: str) -> tuple[str, int]:
    """Input bits of one trial with input ``word`` (bits in play order, e.g. two data bits and the header 1:
    "011"; at most ``design4.word_bits``); returns (bits, cycle of the first captured bit within the trial)."""
    n = len(design4.signals(variant)) * design4.VARIANTS[variant][1]
    v = variant
    bits = frame(v, clear=1) + "0" * HOLD + frame(v, go=1, word=word) + "0" * wait_cycles(v) + frame(v, read=1)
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
    """One trial's samples: per signal (in the order of ``design4.signals``) its S samples in the order of capture."""
    s, n = design4.VARIANTS[variant][1], len(design4.signals(variant))
    return [out[at + (n - 1 - j) * s : at + (n - j) * s] for j in range(n)]
