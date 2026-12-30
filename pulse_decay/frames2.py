"""Phase 1 stream protocol (``design2.py``): longer command frames, and a readout with the eight width counters.

Why: as ``frames.py`` for Phase 0 — one place that turns trials into the input bits of a stream and reads the results
out of the sampled output, shared by the simulation and the board runner (``trial2.py``).

Cycle layout (checked by the simulation in ``tests/slow/test_pulse_decay.py``):
  frame:   start bit 1, then clear, crst, trig, capture, pol, wsel (3), cal, cale, mix (6, mix bit 5 first), aggn, aggf
           = 19 cycles; the new levels act from the frame's last cycle on.
  reading: a frame with capture = 1; from ``READ_AT`` cycles after its start bit pin 27 carries the ring level (1 bit),
           the 24-bit lap count and the eight 16-bit width counters (counter 7 first), most significant bit first.
  trial:   clear + counter reset (with polarity, width, mix, aggressors) → ``HOLD`` idle cycles → release → trigger
           (omitted in a control trial) → ``wait`` idle cycles → ``readings`` readings ``READ_PERIOD`` cycles apart.
           Modes instead of a pulse: ``cal`` (pulse-generator chain oscillates), ``cale`` (width-comparator chain
           oscillates), ``lap`` (the ring itself oscillates, period two laps); the lap counter counts them."""

from __future__ import annotations

from design2 import COUNTER_BITS, FRAME_BITS, READ_BITS, WIDTH_BITS
from frames import HOLD, outcome  # noqa: F401  (outcome: the fate of a trial from its lap counts and levels)

FRAME = FRAME_BITS + 1
READ_AT = FRAME
READ_PERIOD = FRAME + READ_BITS + 3


def frame(clear=0, crst=0, trig=0, capture=0, pol=0, wsel=0, cal=0, cale=0, mix=0, aggn=0, aggf=0) -> str:
    """The 19 input bits of one command frame."""
    return f"1{clear}{crst}{trig}{capture}{pol}{wsel:03b}{cal}{cale}{mix:06b}{aggn}{aggf}"


def trial_bits(pol=0, wsel=0, mix=0, pulse=True, readings=2, wait=0, mode=None, aggn=0, aggf=0) -> tuple:
    """Input bits of one trial; per reading the cycle (within the trial) of its first bit; the cycle of time zero
    (the trigger; for a control or a mode trial the release of the counters)."""
    common = {"pol": pol, "wsel": wsel, "mix": mix, "aggn": aggn, "aggf": aggf}
    if mode:
        hold = dict(common, clear=1, cal=int(mode in ("cal", "lap")), cale=int(mode == "cale"), trig=int(mode == "lap"))
        bits = frame(crst=1, **hold) + "0" * HOLD + frame(**hold)
    else:
        hold = dict(common, trig=int(pulse))
        bits = frame(clear=1, crst=1, **common) + "0" * HOLD + frame(**common)
        if pulse:
            bits += frame(**hold)
    t0 = len(bits) - 1
    bits += "0" * wait
    at = []
    for _ in range(readings):
        at.append(len(bits) + READ_AT)
        bits += frame(capture=1, **hold) + "0" * (READ_PERIOD - FRAME)
    return bits, at, t0


STATES = ("quiet", "park1", "lap", "agg", "far", "heavy", "pulse")


def state_bits(kind: str, mix: int = 0, pol: int = 0, lead: int = 2) -> str:
    """Input bits of a stream that leaves the design in a chosen state when the stream (and with it the stepped
    clock) ends. Why: the firmware samples the RP2350's temperature sensor right after a stream, and that reading is
    only valid if nothing in the FPGA toggles (WORKLOG item 24, ``docs/guide/operations.md``). ``quiet``: ring
    cleared (parked at level 0), counters reset, no mode, aggressors off — nothing toggles; ``park1``: the same with
    the ring parked at level 1 (also static; WORKLOG item 25: static stress of the other polarity); ``far``: only the
    far aggressor bank on (activity away from the ring); ``lap``: the ring oscillates; ``agg``: both
    aggressor banks on; ``heavy``: ring oscillating and both banks on (the "heavy use" between blocks); ``pulse``: a
    pulse of polarity ``pol`` injected in ``mix`` and left circulating."""
    if kind == "pulse":
        return "0" * lead + trial_bits(pol=pol, wsel=3, mix=mix, readings=1)[0]
    if kind not in STATES:
        raise ValueError(kind)
    osc = int(kind in ("lap", "heavy"))
    near, far = int(kind in ("agg", "heavy")), int(kind in ("agg", "far", "heavy"))
    return ("0" * lead + frame(clear=1, crst=1, cal=osc, trig=osc, pol=int(kind == "park1"), mix=mix, aggn=near,
                               aggf=far) + "0" * 16)  # fmt: skip


def stream(trials: list[dict], lead: int = 2) -> tuple[str, list[list[int]], list[int]]:
    """Input bits of a whole stream; per trial the stream cycles of its readings; per trial its time zero."""
    bits, where, zero = "0" * lead, [], []
    for t in trials:
        b, at, t0 = trial_bits(**t)
        where.append([len(bits) + a for a in at])
        zero.append(len(bits) + t0)
        bits += b
    return bits, where, zero


def decode(out: str, at: list[int], pol: int) -> dict:
    """One trial's readings: the ring levels, the lap counts, the width counters of the LAST reading (list index k =
    comparator k), and the trial's laps / stopped-at / fate (``frames.outcome``)."""
    levels = [int(out[a]) for a in at]
    counts = [int(out[a + 1 : a + 1 + COUNTER_BITS], 2) for a in at]
    a = at[-1] + 1 + COUNTER_BITS
    widths = [int(out[a + i * WIDTH_BITS : a + (i + 1) * WIDTH_BITS], 2) for i in range(8)][::-1]
    laps, stopped, fate = outcome(counts, levels, pol)
    return {"levels": levels, "counts": counts, "widths": widths, "laps": laps, "stopped_at": stopped, "fate": fate}
