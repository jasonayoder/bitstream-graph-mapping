#!/usr/bin/env python3
"""Analyse a drift run of the Phase 1 pulse ring: drift.md and drift.png (no board needed).

    .venv312/bin/python pulse_decay/analyze_drift.py <drift run folder> <results folder> [name]

Why (WORKLOG item 23, step 2 "time"): ``trial2.py drift`` repeats the same block of trials every few minutes on an
untouched board. This script shows whether the ring's balance wanders with time alone: per block and mix, the median
lifetime of a high pulse, the share of pulses still running at the last reading, the number of laps a running pulse
completed (its speed), and the ring's lap time. Blocks are told apart by gaps of more than a minute between trials.
The lap-time trials of a block come in pairs; the ring sometimes oscillates on its third harmonic in lap mode (three
edges circulating), so only readings within 5 % of the mix's slowest reading (the fundamental) are used. A gap of
more than ten minutes between blocks (``trial2.py drift --pause``) is shaded in the figure. Output files are
``<name>.md`` and ``<name>.png`` (default name: ``drift``)."""

from __future__ import annotations

import json
import os
import statistics as st
import sys


def blocks(rs: list[dict]) -> list[list[dict]]:
    """Split trials into blocks at gaps of more than 60 s."""
    out = [[rs[0]]]
    for r in rs[1:]:
        if r["time"] - out[-1][-1]["time"] > 60:
            out.append([r])
        else:
            out[-1].append(r)
    return out


