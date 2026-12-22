#!/usr/bin/env python3
"""Sanity check on the board: random networks of many sizes, each loaded at run time and compared bit for bit.

The hardware twin of tests/test_core_random.py: sizes 1..14, weights uniform or all at the extremes, start states
up to the saturation limits. One stream per network, all in one reservation of board G.

    hw_random.py --bitstream DIR [--seed 1] [--tab-bits 8] [--out FILE.json]
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))

import hw_long_run  # noqa: E402
import hw_run  # noqa: E402
from ctrnn_fp.fixed import FixedCTRNN, Formats  # noqa: E402
from ctrnn_fp.randnet import random_net  # noqa: E402

CASES = [
    (1, False),
    (2, False),
    (2, True),
    (3, True),
    (5, False),
    (7, False),
    (8, True),
    (11, False),
    (14, False),
    (14, True),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bitstream", required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--tab-bits", type=int, default=8)
    ap.add_argument("--out")
    a = ap.parse_args()
    rnd, rows = random.Random(a.seed), []
    with hw_run.Board("G") as board:
        for n, extreme in CASES:
            net = random_net(rnd, n, extreme)
            y0 = [rnd.choice([-2000.0, 2000.0]) if extreme else rnd.uniform(-20, 20) for _ in range(n)]
            dt = rnd.choice([0.01, 0.05, 0.1])
            m = FixedCTRNN(net, dt, y0, Formats(tab_bits=a.tab_bits))
            trace = hw_long_run.long_run(board, os.path.join(a.bitstream, "ctrnn.bin"), m, 1, 0, log=lambda s: None)
            rows.append({"n": n, "extreme": extreme, "dt": dt, "steps": len(trace), "values": len(trace) * n})
            print(f"N={n:2d} {'extreme' if extreme else 'uniform'} dt={dt}: {len(trace)} steps, "
                  f"{len(trace) * n} values equal to the model")  # fmt: skip
    print(f"PASS: {len(rows)} networks, {sum(r['values'] for r in rows)} values")
    if a.out:
        json.dump({"seed": a.seed, "tab_bits": a.tab_bits, "board": "G", "cases": rows}, open(a.out, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
