#!/usr/bin/env python3
"""Number-format study (plan test T0.1): fixed-point CTRNN against Beer's double-precision EulerStep on oscillators.

For each benchmark the reference is the float Euler trajectory (the Python port, identical to Beer's compiled C++).
Each row changes one format setting from the default and reports how the oscillation changes:

    period, amplitude   of the state of neuron 1, measured on the second half of the run
    early error         largest |o_fixed - o_float| over the first two reference periods (any neuron's output)
    wraps, sats         accumulator wrap-arounds and state saturations (must be 0)

Run from anywhere:  .venv312/bin/python ctrnn/tools/format_study.py [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import asdict, replace

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from ctrnn_fp.beer import FloatCTRNN, load_ns  # noqa: E402
from ctrnn_fp.fixed import FixedCTRNN, Formats  # noqa: E402
from ctrnn_fp.metrics import measure  # noqa: E402

BENCH = {
    # name: (network file, dt, steps, initial states)   -- dt and duration as in Beer's example programs
    "beer2": (os.path.join(HERE, "nets", "beer2_osc.ns"), 0.01, 25000, [0.1, -0.2]),
    "cpg5": (os.path.join(HERE, "refs", "beer", "EvolutionaryAgents", "cpg.ns"), 0.1, 4000, [0.0] * 5),
    # the same circuits with a ten times smaller step: small dt/tau is the hard case for the state word
    "beer2_dt0.001": (os.path.join(HERE, "nets", "beer2_osc.ns"), 0.001, 250000, [0.1, -0.2]),
    "cpg5_dt0.01": (os.path.join(HERE, "refs", "beer", "EvolutionaryAgents", "cpg.ns"), 0.01, 40000, [0.0] * 5),
}

D = Formats()
VARIANTS: list[tuple[str, Formats]] = [
    ("default", D),
    *[(f"output bits fo={v}", replace(D, fo=v)) for v in (8, 10, 14, 15)],
    *[(f"state fraction fy={v}", replace(D, fy=v)) for v in (12, 16, 24)],
    *[(f"table 2^{v} + interp", replace(D, tab_bits=v)) for v in (5, 6, 7, 9)],
    *[(f"table 2^{v}, no interp", replace(D, tab_bits=v, interp=False)) for v in (8, 10, 12)],
    *[(f"interp fraction fi={v}", replace(D, fi=v)) for v in (4, 6)],
    ("no rounding of dy", replace(D, round_dy=False)),
    *[(f"rate word kbits={v}", replace(D, kbits=v)) for v in (8, 12)],
    *[(f"16-bit diff window, drop {v}", replace(D, diff_bits=16, diff_drop=v)) for v in (6, 8, 10, 12)],
]


def cpp(runner: str, path: str, dt: float, steps: int, y0: list[float], method: str):
    exe = os.path.join(HERE, "build", "ref", runner)
    if not os.path.exists(exe):
        return None
    out = subprocess.run(
        [exe, path, repr(dt), str(steps), method, *map(repr, y0)], check=True, capture_output=True, text=True
    )
    n = len(y0)
    rows = [[float(v) for v in line.split()[1:]] for line in out.stdout.splitlines()]
    return [r[:n] for r in rows], [r[n:] for r in rows]


def compare(ref, traj, dt, wraps="", sats=""):
    (ref_y, ref_o), (y, o) = ref, traj
    half = len(ref_y) // 2
    r = measure([row[0] for row in ref_y], dt, half)
    m = measure([row[0] for row in y], dt, half)
    horizon = min(len(ref_o), int(round(2 * r.period / dt)) + 1) if r.period else len(ref_o)
    early = max(abs(a - b) for ra, rb in zip(ref_o[:horizon], o[:horizon]) for a, b in zip(ra, rb))
    return {
        "period": m.period,
        "period_err_pct": 100 * (m.period - r.period) / r.period if r.period else float("nan"),
        "amplitude": m.amplitude,
        "amp_err_pct": 100 * (m.amplitude - r.amplitude) / r.amplitude if r.amplitude else float("nan"),
        "early_err": early,
        "wraps": wraps,
        "sats": sats,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--bench", nargs="*", default=list(BENCH))
    a = ap.parse_args()
    results = {}
    for name in a.bench:
        path, dt, steps, y0 = BENCH[name]
        if not os.path.exists(path):
            print(f"## {name}: skipped, {path} missing (ctrnn/tools/fetch_refs.sh)")
            continue
        net = load_ns(path)
        ref = FloatCTRNN(net, y0).run(dt, steps)
        r = measure([row[0] for row in ref[0]], dt, steps // 2)
        print(
            f"\n## {name}: N={net.size}, dt={dt}, {steps} steps; float Euler period {r.period:.5f}, "
            f"state amplitude {r.amplitude:.5f}, {r.cycles} cycles measured"
        )
        print("| variant | period | period error % | amplitude error % | early error | wraps | sats |")
        print("|---|---|---|---|---|---|---|")
        rows = {}
        for label, runner, method in (
            ("float RK4 (Beer C++)", "beer_run", "rk4"),
            ("float Euler, Beer's FAST_SIGMOID table", "beer_run_fast", "euler"),
        ):
            traj = cpp(runner, path, dt, steps, y0, method)
            if traj is not None:
                rows[label] = compare(ref, traj, dt)
        for label, f in VARIANTS:
            try:
                m = FixedCTRNN(net, dt, y0, f)
            except ValueError as ex:
                print(f"| {label} | not possible: {ex} | | | | | |")
                continue
            traj = m.run(steps)
            rows[label] = compare(ref, traj, dt, m.acc_overflows, m.y_saturations) | {
                "formats": asdict(f),
                "ks": m.q.ks,
            }
        for label, c in rows.items():
            print(
                f"| {label} | {c['period']:.5f} | {c['period_err_pct']:+.4f} | {c['amp_err_pct']:+.4f} | "
                f"{c['early_err']:.2e} | {c['wraps']} | {c['sats']} |"
            )
        results[name] = {
            "dt": dt,
            "steps": steps,
            "y0": y0,
            "ref_period": r.period,
            "ref_amplitude": r.amplitude,
            "rows": rows,
        }
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w") as fh:
            json.dump(results, fh, indent=1)


if __name__ == "__main__":
    main()
