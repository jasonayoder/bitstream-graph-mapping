"""The fixed-point model: its sigmoid, its parameter quantisation, and its agreement with Beer's float Euler."""

import math
import os
from dataclasses import replace

import pytest
from conftest import CPG, NETS
from ctrnn_fp.beer import FloatCTRNN, Net, load_ns, sigma
from ctrnn_fp.fixed import FixedCTRNN, Formats, SigmoidTable, quantize, wrap
from ctrnn_fp.metrics import measure

F = Formats()


def test_sigmoid_is_mirror_symmetric_and_monotonic():
    s = SigmoidTable(F)
    one = 1 << F.fo
    xs = list(range(-(20 << F.fy), 20 << F.fy, 4099))  # +-20, past the table range on both sides
    outs = [s.out(x) for x in xs]
    assert all(s.out(-x) + s.out(x) == one for x in xs)
    assert all(b >= a for a, b in zip(outs, outs[1:]))
    assert s.out(0) == one >> 1 and outs[0] == 0 and outs[-1] == one


@pytest.mark.parametrize("f,bound", [(F, 2.5e-4), (replace(F, tab_bits=9), 1.6e-4), (replace(F, interp=False), 8.5e-3)])
def test_sigmoid_error_against_float(f, bound):
    s = SigmoidTable(f)
    err = max(abs(s.out(x) / (1 << f.fo) - sigma(x / (1 << f.fy))) for x in range(-(18 << f.fy), 18 << f.fy, 2731))
    assert err < bound


def test_quantize_scales_the_rate_word_and_checks_ranges():
    net = Net(taus=[1.0, 2.5], biases=[0.5, -15.9], gains=[1.0, 1.0], weights=[[15.9, -16.0], [0.0, 1.0]])
    q = quantize(net, 0.01, F)
    assert max(q.k) < 1 << F.kbits <= 2 * max(q.k) + 2  # the largest rate uses the top bit of the word
    assert abs(q.k[1] / (1 << q.ks) - 0.01 / 2.5) < 2.0 ** -(q.ks + 1) + 1e-18
    assert q.w[0][1] == -(1 << 15) and q.theta[0] == 1 << (F.fb - 1)
    with pytest.raises(ValueError):
        quantize(replace_weights(net, 16.0), 0.01, F)  # +16 is one step outside Q5.11
    with pytest.raises(ValueError):
        quantize(Net(taus=[1.0], biases=[0.0], gains=[2.0], weights=[[0.0]]), 0.01, F)


def replace_weights(net: Net, v: float) -> Net:
    return Net(taus=net.taus, biases=net.biases, gains=net.gains, weights=[[v] * net.size for _ in range(net.size)])


def test_wrap_is_twos_complement():
    assert wrap((1 << 31), 32) == -(1 << 31) and wrap(-(1 << 31) - 1, 32) == (1 << 31) - 1 and wrap(5, 32) == 5


def test_accumulator_wrap_is_reported():
    net = Net(taus=[1.0] * 4, biases=[8.0] * 4, gains=[1.0] * 4, weights=[[15.9] * 4 for _ in range(4)])
    m = FixedCTRNN(net, 0.01, [8.0] * 4, replace(F, fo=15))  # sum near 64 does not fit Q5.26 in 32 bits
    m.step()
    assert m.acc_overflows > 0
    ok = FixedCTRNN(net, 0.01, [8.0] * 4, F)  # 12-bit outputs leave room for sums below 256
    ok.step()
    assert ok.acc_overflows == 0


def _errors(path, dt, steps, y0, f=F):
    net = load_ns(path)
    ref_y, _ = FloatCTRNN(net, y0).run(dt, steps)
    m = FixedCTRNN(net, dt, y0, f)
    y, _ = m.run(steps)
    r, x = measure([v[0] for v in ref_y], dt, steps // 2), measure([v[0] for v in y], dt, steps // 2)
    assert r.cycles >= 3 and m.acc_overflows == 0 and m.y_saturations == 0
    return abs(x.period / r.period - 1), abs(x.amplitude / r.amplitude - 1)


def test_two_neuron_oscillator_matches_float_euler():
    period, amplitude = _errors(os.path.join(NETS, "beer2_osc.ns"), 0.01, 25000, [0.1, -0.2])
    assert period < 5e-4 and amplitude < 2e-3


@pytest.mark.ref
def test_walking_cpg_matches_float_euler():
    if not os.path.exists(CPG):
        pytest.skip("reference files missing (ctrnn/tools/fetch_refs.sh)")
    period, amplitude = _errors(CPG, 0.1, 4000, [0.0] * 5)
    assert period < 1e-4 and amplitude < 5e-4


def test_single_multiply_euler_fails_when_its_window_saturates():
    if not os.path.exists(CPG):
        pytest.skip("reference files missing (ctrnn/tools/fetch_refs.sh)")
    period, _ = _errors(CPG, 0.1, 4000, [0.0] * 5, replace(F, diff_bits=16, diff_drop=8))
    assert period > 0.02  # documents why the full difference is multiplied


def test_measure_on_a_sine():
    dt = 0.01
    x = [math.sin(2 * math.pi * i * dt / 7.0) for i in range(5000)]
    m = measure(x, dt)
    assert abs(m.period - 7.0) < 1e-3 and abs(m.amplitude - 2.0) < 1e-3 and m.cycles == 6
