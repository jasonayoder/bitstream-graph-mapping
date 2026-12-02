#!/usr/bin/env python3
"""
Tone sequences for the tone-discrimination task (plan docs/09, decision 2 = option E).

The CLIENT generates the explicit segment list; the firmware only plays it.
  policy "B" (default): n segments, half A and half B; equal total time per tone; random segment
                        lengths (each >= min_seg_us); random order with at least k_switch switches.
                        NOTE: no sequence policy defeats a circuit that toggles on every tone change
                        (consecutive runs always alternate); see docs/09 section 10.
  policy "C"          : Thompson reproduction: 5 A + 5 B segments of 500 ms in random order.
  policy "alt"        : strict alternation with random start (kept only for comparison tests).
Seeds (decision 2b): seed_for(generation, evaluation, mode) -> "per_generation" (default) gives every
individual in a generation the same sequence; "per_evaluation" gives each evaluation its own.

A sequence is a list of (tone, duration_us) with tone in {"A", "B"}.
"""
import random

MAX_SEGMENTS = 256
MAX_TOTAL_US = 30_000_000
MIN_PERIODS = 10                      # every segment must contain >= 10 periods of its tone


def seed_for(base_seed, generation, evaluation=0, mode="per_generation"):
    if mode == "per_generation":
        return hash((base_seed, generation)) & 0x7FFFFFFF
    if mode == "per_evaluation":
        return hash((base_seed, generation, evaluation)) & 0x7FFFFFFF
    raise ValueError(mode)


def _split(total, parts, min_part, rnd):
    """Random integer partition of `total` into `parts` values, each >= min_part."""
    free = total - parts * min_part
    if free < 0:
        raise ValueError("segments too short for the total duration")
    cuts = sorted(rnd.randint(0, free) for _ in range(parts - 1))
    pieces = [b - a for a, b in zip([0] + cuts, cuts + [free])]
    return [min_part + p for p in pieces]


def switches(seq):
    return sum(1 for a, b in zip(seq, seq[1:]) if a[0] != b[0])


def policy_b(total_us, n, k_switch, min_seg_us, seed, fa=None, fb=None, max_tries=10000):
    assert n % 2 == 0 and n >= 2, "n must be even"
    assert 1 <= k_switch <= n - 1
    rnd = random.Random(seed)
    half = total_us // 2
    a = _split(half, n // 2, min_seg_us, rnd)
    b = _split(total_us - half, n // 2, min_seg_us, rnd)
    for _ in range(max_tries):
        order = ["A"] * (n // 2) + ["B"] * (n // 2)
        rnd.shuffle(order)
        if switches([(t, 0) for t in order]) >= k_switch:
            break
    else:
        raise RuntimeError("could not reach the switch count")
    ia, ib, seq = iter(a), iter(b), []
    for t in order:
        seq.append((t, next(ia) if t == "A" else next(ib)))
    validate(seq, fa, fb)
    return seq


def policy_c(seed, seg_us=500_000, per_tone=5, fa=None, fb=None):
    rnd = random.Random(seed)
    order = ["A"] * per_tone + ["B"] * per_tone
    rnd.shuffle(order)
    seq = [(t, seg_us) for t in order]
    validate(seq, fa, fb)
    return seq


def policy_alt(total_us, n, min_seg_us, seed):
    rnd = random.Random(seed)
    start = rnd.choice("AB")
    other = "B" if start == "A" else "A"
    half = total_us // 2
    a = iter(_split(half, n // 2, min_seg_us, rnd))
    b = iter(_split(total_us - half, n // 2, min_seg_us, rnd))
    seq = []
    for i in range(n):
        t = start if i % 2 == 0 else other
        seq.append((t, next(a) if t == "A" else next(b)))
    return seq


def validate(seq, fa=None, fb=None):
    """Mirror of the firmware's checks (the firmware rejects the same things)."""
    assert 1 <= len(seq) <= MAX_SEGMENTS, "segment count"
    assert sum(d for _, d in seq) <= MAX_TOTAL_US, "total duration"
    for t, d in seq:
        assert t in ("A", "B") and isinstance(d, int) and d > 0
        f = fa if t == "A" else fb
        if f:
            assert d * f >= MIN_PERIODS * 1_000_000, f"segment {t}{d} has < {MIN_PERIODS} periods"


def header(seq, fa, fb, clk=1, div=1, settle_us=0, report="high", tonesrc="gpout"):
    """The 'T ...' line sent before the bitstream (protocol: docs/09 section 5, docs/12).
    tonesrc="gpout" (default since 2026-11-28) = dithered readout: tone from GPOUT2 with odd half-periods
    (tones 750 Hz - 50 kHz, actual frequency slightly off nominal, reported by the firmware);
    tonesrc="pwm" = the original tone, locked to the sampler (coarse, phase-dependent readout)."""
    validate(seq, fa, fb)
    assert tonesrc in ("gpout", "pwm")
    if tonesrc == "gpout":
        assert 750 <= fa <= 50000 and 750 <= fb <= 50000, "tonesrc=gpout needs tones of 750 Hz - 50 kHz"
    body = ",".join(f"{t}{d}" for t, d in seq)
    return (f"T clk={int(clk)} div={int(div)} fa={fa} fb={fb} settle_us={int(settle_us)} report={report} "
            f"tonesrc={tonesrc} seq={body}\n")
