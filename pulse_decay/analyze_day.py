#!/usr/bin/env python3
"""Analyse the 24-hour drift run of the Phase 1 pulse ring on all boards: day.md and day.png (no board needed).

    .venv312/bin/python pulse_decay/analyze_day.py <runs folder> <results folder>

``<runs folder>`` holds ``ph1_day_<board>/trials.jsonl`` (``trial2.py drift``) and, for the last panel, board I's two
earlier drift runs (``ph1_drift``, ``ph1_drift2_I``).

Why (WORKLOG item 23): the question was whether the ring's balance follows the day/night cycle and whether the boards
move together. Each board has its own mixes, so the mixes are put on one scale, the **balance score** of a trial — how
far its outcome is towards "high pulses win": for a high pulse, died after L laps = log10(L+1), still running = 6,
grew until the ring was full after L laps = 12 − log10(L+1); for a low pulse the mirror image (filled the ring =
log10(L+1), running = 6, died = 12 − log10(L+1)). The **balance index** of a board is the mean over its sensitive
series (mix × polarity whose block means vary by more than 0.1) of the series' block mean, each series standardised
(mean 0, standard deviation 1 over the run). The speed is the number of laps completed by pulses still running."""

from __future__ import annotations

import json
import math
import os
import statistics as st
import sys
import time

BOARDS = "ABCDEFGI"


def score(r: dict) -> float:
    """Balance score of one trial (see the module docstring)."""
    lg = math.log10(r["laps"] + 1)
    if r["fate"] == "running":
        return 6.0
    forward = "died" if r["pol"] == 0 else "saturated"
    return lg if r["fate"] == forward else 12 - lg


def blocks(path: str) -> list[list[dict]]:
    """The pulse trials of a drift run, split into blocks at gaps of more than 60 s."""
    D = [r for r in map(json.loads, open(path)) if r["stage"] == "drift"]
    out = [[D[0]]]
    for r in D[1:]:
        if r["time"] - out[-1][-1]["time"] > 60:
            out.append([r])
        else:
            out[-1].append(r)
    return out


def corr(a: list[float], b: list[float]) -> float:
    """Pearson correlation."""
    ma, mb = st.mean(a), st.mean(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(
        sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)
    )


