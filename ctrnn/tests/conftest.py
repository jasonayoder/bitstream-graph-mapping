import os
import subprocess

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NETS = os.path.join(HERE, "nets")
CPG = os.path.join(HERE, "refs", "beer", "EvolutionaryAgents", "cpg.ns")
RUNNER = os.path.join(HERE, "build", "ref", "beer_run")


def beer_run(net_path, dt, steps, y0, method="euler", runner=RUNNER):
    """Trajectory from Beer's compiled CTRNN class: (states, outputs) as lists of text fields, steps 0..steps."""
    if not os.path.exists(runner):
        pytest.skip("reference runner not built (ctrnn/tools/build_ref.sh)")
    out = subprocess.run(
        [runner, net_path, repr(dt), str(steps), method, *map(repr, y0)], check=True, capture_output=True, text=True
    ).stdout
    n = len(y0)
    rows = [line.split() for line in out.splitlines()]
    return [r[1 : 1 + n] for r in rows], [r[1 + n : 1 + 2 * n] for r in rows]
