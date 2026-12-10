"""Bit-accurate fixed-point CTRNN: the definition of correct for the hardware.

Every operation is an integer operation a 16x16 multiplier with a 32-bit accumulator (SB_MAC16), 16-bit memory words
and a few adders can do. Python integers are exact, so this model has no rounding of its own; each rounding below is
an explicit shift.

One Euler step (same order as Beer's EulerStep: all states from the old outputs, then all outputs):

    acc_i  = I_i + sum_j w[j][i] * o[j]               signed, wraps at acc_bits like the hardware accumulator
    net_i  = acc_i >> (fw + fo - fy)                  now in state format
    y_i   += (k_i * (net_i - y_i) [+ half]) >> ks     k_i = dt / tau_i as an unsigned kbits word, scale 2^-ks
    o_i    = sig(y_i + theta_i)                       table of (sigma - 1/2) on [0, 2^range_bits), linear interpolation,
                                                      mirrored for negative arguments

Gains are fixed at 1 (Beer's default). A network with other gains is refused.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ctrnn_fp.beer import Net, sigma


def rint(x: float) -> int:
    """Round to nearest, halves up (the rule used for every parameter)."""
    return math.floor(x + 0.5)


def wrap(v: int, bits: int) -> int:
    """Two's-complement wrap to a signed word of the given length."""
    m = 1 << bits
    v &= m - 1
    return v - m if v >> (bits - 1) else v


def sat(v: int, bits: int) -> int:
    lo, hi = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    return lo if v < lo else hi if v > hi else v


@dataclass(frozen=True)
class Formats:
    fw: int = 11  # weight fraction bits; weights are signed 16-bit words (Q5.11: +-16)
    fb: int = 11  # bias fraction bits; biases are signed 16-bit words
    fo: int = 12  # output fraction bits; outputs are unsigned, 0 .. 2^fo
    fy: int = 20  # state fraction bits
    ybits: int = 32  # state word length (signed, saturating)
    acc_bits: int = 32  # accumulator length (signed, wrapping)
    kbits: int = 16  # rate word length (unsigned)
    round_dy: bool = True  # add half an LSB before the shift of the Euler product
    diff_bits: int = 0  # 0: multiply the full difference net - y; n: an n-bit window of it (one multiply), saturating
    diff_drop: int = 0  # low bits of the difference dropped by that window
    tab_bits: int = 8  # sigmoid table: 2^tab_bits intervals
    range_bits: int = 4  # table covers 0 <= |x| < 2^range_bits
    ft: int = 16  # table word length; a word holds (sigma - 1/2) * 2^(ft + 1), clamped to ft bits
    interp: bool = True  # linear interpolation between table entries; False = midpoint table
    fi: int = 8  # interpolation fraction bits


class SigmoidTable:
    """Tables and the integer sigmoid. ``tab[i]`` = (sigma(i * step) - 1/2) * 2^(ft+1); ``dtab[i]`` = next - this."""

    def __init__(self, f: Formats):
        self.f = f
        t = 1 << f.tab_bits
        step = (1 << f.range_bits) / t
        top = (1 << f.ft) - 1
        scale = 1 << (f.ft + 1)
        pts = [min(top, rint((sigma(i * step) - 0.5) * scale)) for i in range(t + 1)]
        self.tab = pts[:t]
        self.dtab = [pts[i + 1] - pts[i] for i in range(t)]
        self.mid = [min(top, rint((sigma((i + 0.5) * step) - 0.5) * scale)) for i in range(t)]
        self.sub = f.fy + f.range_bits - f.tab_bits  # state bits below one table interval
        if self.sub < 0:
            raise ValueError("table finer than the state resolution")
        if f.fo > f.ft + 1:
            raise ValueError("fo exceeds the table precision")

    def half(self, m: int) -> int:
        """(sigma(m) - 1/2) in units of 2^-(ft+1) for a magnitude m >= 0 in state format."""
        f = self.f
        idx = m >> self.sub
        if idx >= len(self.tab):
            return (1 << f.ft) - 1
        if not f.interp:
            return self.mid[idx]
        frac = m & ((1 << self.sub) - 1)
        fr = frac >> (self.sub - f.fi) if self.sub >= f.fi else frac << (f.fi - self.sub)
        return self.tab[idx] + ((self.dtab[idx] * fr) >> f.fi)

    def out(self, x: int) -> int:
        """sigma(x) with fo fraction bits (0 .. 2^fo) for a signed argument in state format."""
        f = self.f
        h = self.half(-x if x < 0 else x)
        drop = f.ft + 1 - f.fo
        hr = (h + (1 << (drop - 1))) >> drop if drop > 0 else h
        return (1 << (f.fo - 1)) - hr if x < 0 else (1 << (f.fo - 1)) + hr


