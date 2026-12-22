"""The hardware core in register-level simulation produces exactly the fixed-point model's states and outputs."""

import json
import os
import shutil
import subprocess
import sys

import pytest
from conftest import CPG, NETS

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(shutil.which("yosys") is None, reason="yosys not installed")


def decode(dout: str, sync: str) -> list[tuple[int, int]]:
    """(state, output) pairs from the serial read-out: 48 bits after each sync pulse, least significant first."""
    vals = []
    for t, s in enumerate(sync):
        if s == "1" and t + 48 <= len(dout):
            v = sum(int(dout[t + k]) << k for k in range(48))
            vals.append((v & 0xFFFFFFFF, v >> 32))
    return vals


def run(name, net, dt, y0, cycles, steps, bits=None, extra=()):
    out = os.path.join(HERE, "build", "nets", name)
    subprocess.run([sys.executable, os.path.join(HERE, "tools", "build_net.py"), net, repr(dt), *map(repr, y0),
                    "--out", out, "--steps", str(steps), *extra], check=True, capture_output=True)  # fmt: skip
    sim = subprocess.run(
        [os.path.join(HERE, "tools", "sim_net.sh"), out, bits or str(cycles)],
        check=True,
        capture_output=True,
        text=True,
    )
    dout, sync = sim.stdout.split()
    return decode(dout, sync), [tuple(v) for v in json.load(open(os.path.join(out, "expected.json")))["values"]]


@pytest.mark.parametrize("y0", [[0.1, -0.2], [-3.0, 4.0]])
def test_two_neuron_oscillator_bit_exact(y0):
    got, want = run("beer2_t", os.path.join(NETS, "beer2_osc.ns"), 0.01, y0, 40000, 400)
    assert len(got) >= 500 and got == want[: len(got)]


def test_walking_cpg_bit_exact():
    if not os.path.exists(CPG):
        pytest.skip("reference files missing (ctrnn/tools/fetch_refs.sh)")
    got, want = run("cpg5_t", CPG, 0.1, [0.0] * 5, 60000, 200)
    assert len(got) >= 700 and got == want[: len(got)]


def test_load_a_different_network_at_run_time():
    """The bitstream holds the two-neuron oscillator; the five-neuron CPG is loaded over the input pin and runs."""
    if not os.path.exists(CPG):
        pytest.skip("reference files missing (ctrnn/tools/fetch_refs.sh)")
    sys.path.insert(0, HERE)
    from ctrnn_fp.beer import load_ns
    from ctrnn_fp.fixed import FixedCTRNN
    from ctrnn_fp.image import expected, load_stream

    m = FixedCTRNN(load_ns(CPG), 0.1, [0.5, -0.5, 1.0, 0.0, 2.0])
    bits = "0" * 500 + load_stream(m)
    start = len(bits)
    out = os.path.join(HERE, "build", "nets", "beer2_t")
    run("beer2_t", os.path.join(NETS, "beer2_osc.ns"), 0.01, [0.1, -0.2], 100, 10)  # makes sure the design is built
    sim = subprocess.run([os.path.join(HERE, "tools", "sim_net.sh"), out, bits + "0" * 40000],
                         check=True, capture_output=True, text=True)  # fmt: skip
    dout, sync = sim.stdout.split()
    after = decode(dout[start:], sync[start:])
    assert len(after) >= 400 and after == expected(m, 200)[: len(after)]


def test_larger_table_and_decimated_readout_bit_exact():
    """A 1,024-entry sigmoid table and a read-out of every 8th step: still the model's values, and 8 times the reach."""
    got, want = run("beer2_tb10", os.path.join(NETS, "beer2_osc.ns"), 0.01, [0.1, -0.2], 40000, 3000,
                    extra=("--tab-bits", "10", "--dec", "3"))  # fmt: skip
    assert len(got) >= 150 and got == want[: len(got)]
