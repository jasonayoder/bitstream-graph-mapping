#!/usr/bin/env python3
"""Analyse the warm-up experiment of the pulse ring (WORKLOG item 24): warm.md and warm.png (no board needed).

    .venv312/bin/python pulse_decay/analyze_warm.py <runs folder> <results folder>

``<runs folder>`` holds ``warm_<board>/trials.jsonl`` and ``arm.txt`` (``trial2.py drift --temps --dose …``).

Why: the plan (``PLAN_TEMPERATURE.md``) set three explanations of the balance's drift against each other — a warm-up
with use (the user's hypothesis), the room, ageing under use — with two start times 12 hours apart and two doses of
use between blocks. Per board and block this script takes the **balance score** (mean over the board's sensitive
series of the score of ``analyze_day.py``: higher = further towards "high pulses win"; not standardised here, so
that sizes can be compared between boards) and the **quiet temperature** (mean of the valid readings around the
block), and reports: the change of both against the hours since the board's start, by dose and group; the score's
dependence on the temperature (all blocks, and after removing each quantity's straight-line trend in time — the
second isolates the room's ups and downs); the speed of running pulses."""

from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_day import score  # noqa: E402

BOARDS = "ADIFBEGC"


def load(folder: str) -> dict:
    """One board's run: per block its time, balance score and quiet temperature; dose; start."""
    R = [json.loads(x) for x in open(os.path.join(folder, "trials.jsonl"))]
    D = [r for r in R if r["stage"] == "drift"]
    T = [r for r in R if r.get("quiet_temp_c") is not None]
    B = [[D[0]]]
    for r in D[1:]:
        if r["time"] - B[-1][-1]["time"] > 60:
            B.append([r])
        else:
            B[-1].append(r)
    tb = np.array([x[0]["time"] for x in B])
    keys = sorted({(r["mix"], r["pol"]) for r in B[0] if r["mix"]})
    ser = {k: np.array([np.mean([score(r) for r in x if (r["mix"], r["pol"]) == k]) for x in B]) for k in keys}
    sens = [k for k in keys if ser[k].std() > 0.1]
    tt, tv = np.array([r["time"] for r in T]), np.array([r["quiet_temp_c"] for r in T])
    first = tv[0]
    temp = np.array([tv[np.abs(tt - t) < 330].mean() for t in tb])
    return {"t0": D[0]["time"], "h": (tb - D[0]["time"]) / 3600, "clock": tb, "first_temp": first, "temp": temp,
            "score": np.mean([ser[k] for k in sens], axis=0), "series": len(sens),
            "dose": open(os.path.join(folder, "arm.txt")).read().split()[1]}  # fmt: skip


def hourly(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Means over groups of six blocks (one hour)."""
    n = len(x) // 6
    return x[: n * 6].reshape(n, 6).mean(1), y[: n * 6].reshape(n, 6).mean(1)


def main() -> int:
    """Read the runs, write warm.md and warm.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    runs = {b: load(os.path.join(src, f"warm_{b}")) for b in BOARDS}
    t_first = min(r["t0"] for r in runs.values())
    L = ["# Warm-up experiment: summary", "",
         "Balance score: mean over the board's sensitive series (higher = further towards 'high pulses win'). Quiet "
         "temperature: the RP2350's sensor read with the FPGA quiet. 'After 30 min' etc.: means over the blocks "
         "around that time. Slopes: score per °C over all blocks, and after removing both quantities' straight-line "
         "trends in time (what is left is mostly the room's ups and downs).", "",
         "| Board | Use between blocks | Start | Blocks | Temperature: first read → after 30 min → mean of hours "
         "6–48 | Score: first hour → hours 20–24 → last 4 hours | Score change | Score per °C, all blocks (r) | "
         "after removing the trends (r) |", "|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for b, r in runs.items():
        h, s, t = r["h"], r["score"], r["temp"]
        m = lambda v, lo, hi, h=h: v[(h >= lo) & (h < hi)].mean()  # noqa: E731
        dt, ds = t - np.polyval(np.polyfit(h, t, 1), h), s - np.polyval(np.polyfit(h, s, 1), h)
        L.append(f"| {b} | {r['dose']} | {time.strftime('%m-%d %H:%M', time.localtime(r['t0']))} | {len(h)} | "
                 f"{r['first_temp']:.1f} → {m(t, 0.4, 0.7):.1f} → {m(t, 6, 48):.1f} °C | {m(s, 0, 1):.2f} → "
                 f"{m(s, 20, 24):.2f} → {m(s, h.max() - 4, 99):.2f} | {m(s, h.max() - 4, 99) - m(s, 0, 1):+.2f} | "
                 f"{np.polyfit(t, s, 1)[0]:+.2f} ({np.corrcoef(t, s)[0, 1]:+.2f}) | "
                 f"{np.polyfit(dt, ds, 1)[0]:+.2f} ({np.corrcoef(dt, ds)[0, 1]:+.2f}) |")  # fmt: skip
    open(os.path.join(out, "warm.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    col = {"heavy": "#EB6834", "light": "#2A78D6"}
    fig, ax = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    for b, r in runs.items():
        if b == "C":
            continue  # abnormal board, stopped after 27 hours: in the table only
        late = r["t0"] - t_first > 3600
        style = {"color": col[r["dose"]], "ls": "--" if late else "-", "lw": 1.7}
        x, y = hourly(r["h"], r["score"])
        ax[0].plot(x, y - y[0], **style)
        ax[0].text(x[-1] + 0.5, y[-1] - y[0], b, fontsize=9, color=col[r["dose"]], va="center")
        x, y = hourly(r["h"], r["temp"])
        ax[1].plot(np.concatenate([[0], x]), np.concatenate([[0], y - r["first_temp"]]), **style)
        ax[1].text(x[-1] + 0.5, y[-1] - r["first_temp"], b, fontsize=9, color=col[r["dose"]], va="center")
        x, y = hourly((r["clock"] - t_first) / 3600, r["score"])
        ax[2].plot(x, y - y[0], **style)
        ax[2].text(x[-1] + 0.5, y[-1] - y[0], b, fontsize=9, color=col[r["dose"]], va="center")
    ax[0].set_title("Balance score: change since the board's first hour", loc="left", fontsize=10)
    ax[1].set_title("Quiet temperature: change since the first reading (°C)", loc="left", fontsize=10)
    ax[2].set_title("The same score changes against the clock", loc="left", fontsize=10)
    ax[0].set_xlabel("hours since the board started")
    ax[1].set_xlabel("hours since the board started")
    ax[2].set_xlabel(f"hours since {time.strftime('%Y-%m-%d %H:%M', time.localtime(t_first))}")
    from matplotlib.lines import Line2D

    ax[0].legend(handles=[Line2D([], [], color=col["heavy"], label="heavy use between blocks"),
                          Line2D([], [], color=col["light"], label="light use (everything quiet)"),
                          Line2D([], [], color="#5F6878", ls="--", label="started 12 hours later")],
                 frameon=False, fontsize=9, loc="upper left")  # fmt: skip
    for a in ax:
        a.axhline(0, color="#9AA3B2", lw=0.8)
        a.grid(axis="y", color="#E3E6EB", lw=0.8)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "warm.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
