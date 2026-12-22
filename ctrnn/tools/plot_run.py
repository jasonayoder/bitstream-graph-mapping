#!/usr/bin/env python3
"""Figure for one or more hardware traces (tools/hw_long_run.py): the board's read-out against Beer's float code.

Each panel shows one run: dots = states read from the board (already verified equal to the fixed-point model),
thin line = Beer's float Euler step at the same time step, grey line = a fine-step float reference (step 0.001).
The gap between the dots and the grey line is the price of a coarse time step, not of the hardware.

    plot_run.py TRACE.json [TRACE.json ...] --out FIGURE.png [--neuron 0]
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from ctrnn_fp.beer import FloatCTRNN, load_ns  # noqa: E402

NETS = {"beer2_osc.ns": os.path.join(HERE, "nets", "beer2_osc.ns"),
        "cpg.ns": os.path.join(HERE, "refs", "beer", "EvolutionaryAgents", "cpg.ns")}  # fmt: skip


def signed(v: int) -> int:
    return v - (1 << 32) if v & 0x80000000 else v


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--neuron", type=int, default=0)
    a = ap.parse_args()
    fig, axes = plt.subplots(len(a.traces), 1, figsize=(9, 2.6 * len(a.traces)), squeeze=False)
    for ax, path in zip(axes[:, 0], a.traces):
        d = json.load(open(path))
        meta, tr = d["meta"], d["trace"]
        net, dt, i = load_ns(NETS[meta["net"]]), meta["dt"], a.neuron
        t_end = tr[-1]["step"] * dt
        fine = 0.001
        ys, _ = FloatCTRNN(net, meta["y0"]).run(fine, int(t_end / fine))
        ax.plot([k * fine for k in range(len(ys))], [v[i] for v in ys], color="0.7", lw=2.5, label="float, step 0.001")
        ys, _ = FloatCTRNN(net, meta["y0"]).run(dt, tr[-1]["step"])
        ax.plot(
            [k * dt for k in range(len(ys))], [v[i] for v in ys], color="C0", lw=0.9, label=f"float Euler, step {dt}"
        )
        ax.plot([r["step"] * dt for r in tr], [signed(r["y"][i]) / (1 << meta["fy"]) for r in tr], ".", color="C3",
                ms=3.5, label=f"board {meta['board']} (= fixed-point model)")  # fmt: skip
        ax.set_title(f"{meta['net']}  N={net.size}  step {dt}  {tr[-1]['step']} steps on the board in "
                     f"{meta['streams']} chained stream(s)", fontsize=9)  # fmt: skip
        ax.set_ylabel(f"state of neuron {i + 1}")
        ax.legend(fontsize=7, loc="upper right", ncol=3)
    axes[-1, 0].set_xlabel("network time")
    fig.tight_layout()
    fig.savefig(a.out, dpi=110)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