@dataclass
class Quantized:
    """Integer parameter image of a network: what the compiler writes into memory."""

    w: list[list[int]]  # w[frm][to], fw fraction bits
    theta: list[int]  # fb fraction bits
    k: list[int]  # dt / tau, scale 2^-ks
    ks: int
    inp: list[int]  # external inputs in accumulator format (fw + fo fraction bits)


def quantize(net: Net, dt: float, f: Formats) -> Quantized:
    n = net.size
    if any(g != 1.0 for g in net.gains):
        raise ValueError("gains other than 1 are not supported")
    lim = 1 << 15
    w = [[rint(net.weights[j][i] * (1 << f.fw)) for i in range(n)] for j in range(n)]
    theta = [rint(b * (1 << f.fb)) for b in net.biases]
    for name, vals in (("weight", [x for row in w for x in row]), ("bias", theta)):
        if any(not -lim <= x < lim for x in vals):
            raise ValueError(f"{name} does not fit a signed 16-bit word in this format")
    rates = [dt / tau for tau in net.taus]
    ks = 0
    while rint(max(rates) * (1 << (ks + 1))) < (1 << f.kbits):
        ks += 1
    k = [rint(r * (1 << ks)) for r in rates]
    inp = [rint(x * (1 << (f.fw + f.fo))) for x in net.inputs]
    return Quantized(w=w, theta=theta, k=k, ks=ks, inp=inp)


class FixedCTRNN:
    def __init__(self, net: Net, dt: float, y0: list[float], f: Formats = Formats()):
        self.f, self.n = f, net.size
        self.q = quantize(net, dt, f)
        self.sig = SigmoidTable(f)
        self.y = [sat(rint(v * (1 << f.fy)), f.ybits) for v in y0]
        self.o = [self._sig(i) for i in range(self.n)]
        self.acc_overflows = 0  # steps*neurons where the accumulator wrapped
        self.y_saturations = 0

    def _sig(self, i: int) -> int:
        f = self.f
        return self.sig.out(self.y[i] + (self.q.theta[i] << (f.fy - f.fb)))

    def step(self) -> None:
        f, q, n = self.f, self.q, self.n
        sh = f.fw + f.fo - f.fy
        for i in range(n):
            exact = q.inp[i]
            for j in range(n):
                exact += q.w[j][i] * self.o[j]
            acc = wrap(exact, f.acc_bits)
            self.acc_overflows += acc != exact
            net = acc >> sh if sh >= 0 else acc << -sh
            diff = net - self.y[i]
            if f.diff_bits:
                prod = (q.k[i] * sat(diff >> f.diff_drop, f.diff_bits)) << f.diff_drop
            else:
                prod = q.k[i] * diff
            if f.round_dy and q.ks > 0:
                prod += 1 << (q.ks - 1)
            y = self.y[i] + (prod >> q.ks)
            ys = sat(y, f.ybits)
            self.y_saturations += ys != y
            self.y[i] = ys
        for i in range(n):
            self.o[i] = self._sig(i)

    def run(self, steps: int) -> tuple[list[list[float]], list[list[float]]]:
        """States and outputs as real numbers for steps 0..steps (step 0 is the initial condition)."""
        sy, so = 1 << self.f.fy, 1 << self.f.fo
        ys, os_ = [[v / sy for v in self.y]], [[v / so for v in self.o]]
        for _ in range(steps):
            self.step()
            ys.append([v / sy for v in self.y])
            os_.append([v / so for v in self.o])
        return ys, os_