def main() -> int:
    """Read the runs, write day.md and day.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    src, out = sys.argv[1], sys.argv[2]
    idx, hrs, res, rows, t0 = {}, {}, {}, [], None
    for b in BOARDS:
        B = blocks(os.path.join(src, f"ph1_day_{b}", "trials.jsonl"))
        t0 = t0 or B[0][0]["time"]
        hrs[b] = [(x[0]["time"] - t0) / 3600 for x in B]
        keys = sorted({(r["mix"], r["pol"]) for r in B[0]})
        ser = {k: [st.mean(score(r) for r in x if (r["mix"], r["pol"]) == k) for x in B] for k in keys}
        sens = {k: v for k, v in ser.items() if st.pstdev(v) > 0.1}
        z = [[(x - st.mean(v)) / st.pstdev(v) for x in v] for v in sens.values()]
        idx[b] = v = [st.mean(c) for c in zip(*z)]
        n = len(v)
        slope = sum((i - (n - 1) / 2) * (y - st.mean(v)) for i, y in enumerate(v)) / sum(
            (i - (n - 1) / 2) ** 2 for i in range(n)
        )
        res[b] = [y - st.mean(v) - slope * (i - (n - 1) / 2) for i, y in enumerate(v)]
        up = sum(st.mean(s[-24:]) > st.mean(s[:24]) for s in sens.values())
        speed = []
        for k in keys:
            laps = [[r["laps"] for r in x if (r["mix"], r["pol"]) == k and r["fate"] == "running"] for x in B]
            if all(len(x) >= 5 for x in laps):
                speed.append(100 * (st.mean(map(st.median, laps[-24:])) / st.mean(map(st.median, laps[:24])) - 1))
        ref = {(r["laps"], r["fate"]) for x in B for r in x if r["mix"] == 0}
        rows.append(f"| {b} | {len(B)} | {len(sens)} | {up} of {len(sens)} | {st.mean(v[:24]):+.2f} | "
                    f"{st.mean(v[60:84]):+.2f} | {st.mean(v[-24:]):+.2f} | "
                    + (f"{st.mean(speed):+.3f} %" if speed else "—") + f" | {len(ref)} |")  # fmt: skip
    hourly = {b: [st.mean(res[b][i * 6 : (i + 1) * 6]) for i in range(len(res[b]) // 6)] for b in BOARDS}
    L = ["# 24-hour drift run on eight boards: summary", "",
         f"Start {time.strftime('%Y-%m-%d %H:%M', time.localtime(t0))}; a block every 10 minutes. Balance score and "
         "index: see `pulse_decay/analyze_day.py`. Index columns: mean over the first 4 hours, hours 10–14, the last 4 "
         "hours (in standard deviations of each series over the run). Speed: change of the laps completed by running "
         "pulses, last 4 hours against the first 4. Reference: number of different (laps, fate) outcomes of mix 0 in "
         "the whole run.", "",
         "| Board | Blocks | Sensitive series | Series that ended higher | Index, first 4 h | middle | last 4 h | "
         "Speed | Reference outcomes |", "|---|---|---|---|---|---|---|---|---|", *rows, "",
         "## Do the boards move together beyond the common trend?", "",
         "Correlation of the hourly means of the index after removing each board's straight-line trend:", "",
         "| | " + " | ".join(BOARDS) + " |", "|---|" + "---|" * len(BOARDS)]  # fmt: skip
    for a in BOARDS:
        L.append(
            f"| {a} | " + " | ".join("—" if a == c else f"{corr(hourly[a], hourly[c]):+.2f}" for c in BOARDS) + " |"
        )
    open(os.path.join(out, "day.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    fig, axes = plt.subplots(3, 3, figsize=(14, 9.5), dpi=150)
    clock = lambda h: time.strftime("%H:%M", time.localtime(t0 + h * 3600))  # noqa: E731
    for ax, b in zip(axes.flat, BOARDS):
        ax.plot(hrs[b], idx[b], ".", ms=3, color="#B9C2D0")
        n = len(idx[b]) // 6
        ax.plot([st.mean(hrs[b][i * 6:(i + 1) * 6]) for i in range(n)],
                [st.mean(idx[b][i * 6:(i + 1) * 6]) for i in range(n)], "-", lw=2, color="#2A78D6")  # fmt: skip
        ax.axhline(0, color="#9AA3B2", lw=0.8)
        ax.set_ylim(-2.6, 2.6)
        ax.set_xticks(range(0, 25, 6), [clock(h) for h in range(0, 25, 6)])
        ax.set_title(f"Board {b}: balance index (blocks and hourly mean)", loc="left", fontsize=10)
    ax = axes.flat[8]
    col = {47: "#EB6834", 53: "#1B9E77"}
    for run in ("ph1_drift", "ph1_drift2_I", "ph1_day_I"):
        B = blocks(os.path.join(src, run, "trials.jsonl"))
        step = 3 if run != "ph1_day_I" else 1  # 3-minute blocks in the short runs: pool three
        for m, c in col.items():
            xs, ys = [], []
            for i in range(0, len(B) - step + 1, step):
                rs = [r for x in B[i : i + step] for r in x if r["mix"] == m and r["pol"] == 0]
                xs.append((B[i][0]["time"] - t0) / 3600)
                ys.append(st.median(r["laps"] for r in rs))
            ax.plot(xs, ys, ".", ms=3, color=c, alpha=0.45)
            k = 6
            ax.plot([st.mean(xs[i:i + k]) for i in range(0, len(xs) - k + 1, k)],
                    [10 ** st.mean(math.log10(y) for y in ys[i:i + k]) for i in range(0, len(ys) - k + 1, k)],
                    "-", lw=2, color=c)  # fmt: skip
    for m, c in col.items():
        ax.text(24.5, 3e4 if m == 53 else 6e3, f"mix {m}", color=c, fontsize=9)
    ax.set_yscale("log")
    ax.set_xticks(range(-6, 25, 6), [clock(h) for h in range(-6, 25, 6)])
    ax.set_xlim(-8, 28)
    ax.set_title("Board I, three runs: median lifetime of a high pulse (laps)", loc="left", fontsize=10)
    for ax in axes.flat:
        ax.grid(axis="y", color="#E3E6EB", lw=0.8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    for ax in axes[2]:
        ax.set_xlabel("clock time (2026-12-28 to 12-29)")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "day.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
