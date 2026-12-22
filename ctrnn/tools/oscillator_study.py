#!/usr/bin/env python3
"""Wider check of the number formats: many random center-crossing networks, fixed point against float Euler.

For sizes 2..14, draws center-crossing networks (ctrnn_fp/randnet.py), keeps those whose float trajectory
oscillates (at least 4 cycles in the second half, state swing above 0.5), and compares the period and amplitude of
neuron 1 between Beer's float Euler step and the fixed-point model. Oscillations whose cycle lengths vary by more
than 1 % in the float run itself (irregular or multi-frequency) are counted separately: for them one "period" is
not a meaningful measure, and any two numerical methods drift apart.

    .venv312/bin/python ctrnn/tools/oscillator_study.py [--per-size 6] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ctrnn_fp.beer import FloatCTRNN  # noqa: E402
from ctrnn_fp.fixed import FixedCTRNN, Formats  # noqa: E402
from ctrnn_fp.metrics import measure  # noqa: E402
from ctrnn_fp.randnet import center_crossing  # noqa: E402

DT, STEPS = 0.05, 8000


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-size", type=int, default=6)
    ap.add_argument("--json")
    ap.add_argument("--tab-bits", type=int, default=8, help="sigmoid table size as a power of two (model only)")
    a = ap.parse_args()
    rnd = random.Random(1)
    rows = []
    hdr = ["N", "regular oscillators", "worst period error %", "worst amplitude error %", "irregular (skipped)"]
    print("| " + " | ".join([*hdr, "drawn", "wraps", "saturations"]) + " |")
    print("|---|---|---|---|---|---|---|---|")
    for n in (2, 3, 4, 6, 8, 10, 12, 14):
        found, drawn, worst_p, worst_a, wraps, sats, irregular = 0, 0, 0.0, 0.0, 0, 0, 0
        while found < a.per_size and drawn < 400:
            drawn += 1
            net = center_crossing(rnd, n, wmax=rnd.choice([4.0, 8.0, 16.0]))
            y0 = [rnd.uniform(-1, 1) for _ in range(n)]
            ys, _ = FloatCTRNN(net, y0).run(DT, STEPS)
            r = measure([v[0] for v in ys], DT, STEPS // 2)
            if r.cycles < 4 or r.amplitude < 0.5:
                continue
            gaps = [b - c for c, b in zip(r.crossings, r.crossings[1:])]
            if (max(gaps) - min(gaps)) / r.period > 0.01:
                irregular += 1
                continue
            m = FixedCTRNN(net, DT, y0, Formats(tab_bits=a.tab_bits))
            fy, _ = m.run(STEPS)
            x = measure([v[0] for v in fy], DT, STEPS // 2)
            pe = 100 * (x.period / r.period - 1) if x.period else float("nan")
            ae = 100 * (x.amplitude / r.amplitude - 1)
            found += 1
            worst_p = max(worst_p, abs(pe), key=lambda v: v if v == v else 1e9)
            worst_a = max(worst_a, abs(ae))
            wraps += m.acc_overflows
            sats += m.y_saturations
            rows.append({"n": n, "period": r.period, "cycles": r.cycles, "period_err_pct": pe, "amp_err_pct": ae})
        print(
            f"| {n} | {found} | {worst_p:.3f} | {worst_a:.3f} | {irregular} | {drawn} | {wraps} | {sats} |", flush=True
        )
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        json.dump(rows, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
