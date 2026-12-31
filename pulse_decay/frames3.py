"""Stream protocol of the reservoir probe (``design3.py``): one run per stream.

Why: one place that turns an input sequence into the bits of a stream and cuts the per-step feature out of the
sampled output, shared by the simulation and the board runner (``reservoir.py``).

Cycle layout (checked by the simulation in ``tests/slow/test_pulse_decay.py``):
  frame:  start bit 1, then clear, run, pol, wsel (3), mix (6, bit 5 first), sel (4) = 17 cycles.
  stream: ``lead`` idle cycles → frame with clear = 1 → ``HOLD`` idle cycles → frame with run = 1 → the input
          sequence, one bit per cycle (1 = inject a pulse) → one more idle cycle.
  output: the feature of input step i (the events during that step's cycle) is the output bit one cycle later."""

from __future__ import annotations

from design3 import FEATURES, FRAME_BITS
from frames import HOLD

FRAME = FRAME_BITS + 1
MAX_STEPS = 15900  # input steps that fit into one stream (the firmware's limit is 16,384 cycles)


def frame(clear=0, run=0, pol=0, wsel=0, mix=0, sel=0) -> str:
    """The 17 input bits of one command frame."""
    return f"1{clear}{run}{pol}{wsel:03b}{mix:06b}{sel:04b}"


def run_bits(u: str, feature: str, pol=0, wsel=3, mix=0, lead=2) -> tuple[str, int]:
    """The stream for input sequence ``u`` (a string of 0/1) reading ``feature`` (a name in ``design3.FEATURES``);
    returns (stream bits, the stream cycle of the first input step)."""
    if len(u) > MAX_STEPS:
        raise ValueError(f"{len(u)} steps do not fit into one stream")
    common = {"pol": pol, "wsel": wsel, "mix": mix, "sel": FEATURES.index(feature)}
    bits = "0" * lead + frame(clear=1, **common) + "0" * HOLD + frame(run=1, **common)
    return bits + u + "0", len(bits)


def decode(out: str, t0: int, n: int) -> str:
    """The feature at each of the ``n`` input steps."""
    return out[t0 + 1 : t0 + 1 + n]
