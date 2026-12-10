"""Double-precision CTRNN, a line-by-line port of EulerStep in Randall Beer's CTRNN.cpp (Evolutionary Agents v1.2).

    tau_i * dy_i/dt = -y_i + sum_j w[j][i] * sigma(g_j * (y_j + theta_j)) + I_i

Indices here are 0-based; ``weights[j][i]`` is the weight from neuron j to neuron i, as in Beer's file format.
The port is checked against the compiled C++ in tests/test_beer_port.py (identical doubles).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


def sigma(x: float) -> float:
    return 1 / (1 + math.exp(-x))


@dataclass
class Net:
    """CTRNN parameters in Beer's conventions."""

    taus: list[float]
    biases: list[float]
    gains: list[float]
    weights: list[list[float]]  # weights[frm][to]
    inputs: list[float] = field(default_factory=list)  # external inputs, default 0

    def __post_init__(self) -> None:
        if not self.inputs:
            self.inputs = [0.0] * self.size

    @property
    def size(self) -> int:
        return len(self.taus)


def load_ns(path: str) -> Net:
    """Read Beer's CTRNN file: size, time constants, biases, gains, weights row by row (from i to 1..N)."""
    tok = open(path, encoding="ascii").read().split()  # any whitespace, including the old-Mac CR line ends
    n = int(tok[0])
    v = [float(t) for t in tok[1:]]
    if len(v) != 3 * n + n * n:
        raise ValueError(f"{path}: expected {3 * n + n * n} numbers after the size, found {len(v)}")
    w = v[3 * n :]
    return Net(
        taus=v[:n], biases=v[n : 2 * n], gains=v[2 * n : 3 * n], weights=[w[i * n : (i + 1) * n] for i in range(n)]
    )


class FloatCTRNN:
    def __init__(self, net: Net, y0: list[float]):
        self.net = net
        self.states = list(y0)
        self.outputs = [sigma(net.gains[i] * (self.states[i] + net.biases[i])) for i in range(net.size)]

    def euler_step(self, stepsize: float) -> None:
        net, n = self.net, self.net.size
        for i in range(n):
            inp = net.inputs[i]
            for j in range(n):
                inp += net.weights[j][i] * self.outputs[j]
            self.states[i] += stepsize * (1 / net.taus[i]) * (inp - self.states[i])
        for i in range(n):
            self.outputs[i] = sigma(net.gains[i] * (self.states[i] + net.biases[i]))

    def run(self, stepsize: float, steps: int) -> tuple[list[list[float]], list[list[float]]]:
        """States and outputs for steps 0..steps (step 0 is the initial condition)."""
        ys, os_ = [list(self.states)], [list(self.outputs)]
        for _ in range(steps):
            self.euler_step(stepsize)
            ys.append(list(self.states))
            os_.append(list(self.outputs))
        return ys, os_
