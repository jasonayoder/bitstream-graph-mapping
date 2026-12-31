"""The nonlinear channel of the equalisation benchmark, and its quantisation for a reservoir with a few input bits.

Why (WORKLOG item 27): channel equalisation is a standard reservoir benchmark with a digital flavour (H. Jaeger and
H. Haas, "Harnessing nonlinearity: predicting chaotic systems and saving energy in wireless communication", Science
304, 78, 2004 — the coefficients below are that paper's as commonly quoted; cited from memory, to be checked against
the source). A stream of symbols d(n) ∈ {−3, −1, 1, 3} passes a linear channel with echoes before and after,

    q(n) = 0.08 d(n+2) − 0.12 d(n+1) + d(n) + 0.18 d(n−1) − 0.1 d(n−2) + 0.091 d(n−3) − 0.05 d(n−4)
           + 0.04 d(n−5) + 0.03 d(n−6) + 0.01 d(n−7),

then a distortion and noise: u(n) = q(n) + 0.036 q(n)² − 0.011 q(n)³ + noise. The task: from u(n), u(n−1), …
recover d(n−2). The score is the symbol error rate. The reservoir here takes bits, so u is quantised uniformly to
``bits`` bits over ±``CLIP`` and its binary code is fed in, one bit per input channel."""

from __future__ import annotations

import math

TAPS = {2: 0.08, 1: -0.12, 0: 1.0, -1: 0.18, -2: -0.1, -3: 0.091, -4: -0.05, -5: 0.04, -6: 0.03, -7: 0.01}
CLIP = 5.0
DELAY = 2  # the symbol to recover at step n is d(n − DELAY)


def transmit(steps: int, snr_db: float, rnd) -> tuple[list[int], list[float]]:
    """(symbols d(0 … steps−1), channel output u(0 … steps−1)); the symbols before and after the stretch are drawn
    too (the channel needs them) but not returned. Noise: Gaussian, its power ``snr_db`` below the signal's."""
    d = [rnd.choice((-3, -1, 1, 3)) for _ in range(steps + 9)]  # index j stands for time j − 7
    out = []
    for n in range(steps):
        q = sum(c * d[n + 7 + k] for k, c in TAPS.items())
        out.append(q + 0.036 * q * q - 0.011 * q**3)
    power = sum(x * x for x in out) / len(out)
    sigma = math.sqrt(power / 10 ** (snr_db / 10))
    return d[7 : 7 + steps], [x + rnd.gauss(0, sigma) for x in out]


def level(u: float, bits: int) -> int:
    """The quantisation level of ``u``: 0 … 2^bits − 1, uniform over ±CLIP, clipped."""
    n = 2**bits
    return min(n - 1, max(0, int((u + CLIP) / (2 * CLIP) * n)))


def encode(u: list[float], bits: int) -> str:
    """The reservoir's input for a stretch: per step the level's binary code, most significant bit on channel 0."""
    return "".join(f"{level(x, bits):0{bits}b}" for x in u)
