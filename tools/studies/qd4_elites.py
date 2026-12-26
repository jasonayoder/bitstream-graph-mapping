#!/usr/bin/env python3
"""Day 4 of the 4-day QD study: are a map's elites real, and do they carry over to another board?

    .venv312/bin/python tools/studies/qd4_elites.py build   <out> [--arm d2-gate-loops]
    .venv312/bin/python tools/studies/qd4_elites.py measure <out>             # own board 10×, then the next board 3×
    .venv312/bin/python tools/studies/qd4_elites.py report  <out>

Why (WORKLOG item 19): during the runs about half of all re-measured elites moved to another cell, and single
measurements of slow circuits proved unreliable (``results/2026-12-17_slow_candidates_remeasured``). So how much of
a finished map is real? ``build`` takes the final archive of every board's run of one arm (default: the 10-hour
gate_loops run of day 2), writes ``own/candidates_<board>.json`` (the board's own elites) and
``cross/candidates_<board>.json`` (the elites of the previous board in the ring A → B → … → A, to be measured on this
board). ``measure`` runs both through ``ring_oscillators.py``'s measurement (one process per board; edge counts,
5 × 200 ms windows; every bitstream through the firmware interlock rules and the safety mask or full pin check;
health check per board). ``report`` (``report.md``, ``elites.csv``, ``elites.png``): per elite the median frequency
and spread over the repeats, how many repeats were steady (spread < 3 %), whether the median frequency is still in the
elite's frequency bin (or a neighbouring one); **confirmed** = at least 8 of 10 repeats alive and steady and the
frequency within one bin; summarised per board and per frequency band, for the own board and for the other board."""

from __future__ import annotations

import argparse
import bisect
import csv
import glob
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "analysis"))
import remeasure_candidates  # noqa: E402
from slow_osc_features import board_letters  # noqa: E402

STEADY = 0.03
BANDS = ((0, 1e5, "< 100 kHz"), (1e5, 1e6, "100 kHz – 1 MHz"), (1e6, 4e6, "1 – 4 MHz"), (4e6, 1e12, "> 4 MHz"))


def fbin(f: float) -> int:
    """The map's frequency bin of a frequency (``freq_bin_slow56``)."""
    from bgm.descriptors.registry import FREQ_BIN_EDGES_56 as E

    return max(0, min(bisect.bisect_right(E, math.log10(f) + 1e-12) - 1, len(E) - 1))


def bin_hz(i: int) -> float:
    """The (geometric) centre frequency of a frequency bin."""
    from bgm.descriptors.registry import FREQ_BIN_EDGES_56 as E

    hi = E[i + 1] if i + 1 < len(E) else E[i] + 0.1
    return 10 ** ((E[i] + hi) / 2)


