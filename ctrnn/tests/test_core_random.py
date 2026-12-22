"""Many random networks of every size, loaded one after another into ONE simulated core, all bit-exact.

This checks the corners the two oscillators do not reach: one neuron, the largest size (14), full-scale weights
(the weighted sum reaches 224 of its limit 256), states starting at the saturation limits.
"""

import os
import random
import shutil
import subprocess
import sys

import pytest
from conftest import NETS
from ctrnn_fp.fixed import FixedCTRNN
from ctrnn_fp.image import expected, load_stream
from ctrnn_fp.randnet import random_net
from test_core_sim import decode, run

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(shutil.which("yosys") is None, reason="yosys not installed")

CASES = [
    (1, False),
    (2, False),
    (3, True),
    (5, False),
    (8, False),
    (11, True),
    (14, False),
    (14, True),
    (2, True),
    (7, False),
]
STEPS = 12


def test_random_networks_all_sizes_bit_exact():
    rnd = random.Random(20261222)
    out = os.path.join(HERE, "build", "nets", "beer2_t")
    run("beer2_t", os.path.join(NETS, "beer2_osc.ns"), 0.01, [0.1, -0.2], 100, 10)  # builds the simulator once
    bits, windows, wraps = "0" * 300, [], 0
    for n, extreme in CASES:
        net = random_net(rnd, n, extreme)
        y0 = [rnd.choice([-2000.0, 2000.0]) if extreme else rnd.uniform(-20, 20) for _ in range(n)]
        m = FixedCTRNN(net, rnd.choice([0.01, 0.05, 0.1]), y0)
        bits += load_stream(m)
        start = len(bits)
        bits += "0" * ((n + 17 + 48 + 2) * n * STEPS)
        want = expected(m, STEPS + 2)
        wraps += m.acc_overflows
        windows.append((n, extreme, start, len(bits), want))
    path = os.path.join(out, "random_bits.txt")
    open(path, "w").write(bits + "0" * 300)
    sim = subprocess.run(
        [os.path.join(HERE, "tools", "sim_net.sh"), out, "@" + path], check=True, capture_output=True, text=True
    )
    dout, sync = sim.stdout.split()
    for n, extreme, a, b, want in windows:
        got = decode(dout[a:b], sync[a:b])
        assert len(got) >= n * (STEPS - 1), (n, extreme, len(got))
        assert got == want[: len(got)], f"N={n} extreme={extreme}"
    assert wraps == 0  # up to 14 inputs of at most 16 stay below the sum's limit of 256: no wrap is possible


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
