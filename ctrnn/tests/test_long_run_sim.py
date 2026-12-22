"""Chained streams (tools/hw_long_run.py) against the simulated core: the hand-over of state between streams works."""

import os
import shutil
import subprocess
import sys

import pytest
from conftest import NETS
from ctrnn_fp.beer import load_ns
from ctrnn_fp.fixed import FixedCTRNN
from test_core_sim import run

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
pytestmark = pytest.mark.skipif(shutil.which("yosys") is None, reason="yosys not installed")


class SimBoard:
    """Stands in for hw_run.Board: every stream starts from the design's power-up state, as on the board."""

    def __init__(self, out):
        self.out = out

    def stream(self, bin_path, bits):
        path = os.path.join(self.out, "long_bits.txt")
        open(path, "w").write(bits)
        sim = subprocess.run([os.path.join(HERE, "tools", "sim_net.sh"), self.out, "@" + path],
                             check=True, capture_output=True, text=True)  # fmt: skip
        dout, sync = sim.stdout.split()
        return dout, sync


def test_three_chained_streams_equal_one_model_run():
    import hw_long_run

    out = os.path.join(HERE, "build", "nets", "beer2_t")
    run("beer2_t", os.path.join(NETS, "beer2_osc.ns"), 0.01, [0.1, -0.2], 100, 10)  # builds the simulator
    net = load_ns(os.path.join(NETS, "beer2_osc.ns"))
    m = FixedCTRNN(net, 0.05, [0.3, 0.4])
    trace = hw_long_run.long_run(SimBoard(out), None, m, 3, 3, log=lambda s: None)
    ref = FixedCTRNN(net, 0.05, [0.3, 0.4])
    last = 0
    for row in trace:  # the chained trace is one uninterrupted model trajectory
        for _ in range(row["step"] - last):
            ref.step()
        last = row["step"]
        assert [v & 0xFFFFFFFF for v in ref.y] == row["y"] and ref.o == row["o"]
    assert last > 800 and trace[0]["step"] == 1
