#!/usr/bin/env python3
"""Analyse the pulse-ring trials: data.csv, the summary tables and the figure (no board needed).

    .venv312/bin/python pulse_decay/analyze.py <trials folder> <results folder>

Why (WORKLOG item 21): turns ``trials.jsonl`` (``trial.py``) into the deliverables — one CSV row per sweep trial, and
the numbers behind the report's questions. How the quantities are obtained:

- **Lap time** of each ring: from its ``lap`` trials (the ring oscillating in lap mode, period = two laps).
- **Pulse width in nanoseconds:** the calibration gives, per width step, the half period of the delay chain closed
  through that tap = the tap's delay + a constant (the loop's other gates). The constant is the intercept of a
  straight-line fit of half period against the number of stages; width estimate = half period − constant. Readings
  far below the others of the same tap (the chain oscillating on a harmonic) are dropped. The estimates are checked
  against the rings as rulers: a high pulse wider than one lap must fill the ring at once.
- **Fate** of a trial: ``none`` / ``died`` / ``saturated`` / ``running`` (``frames.outcome``).
- **Width change per lap and per stage:** for each ring and polarity, a straight-line fit of laps against width over
  the conditions that die (or, for growing pulses, of laps against the room left, lap time − width).
- **Lifetime in time:** laps × lap time (the stream firmware only bounds it from above: the count had stopped at the
  first reading, ``lifetime_us``).

Writes ``data.csv``, ``summary.md``, ``pulse_decay.png``."""

from __future__ import annotations

import csv
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402
from trial import rate_mhz  # noqa: E402

ORDER = ("n3c", "n5c", "n9c", "n17c", "n33c", "n9s")