def build(out: str, arm: str, runs: str | None = None):
    """Write the own-board and other-board candidate files from the arm's final archives (``runs``: a glob of run
    folders under runs/, for studies other than the 4-day one)."""
    from plot_qd_archive import load_elites

    letters = board_letters()
    elites = {}
    for d in sorted(glob.glob(os.path.join(ROOT, "runs", runs or f"*_hw-qd4-{arm}-??????"))):
        _, el = load_elites(d)
        b = letters[d[-6:]]
        elites[b] = [{"name": f"{b}:{int(e['measures'][0])}/{int(e['measures'][1])}",
                      "genome": [int(x) for x in e["genome"]], "fbin": int(e["measures"][0]),
                      "tangle_bin": int(e["measures"][1]), "objective": float(e["objective"]), "from": b}
                     for e in el]  # fmt: skip
        print(f"board {b}: {len(elites[b])} elites")
    boards = sorted(elites)
    for sub in ("own", "cross"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    for i, b in enumerate(boards):
        json.dump({"circuits": elites[b]}, open(os.path.join(out, "own", f"candidates_{b}.json"), "w"))
        src = boards[i - 1]
        json.dump({"circuits": elites[src]}, open(os.path.join(out, "cross", f"candidates_{b}.json"), "w"))


def load(out: str, sub: str) -> list[dict]:
    """One row per elite of ``own`` or ``cross``: its cell and what the repeats on the measuring board gave."""
    rows = []
    for f in sorted(glob.glob(os.path.join(out, sub, "candidates_*.json"))):
        b = os.path.basename(f)[len("candidates_") : -len(".json")]
        meas = {}
        mf = os.path.join(out, sub, f"measurements_{b}.jsonl")
        for line in open(mf) if os.path.exists(mf) else []:
            r = json.loads(line)
            meas.setdefault(r["name"], []).append(r["freqs_hz"])
        for c in json.load(open(f))["circuits"]:
            reps = meas.get(c["name"], [])
            if not reps:
                continue
            alive = [x for x in reps if all(x)]
            means = [statistics.mean(x) for x in alive]
            spreads = [max(x) / min(x) - 1 for x in alive]
            med = statistics.median(means) if means else 0.0
            nb = fbin(med) if med >= 1000 else -9
            steady = sum(s < STEADY for s in spreads)
            rows.append({"measured_on": b, "from": c["from"], "name": c["name"], "fbin": c["fbin"],
                         "tangle_bin": c["tangle_bin"], "bin_khz": round(bin_hz(c["fbin"]) / 1e3, 2),
                         "repeats": len(reps), "alive": len(alive), "steady": steady,
                         "median_khz": round(med / 1e3, 2),
                         "median_spread_pct": round(100 * statistics.median(spreads), 2) if spreads else "",
                         "bin_shift": nb - c["fbin"] if med >= 1000 else "",
                         "confirmed": len(alive) >= 0.8 * len(reps) and steady >= 0.8 * len(reps)
                         and abs(nb - c["fbin"]) <= 1})  # fmt: skip
    return rows


def table(rows, key, labels):
    """Markdown rows: per group the elites, alive, steady, in-bin and confirmed shares."""
    out = []
    for g in labels:
        rs = [r for r in rows if key(r) == g]
        if not rs:
            continue
        n = len(rs)
        alive = sum(r["alive"] >= 0.8 * r["repeats"] for r in rs)
        steady = sum(r["steady"] >= 0.8 * r["repeats"] for r in rs)
        inbin = sum(r["bin_shift"] != "" and abs(r["bin_shift"]) <= 1 for r in rs)
        conf = sum(r["confirmed"] for r in rs)
        out.append(f"| {g} | {n} | {100 * alive / n:.0f} % | {100 * steady / n:.0f} % | {100 * inbin / n:.0f} % | "
                   f"**{100 * conf / n:.0f} %** ({conf}) |")  # fmt: skip
    return out


def band(r) -> str:
    """The frequency band of an elite's cell."""
    f = bin_hz(r["fbin"])
    return next(lab for lo, hi, lab in BANDS if lo <= f < hi)


def report(out: str):
    """report.md, elites.csv and elites.png from the measurements."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    own, cross = load(out, "own"), load(out, "cross")
    with open(os.path.join(out, "elites.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["set", *own[0]])
        w.writeheader()
        for name, rows in (("own", own), ("cross", cross)):
            w.writerows({"set": name, **r} for r in rows)
    head = ["| {} | Elites | Alive | Steady | Frequency within one bin | Confirmed |", "|---|---|---|---|---|---|"]
    bands = [lab for _, _, lab in BANDS]
    L = ["# Day 4: the elites of the 10-hour gate_loops maps, re-measured", "",
         "Alive = oscillating in at least 8 of the repeats; steady = spread between windows below 3 % in at least 8 "
         "of the repeats; confirmed = alive, steady and the median frequency within one bin of the elite's cell.", "",
         f"## On the board that found them ({own[0]['repeats']} repeats)", "", head[0].format("Board"), head[1],
         *table(own, lambda r: r["measured_on"], sorted({r["measured_on"] for r in own})),
         *table(own, lambda r: "all", ["all"]), "", head[0].format("Frequency of the cell"), head[1],
         *table(own, band, bands)]  # fmt: skip
    if cross:
        L += ["", f"## On another board ({cross[0]['repeats']} repeats; every board measures a neighbour's elites)", "",
              head[0].format("From → on"), head[1],
              *table(cross, lambda r: f"{r['from']} → {r['measured_on']}",
                     sorted({f"{r['from']} → {r['measured_on']}" for r in cross})),
              *table(cross, lambda r: "all", ["all"]), "", head[0].format("Frequency of the cell"), head[1],
              *table(cross, band, bands)]  # fmt: skip
    open(os.path.join(out, "report.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150, sharex=True, sharey=True)
    for ax, rows, title in ((axes[0], own, "on the board that found them"), (axes[1], cross, "on another board")):
        for r in rows:
            if r["median_khz"]:
                ax.scatter(r["bin_khz"], r["median_khz"], s=9, lw=0, alpha=0.6,
                           color="#1B9E77" if r["confirmed"] else "#EB6834")  # fmt: skip
        ax.plot([1, 4e4], [1, 4e4], color="#5F6878", lw=0.8, ls="--")
        n, c = len(rows), sum(r["confirmed"] for r in rows)
        ax.set_title(f"Elites re-measured {title}: {c} of {n} confirmed (green)", loc="left", fontsize=10.5)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("frequency of the elite's map cell (kHz)")
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("median re-measured frequency (kHz)")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "elites.png"))


def main() -> int:
    """Build, measure or report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("build", "measure", "report"))
    ap.add_argument("out")
    ap.add_argument("--arm", default="d2-gate-loops")
    ap.add_argument("--runs", default=None, help='build: a glob of run folders, e.g. "*_hw-fullfab-a-??????"')
    ap.add_argument("--fabric", default="8x8", choices=("8x8", "full"), help="measure: the circuits' fabric")
    a = ap.parse_args()
    if a.what == "build":
        build(a.out, a.arm, a.runs)
    elif a.what == "measure":
        remeasure_candidates.measure(os.path.join(a.out, "own"), 10, a.fabric)
        remeasure_candidates.measure(os.path.join(a.out, "cross"), 3, a.fabric)
    else:
        report(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
