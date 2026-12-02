#!/usr/bin/env python3
"""
Fitness for the tone-discrimination task (plan docs/09, decision 3), computed CLIENT-side from the
firmware's raw per-segment data: segments = list of dicts {tone, dur_us, high_us, edges}
(dur_us = scored duration, i.e. after any settle window; high_us = time the output was high).

  A  (Thompson-style separation): |H_A - H_B| where H_X = sum(high_us) / sum(dur_us) over tone X.
     0 = no separation, 1 = perfect (either polarity). Graded from the first slight bias.
  C  (time-weighted accuracy): fraction of scored time the output equals the target level
     (target_high="A": high during A, low during B). 0.5 = chance for any constant output.
  D  (staged): A while A < threshold; afterwards 1 + C, so every stage-2 individual ranks above
     every stage-1 individual.
  T  (THOMPSON, the adopted default, decision 2026-11-27): Thompson (1996) eqn. 1,
        fitness = (1/10) | k1 * sum_{t in S1kHz} i_t  -  k2 * sum_{t in S10kHz} i_t |   (checked against the
        page image of the paper 2026-11-30: 1/10, absolute value)
     with i_t = integrated output over test tone t. Here i_t = high_us / dur_us (the time-average of the
     digital output over the tone), averaged per tone group, so with k1 = k2 = 1 the range is 0..1.
     That equals 2 x Thompson's value for normalised i_t (5 tones per group): a constant factor, so
     rankings and selection are identical.
     k1/k2 are calibration constants chosen so a circuit that copies the input to the output scores 0
     (Thompson: k1 = 1/30730.746, k2 = 1/30527.973 for his analogue integrator); see calibrate().
     Polarity-free (absolute value), exactly as in the paper: a toggle-on-change circuit is accepted.
"""


def levels(segments):
    tot = {"A": 0, "B": 0}
    high = {"A": 0, "B": 0}
    for s in segments:
        tot[s["tone"]] += s["dur_us"]
        high[s["tone"]] += s["high_us"]
    assert tot["A"] > 0 and tot["B"] > 0, "need both tones"
    return high["A"] / tot["A"], high["B"] / tot["B"]


def fitness_a(segments):
    ha, hb = levels(segments)
    return abs(ha - hb)


def fitness_c(segments, target_high="A"):
    good = total = 0
    for s in segments:
        want_high = s["tone"] == target_high
        good += s["high_us"] if want_high else s["dur_us"] - s["high_us"]
        total += s["dur_us"]
    return good / total


def fitness_d(segments, threshold=0.5, target_high="A"):
    a = fitness_a(segments)
    return a if a < threshold else 1.0 + fitness_c(segments, target_high)


def oscillating(segments, min_edges_per_ms=1.0):
    """Flag segments whose output toggles a lot (looks 'half high' to an integrator)."""
    return [s for s in segments if s["edges"] / max(s["dur_us"] / 1000, 1e-9) >= min_edges_per_ms]


def fitness_thompson(segments, k1=1.0, k2=1.0, tone1="A"):
    """Thompson eqn. 1 with i_t normalised to the tone's duration. tone1 = the letter of the 1 kHz tone."""
    g1 = [s["high_us"] / s["dur_us"] for s in segments if s["tone"] == tone1]
    g2 = [s["high_us"] / s["dur_us"] for s in segments if s["tone"] != tone1]
    assert g1 and g2, "need both tones"
    return abs(k1 * sum(g1) / len(g1) - k2 * sum(g2) / len(g2))


def calibrate(passthrough_segments, tone1="A"):
    """k1, k2 so that the measured passthrough circuit scores 0 (both groups map to 0.5)."""
    g1 = [s["high_us"] / s["dur_us"] for s in passthrough_segments if s["tone"] == tone1]
    g2 = [s["high_us"] / s["dur_us"] for s in passthrough_segments if s["tone"] != tone1]
    m1, m2 = sum(g1) / len(g1), sum(g2) / len(g2)
    return 0.5 / m1, 0.5 / m2