def fit(xs, ys):
    """Least-squares line y = a + b x; returns (a, b)."""
    mx, my = statistics.mean(xs), statistics.mean(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b


def main() -> int:
    """Read the trials, write data.csv, summary.md and the figure."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator, NullFormatter

    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    R = [json.loads(x) for x in open(os.path.join(src, "trials.jsonl"))]
    variants = [v for v in ORDER if any(r["variant"] == v for r in R)]
    lap, half = {}, {}
    for v in variants:
        f = [x for x in (rate_mhz(r) for r in R if r["stage"] == "lap" and r["variant"] == v) if x]
        lap[v] = 500 / statistics.mean(f)  # ns: half the period
        for k in range(8):
            hp = [500 / x for x in (rate_mhz(r) for r in R if r["stage"] == "cal" and r["variant"] == v
                                    and r["wsel"] == k) if x]  # fmt: skip
            hp = [h for h in hp if h > 0.6 * max(hp)]  # drop harmonics
            half[(v, k)] = statistics.mean(hp)
    # one calibration for all builds: the chain sits in the same cells; median over the builds per tap
    hp_tap = [statistics.median(half[(v, k)] for v in variants) for k in range(8)]
    c0, per_stage = fit(design.TAPS, hp_tap)
    width = [h - c0 for h in hp_tap]

    S = [r for r in R if r["stage"] == "sweep"]
    rows, trial_no = [], {}
    for r in S:
        key = (r["variant"], r["pol"], r["wsel"])
        trial_no[key] = trial_no.get(key, 0) + 1
        stopped = r["stopped_at"]
        rows.append({"ring_len": r["ring_len"], "placement": r["placement"], "polarity": "low" if r["pol"] else "high",
                     "pulse_width_stages": design.TAPS[r["wsel"]], "pulse_width_ns_est": round(width[r["wsel"]], 2),
                     "trial": trial_no[key], "laps": r["laps"], "fate": r["fate"],
                     "lifetime_ns_est": round(r["laps"] * lap[r["variant"]], 1) if stopped is not None else "",
                     "lifetime_us": "" if stopped is None else round(r["t_us"][stopped], 1),
                     "timed_out": int(r["fate"] == "running"), "lap_ns": round(lap[r["variant"]], 2),
                     "notes": f"board {r['board']}; lifetime_us is an upper bound (first reading)"})  # fmt: skip
    with open(os.path.join(out, "data.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def cond(v, p, k):
        rs = [r for r in S if r["variant"] == v and r["pol"] == p and r["wsel"] == k]
        fates = sorted({r["fate"] for r in rs})
        laps = [r["laps"] for r in rs]
        return fates, laps

    L = ["# Pulse-ring trials: summary", "",
         f"{len(S):,} sweep trials. Fates: " + ", ".join(f"{f} {sum(r['fate'] == f for r in S):,}"
                                                         for f in ("none", "died", "saturated", "running")) + ".", "",
         "## Lap time and pulse widths", "", "| Ring | Stages | Placement | Lap time | Per stage |",
         "|---|---|---|---|---|"]  # fmt: skip
    for v in variants:
        n, pl = design.VARIANTS[v]
        L.append(f"| {v} | {n} | {pl} | {lap[v]:.2f} ns | {lap[v] / n:.2f} ns |")
    L += ["", f"Delay chain: {per_stage:.2f} ns per stage; constant of the calibration loop {c0:.2f} ns.", "",
          "| Width step (stages) | " + " | ".join(map(str, design.TAPS)) + " |", "|---|" + "---|" * 8,
          "| Half period measured (ns) | " + " | ".join(f"{h:.1f}" for h in hp_tap) + " |",
          "| Pulse width estimate (ns) | " + " | ".join(f"{x:.1f}" for x in width) + " |", "",
          "## Fate and laps per condition (30 trials each)", "",
          "D = died, S = saturated (grew until the ring was full), N = nothing circulated; the number is the lap count "
          "(a range if the trials differ); * = more than one fate among the 30 trials.", "",
          "| Ring | Pulse | " + " | ".join(f"{t} st ({x:.1f} ns)" for t, x in zip(design.TAPS, width)) + " |",
          "|---|---|" + "---|" * 8]  # fmt: skip
    same = total = 0
    rates = {}
    for v in variants:
        for p in (0, 1):
            cells, xs, ys, kind = [], [], [], None
            for k in range(8):
                fates, laps = cond(v, p, k)
                total += 1
                same += len(set(laps)) == 1 and len(fates) == 1
                rng = f"{min(laps)}" + ("" if min(laps) == max(laps) else f"–{max(laps)}")
                cells.append(f"{fates[0][0].upper()}{rng}" + ("*" if len(fates) > 1 else ""))
                if fates == ["died"]:
                    xs.append(width[k])
                    ys.append(statistics.mean(laps))
                    kind = "shrinks"
                elif fates == ["saturated"] and width[k] < lap[v] and statistics.mean(laps) >= 1:
                    xs.append(lap[v] - width[k])
                    ys.append(statistics.mean(laps))
                    kind = kind or "grows"
            L.append(f"| {v} | {'low' if p else 'high'} | " + " | ".join(cells) + " |")
            if len(xs) >= 2 and len(set(ys)) > 1:
                _, b = fit(xs, ys)  # laps per ns → ns per lap
                rates[(v, p)] = (kind, 1 / b, 1 / b / design.VARIANTS[v][0])
    L += ["", f"Conditions in which all 30 trials gave the same lap count and fate: {same} of {total}.", "",
          "## Width change per lap (from the slope of laps against width)", "",
          "| Ring | Pulse | Direction | Per lap | Per stage | Share of the stage delay |",
          "|---|---|---|---|---|---|"]  # fmt: skip
    for (v, p), (kind, per_lap, per_st) in rates.items():
        share = 100 * per_st / (lap[v] / design.VARIANTS[v][0])
        L.append(f"| {v} | {'low' if p else 'high'} | {kind} | {per_lap:.2f} ns | {per_st:.2f} ns | {share:.0f} % |")
    open(os.path.join(out, "summary.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.4), dpi=150, sharex=True)
    col = {"died": "#2A78D6", "saturated": "#EB6834", "none": "#9AA3B2", "running": "#1B9E77"}
    for ax, v in zip(axes.flat, variants):
        n, pl = design.VARIANTS[v]
        for p, mk in ((0, "o"), (1, "s")):
            for k in range(8):
                fates, laps = cond(v, p, k)
                ax.errorbar([width[k]], [statistics.mean(laps)], yerr=[[statistics.mean(laps) - min(laps)],
                            [max(laps) - statistics.mean(laps)]], marker=mk, ms=7, color=col[fates[0]],
                            mfc=col[fates[0]] if p == 0 else "white", capsize=3, lw=1, ls="none")  # fmt: skip
        ax.axvline(lap[v], color="#5F6878", ls="--", lw=1)
        ax.text(lap[v], ax.get_ylim()[1] * 0.97, f" one lap\n {lap[v]:.1f} ns", fontsize=8, color="#5F6878", va="top",
                ha="left" if lap[v] < 30 else "right")  # fmt: skip
        ax.set_xscale("log")
        ax.set_xticks([2, 5, 10, 20, 40], ["2", "5", "10", "20", "40"])
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(1, 70)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_title(f"{n} stages, {pl}", loc="left", fontsize=10.5)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    for ax in axes[1]:
        ax.set_xlabel("injected pulse width (ns, estimate)")
    for ax in axes[:, 0]:
        ax.set_ylabel("laps until the count stopped")
    from matplotlib.lines import Line2D

    h = [Line2D([], [], marker="o", ls="none", color="#14213D", label="high pulse"),
         Line2D([], [], marker="s", ls="none", color="#14213D", mfc="white", label="low pulse"),
         Line2D([], [], marker="o", ls="none", color=col["died"], label="died (ring idle again)"),
         Line2D([], [], marker="o", ls="none", color=col["saturated"], label="grew until the ring was full"),
         Line2D([], [], marker="o", ls="none", color=col["none"], label="nothing circulated")]  # fmt: skip
    fig.legend(handles=h, loc="upper center", ncol=5, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(out, "pulse_decay.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
