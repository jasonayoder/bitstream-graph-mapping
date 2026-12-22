"""The pulse ring's stream protocol: command frames in, lap counts out, as bits per clock cycle (WORKLOG item 21).

Why: trials run through the production ``clocked-digital-stream`` firmware, which gives the design one input bit per
stepped clock cycle (pin 26) and samples pin 27 after every cycle. This module turns trials into the input bits of one
stream and finds the lap counts in the sampled output — the same code for the simulation (``sim.py``) and the board
(``trial.py``). The design's side is described in ``design.py``.

Cycle layout (checked by the simulation in ``tests/slow/test_pulse_decay.py``):
  frame:   start bit 1, then clear, crst, trig, capture, pol, wsel (3 bits, most significant first), cal = 10 cycles;
           the new levels act from the frame's last cycle on.
  reading: a frame with capture = 1; from ``READ_AT`` cycles after the frame's start bit pin 27 carries the ring's
           level at the counter tap (1 bit), then the 24-bit lap count, most significant bit first. Readings are
           ``READ_PERIOD`` cycles apart.
  trial:   frame clear + counter reset (with the trial's polarity and width) → ``HOLD`` idle cycles → frame release →
           frame trigger (omitted in a control trial) → ``readings`` readings. The trigger frame's last cycle is the
           pulse's time zero. Calibration and lap trials hold their mode instead and release only the counter."""

from __future__ import annotations

FRAME = 10
READ_AT = 10  # cycles from a capture frame's start bit to the first (most significant) bit of the count
READ_PERIOD = 36  # cycles between readings: the frame (10), the level bit, the 24 count bits, 1 spare
HOLD = 6  # idle cycles with the ring cleared (far longer than any ring needs to settle)
BITS = 24


def frame(clear=0, crst=0, trig=0, capture=0, pol=0, wsel=0, cal=0) -> str:
    """The 10 input bits of one command frame."""
    return f"1{clear}{crst}{trig}{capture}{pol}{wsel:03b}{cal}"


def trial_bits(
    pol: int, wsel: int, pulse: bool = True, readings: int = 4, cal: bool = False, lap: bool = False
) -> tuple:
    """Input bits of one trial; per reading, the cycle (within the trial) of its first bit; and the cycle of time
    zero (the pulse's trigger; for a control, calibration or lap trial the release of the counter). ``pulse`` = False
    is the control (no trigger). ``cal`` = True measures the delay chain instead: the chain oscillates through tap
    ``wsel`` and the counter counts it (the ring stays cleared). ``lap`` = True measures the ring's lap time: the
    cleared ring is made to oscillate (period = two laps) and the counter counts it."""
    if cal or lap:
        hold = {"clear": 1, "trig": int(lap), "pol": pol, "wsel": wsel, "cal": 1}
        bits = frame(crst=1, **hold) + "0" * HOLD + frame(**hold)
    else:
        hold = {"trig": int(pulse), "pol": pol, "wsel": wsel}
        bits = frame(clear=1, crst=1, pol=pol, wsel=wsel) + "0" * HOLD + frame(pol=pol, wsel=wsel)
        if pulse:
            bits += frame(**hold)
    t0 = len(bits) - 1
    at = []
    for _ in range(readings):
        at.append(len(bits) + READ_AT)
        bits += frame(capture=1, **hold) + "0" * (READ_PERIOD - FRAME)
    return bits, at, t0


def stream(trials: list[dict], lead: int = 2) -> tuple[str, list[list[int]], list[int]]:
    """Input bits of a whole stream for a list of trials (keyword arguments of ``trial_bits``), after ``lead`` idle
    cycles; per trial the stream cycles of its readings; and per trial the cycle of its time zero."""
    bits, where, zero = "0" * lead, [], []
    for t in trials:
        b, at, t0 = trial_bits(**t)
        where.append([len(bits) + a for a in at])
        zero.append(len(bits) + t0)
        bits += b
    return bits, where, zero


def trial_cycles(readings: int = 4, pulse: bool = True) -> int:
    """Length of one trial in cycles."""
    return len(trial_bits(0, 0, pulse=pulse, readings=readings)[0])


def counts(out: str, at: list[int]) -> list[int]:
    """The lap counts of one trial's readings from the sampled output bits."""
    return [int(out[a + 1 : a + 1 + BITS], 2) for a in at]


def levels(out: str, at: list[int]) -> list[int]:
    """The ring's level (at the counter tap) at each of one trial's readings."""
    return [int(out[a]) for a in at]


def outcome(readings: list[int], level: list[int], pol: int) -> tuple[int, int | None, str]:
    """(laps, index of the reading at which the count had stopped or None, fate). The count is read while the counter
    may still run, and a copy taken mid-change can be inconsistent, so "stopped" needs two consecutive identical
    readings; the lap count is their value. Fate: ``none`` = nothing ever circulated (0 laps, idle level), ``died``
    = the count stopped and the ring is back at its idle level (``pol``), ``saturated`` = the count stopped with the
    ring at the other level (the pulse grew until it filled the ring), ``running`` = still counting at the end."""
    for i in range(1, len(readings)):
        if readings[i] == readings[i - 1]:
            idle = level[i] == pol
            return readings[i], i - 1, ("none" if readings[i] == 0 and idle else "died" if idle else "saturated")
    return readings[-1], None, "running"