def main() -> int:
    """Read the trials, write drift.md and drift.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    src, out = sys.argv[1], sys.argv[2]
    name = sys.argv[3] if len(sys.argv) > 3 else "drift"
    R = [json.loads(x) for x in open(os.path.join(src, "trials.jsonl"))]
    D, LP = [r for r in R if r["stage"] == "drift"], [r for r in R if r["stage"] == "drift-lap"]
    B, LB = blocks(D), blocks(LP)
    t0 = D[0]["time"]
    tm = [(b[0]["time"] - t0) / 60 for b in B]
    mixes = sorted({r["mix"] for r in D})

    def per_block(m, p, fn):
        return [fn([r for r in b if r["mix"] == m and r["pol"] == p]) for b in B]

    def lap_ns(m):
        """Fundamental lap time of mix ``m`` per block (None if both readings of a block were harmonics)."""
        v = [[500 * (r["t_us"][-1] - r["t_us"][0]) / (r["counts"][-1] - r["counts"][0]) for r in b if r["mix"] == m]
             for b in LB]  # fmt: skip
        top = max(x for b in v for x in b)
        return [st.mean(k) if (k := [x for x in b if x > 0.95 * top]) else None for b in v]

    q = len(B) // 4
    quarters = lambda v: " / ".join(f"{st.mean(v[i * q : (i + 1) * q]):,.4g}" for i in range(4))  # noqa: E731
    L = ["# Drift run: summary", "",
         f"{len(B)} blocks over {tm[-1]:.0f} minutes, {len(D):,} pulse trials, board {D[0]['board']}, variant "
         f"{D[0]['variant']}. Each cell: mean over the blocks of the four quarters of the run (first / … / last).", "",
         "| Mix | Pulse | Fates (all blocks) | Median laps | Trials of 20 still running | "
         "Trials of 20 over 1,000 laps |",
         "|---|---|---|---|---|---|"]  # fmt: skip
    for m in mixes:
        for p in (0, 1):
            rs = [r for r in D if r["mix"] == m and r["pol"] == p]
            fates = ", ".join(f"{f} {n}" for f in ("died", "saturated", "running")
                              if (n := sum(r["fate"] == f for r in rs)))  # fmt: skip
            L.append(
                f"| {m} | {'low' if p else 'high'} | {fates} | "
                f"{quarters(per_block(m, p, lambda x: st.median(r['laps'] for r in x)))} | "
                f"{quarters(per_block(m, p, lambda x: sum(r['fate'] == 'running' for r in x)))} | "
                f"{quarters(per_block(m, p, lambda x: sum(r['laps'] > 1000 for r in x)))} |"
            )
    L += ["", "## Speed", "", "| Mix | Lap time, first quarter | last quarter | Change |", "|---|---|---|---|"]
    for m in mixes:
        v = [x for x in lap_ns(m) if x]
        a, b = st.mean(v[: len(v) // 4]), st.mean(v[-(len(v) // 4) :])
        L.append(f"| {m} | {a:.3f} ns | {b:.3f} ns | {100 * (b / a - 1):+.3f} % |")
    run = {}
    for m in mixes:
        for p in (0, 1):
            v = per_block(m, p, lambda x: [r["laps"] for r in x if r["fate"] == "running"])
            if all(len(x) >= 5 for x in v):
                run[(m, p)] = [st.median(x) for x in v]
    L += ["", "Laps completed by pulses still running at the last reading (median per block):", ""]
    for (m, p), v in run.items():
        L.append(f"- mix {m}, {'low' if p else 'high'} pulse: {v[0]:,.0f} in the first block, {v[-1]:,.0f} in the last "
                 f"({100 * (v[-1] / v[0] - 1):+.3f} %)")  # fmt: skip
    open(os.path.join(out, name + ".md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    col = ["#2A78D6", "#EB6834", "#1B9E77", "#8E5BD1"]
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.4), dpi=150)
    cut = [i + 1 for i in range(len(tm) - 1) if tm[i + 1] - tm[i] > 10]  # break the lines at a pause

    def draw(a, v, c, label):
        """One series, broken at pauses, labelled at its right end."""
        for lo, hi in zip([0, *cut], [*cut, len(tm)]):
            a.plot(tm[lo:hi], v[lo:hi], "o-", ms=4, lw=1.5, color=c)
        a.text(tm[-1] + 2, st.mean(v[-5:]), label, color=c, va="center", fontsize=9)

    share = {(m, p): sum(r["fate"] == "running" for r in D if r["mix"] == m and r["pol"] == p) * len(mixes) * 2 / len(D)
             for m in mixes for p in (0, 1)}  # fmt: skip
    near = [m for m in mixes if m and share[(m, 0)] < 0.1][:3]
    for c, m in zip(col, near):
        draw(ax[0], per_block(m, 0, lambda x: st.median(r["laps"] for r in x)), c, f"mix {m}")
    ax[0].set_yscale("log")
    ax[0].set_title("Below balance: median lifetime of a high pulse (laps)", loc="left", fontsize=10)
    for c, (m, p) in zip(col, [k for k, v in share.items() if 0.1 <= v <= 0.97][:4]):
        draw(ax[1], per_block(m, p, lambda x: 100 * sum(r["fate"] == "running" for r in x) / len(x)), c,
             f"{m} {'low' if p else 'high'}")  # fmt: skip
    ax[1].set_ylim(-3, 103)
    ax[1].set_title("At balance: pulses still running after 18 ms (%), mix and pulse", loc="left", fontsize=10)
    for c, ((m, p), v) in zip(col, run.items()):
        draw(ax[2], [100 * (x / v[0] - 1) for x in v], c, f"{m} {'low' if p else 'high'}")
    ax[2].axhline(0, color="#9AA3B2", lw=1)
    ax[2].set_title("Speed: laps completed by a running pulse (% change)", loc="left", fontsize=10)
    gaps = [(tm[i], tm[i + 1]) for i in range(len(tm) - 1) if tm[i + 1] - tm[i] > 10]
    for a in ax:
        for g0, g1 in gaps:
            a.axvspan(g0 + 1, g1 - 1, color="#EEF0F3", lw=0)
        a.set_xlabel("minutes since the start of the run")
        a.set_xlim(-3, tm[-1] + 16)
        a.grid(axis="y", color="#E3E6EB", lw=0.8)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, name + ".png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
