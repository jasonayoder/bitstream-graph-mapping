"""Random test networks: arbitrary ones to exercise the hardware, and center-crossing ones that tend to oscillate."""

from __future__ import annotations

import random

from ctrnn_fp.beer import Net

LIM = 15.99  # stays inside the signed Q5.11 word


def random_net(rnd: random.Random, n: int, extreme: bool = False) -> Net:
    """Any network: weights and biases uniform over the whole range (or only the two extremes), tau in 1..10."""

    def val() -> float:
        return rnd.choice([-16.0, LIM]) if extreme else rnd.uniform(-16.0, LIM)

    return Net(
        taus=[rnd.uniform(1.0, 10.0) for _ in range(n)],
        biases=[val() for _ in range(n)],
        gains=[1.0] * n,
        weights=[[val() for _ in range(n)] for _ in range(n)],
    )


def center_crossing(rnd: random.Random, n: int, wmax: float = 16.0) -> Net:
    """Weights uniform in +-wmax, each bias at minus half the sum of the neuron's incoming weights (Beer's
    center-crossing condition, where oscillations are most likely), clipped to the word range; tau in 1..5."""
    w = [[max(-16.0, min(LIM, rnd.uniform(-wmax, wmax))) for _ in range(n)] for _ in range(n)]
    biases = [max(-16.0, min(LIM, -sum(w[j][i] for j in range(n)) / 2)) for i in range(n)]
    return Net(taus=[rnd.uniform(1.0, 5.0) for _ in range(n)], biases=biases, gains=[1.0] * n, weights=w)
