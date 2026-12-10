"""The Python port of Beer's EulerStep gives the same doubles as his compiled C++."""

import os

import pytest
from conftest import CPG, NETS, beer_run
from ctrnn_fp.beer import FloatCTRNN, load_ns

CASES = [
    (os.path.join(NETS, "beer2_osc.ns"), 0.01, 3000, [0.1, -0.2]),
    (os.path.join(NETS, "beer2_osc.ns"), 0.01, 3000, [-0.5, 0.5]),
    (CPG, 0.1, 3000, [0.0, 0.0, 0.0, 0.0, 0.0]),
    (CPG, 0.1, 3000, [0.3, -0.1, 0.2, -0.4, 0.5]),
]


@pytest.mark.ref
@pytest.mark.parametrize("path,dt,steps,y0", CASES)
def test_port_equals_cpp(path, dt, steps, y0):
    if not os.path.exists(path):
        pytest.skip("reference files missing (ctrnn/tools/fetch_refs.sh)")
    ref_y, ref_o = beer_run(path, dt, steps, y0)
    ys, os_ = FloatCTRNN(load_ns(path), y0).run(dt, steps)
    assert [[f"{v:.17g}" for v in row] for row in ys] == ref_y
    assert [[f"{v:.17g}" for v in row] for row in os_] == ref_o


def test_load_ns_shape():
    net = load_ns(os.path.join(NETS, "beer2_osc.ns"))
    assert net.size == 2 and net.weights == [[4.5, -1.0], [1.0, 4.5]] and net.biases == [-2.75, -1.75]
