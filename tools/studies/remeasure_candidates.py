#!/usr/bin/env python3
"""Re-measure slow, steady-looking circuits on the board that found them: are they really steady?

    .venv312/bin/python tools/studies/remeasure_candidates.py build <out> <candidates.csv>
    .venv312/bin/python tools/studies/remeasure_candidates.py measure <out> [--k 10]
    .venv312/bin/python tools/studies/remeasure_candidates.py report <out>

Why (WORKLOG item 19): MAP-Elites measures most circuits once (5 windows of 200 ms). A slow circuit that looked steady
once can be erratic — the oscillation MAP-Elites of journal 26 found slow elites that did not reproduce. The seed-pool
study (``results/2026-12-17_seed_pool_study``) listed 93 steady-looking circuits below 300 kHz (``slow_steady.csv``:
arm, board, evaluation number); this measures each again ``k`` times on its own board.

``build``: looks up each candidate's genome in its run's ``evaluations.jsonl`` and writes one circuits file per board
(``candidates_<board>.json``), plus the 8-node hand-built ring on every board as a control (known: ~35 MHz,
0.02 % spread). ``measure``: one process per board, every circuit ``k`` times in random order, with
``ring_oscillators.py``'s measurement (edge counts on pin 27, the oscillation task's 5 × 200 ms windows, every
bitstream through the firmware interlock rules and the safety mask or full pin check, health check at the end).
``report``: per candidate the original frequency and spread, the median re-measured ones, how many repeats were
steady (spread < 3 %) and the repeat-to-repeat frequency range. A candidate is **confirmed** if at least 8 of the
k repeats are steady and its median frequency is within 10 % of the original; ``report.md``, ``remeasure.csv``,
``remeasure.png``."""

from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "analysis"))
from seed_study import ARMS, runs_of  # noqa: E402
from slow_osc_features import board_letters  # noqa: E402

STEADY = 0.03


def build(out, csv_path):
    """Write candidates_<board>.json with each candidate's genome (and the 8-node ring as a control)."""
    from bgm.recorder import hex_genome

    letters = board_letters()
    prefix = {label.split(" ")[0] if not label.startswith("random") else "random": p for label, p, _ in ARMS}
    rings = json.load(open(os.path.join(ROOT, "results", "2026-12-16_ring_oscillators", "rings.json")))["rings"]
    ring8 = next(r["genome"] for r in rings if r["length"] == 8)
    by_board = {}
    for row in csv.DictReader(open(csv_path)):
        run = next(d for d in runs_of(prefix[row["arm"]]) if letters[d[-6:]] == row["board"])
        with open(os.path.join(run, "evaluations.jsonl")) as fh:
            for i, line in enumerate(fh):
                if i == int(row["evaluation"]):
                    e = json.loads(line)
                    break
        f0 = (e.get("metrics") or {}).get("f_mean_hz")
        assert abs(f0 - float(row["f_hz"])) < 1.0, (row, f0)  # the right evaluation
        name = f"{row['arm']}#{row['evaluation']}"
        cand = {"name": name, "genome": list(hex_genome(e["genome"])), "f0_hz": f0, "spread0": e["metrics"]["spread"],
                "arm": row["arm"], "tangle_bin": int(row["tangle_bin"])}  # fmt: skip
        by_board.setdefault(row["board"], []).append(cand)
    os.makedirs(out, exist_ok=True)
    for b, cs in by_board.items():
        cs.append({"name": "control: 8-node ring", "genome": ring8, "f0_hz": None, "spread0": None, "arm": "control"})
        json.dump({"circuits": cs}, open(os.path.join(out, f"candidates_{b}.json"), "w"))
        print(f"board {b}: {len(cs) - 1} candidates + control")


def measure(out, k, fabric="8x8"):
    """One process per board (iCEFARM clients must not share a process), all at once; ``fabric`` = "full" for
    circuits of the 22 × 30 fabric."""
    files = sorted(glob.glob(os.path.join(out, "candidates_*.json")))
    procs = []
    for f in files:
        b = os.path.basename(f)[len("candidates_") : -len(".json")]
        cmd = [sys.executable, os.path.join(HERE, "ring_oscillators.py"), "measure-one", out, "--boards", b,
               "--k", str(k), "--circuits", os.path.basename(f), "--fabric", fabric]  # fmt: skip
        procs.append(subprocess.Popen(cmd, cwd=ROOT))
    print("boards finished, exit codes", [p.wait() for p in procs])


def report(out):
    """Verdict per candidate; report.md, remeasure.csv, remeasure.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = []
    for f in sorted(glob.glob(os.path.join(out, "candidates_*.json"))):
        b = os.path.basename(f)[len("candidates_") : -len(".json")]
        meas = {}
        mf = os.path.join(out, f"measurements_{b}.jsonl")
        for line in open(mf) if os.path.exists(mf) else []:
            r = json.loads(line)
            meas.setdefault(r["name"], []).append(r["freqs_hz"])
        for c in json.load(open(f))["circuits"]:
            reps = meas.get(c["name"], [])
            means = [statistics.mean(x) if all(x) else 0.0 for x in reps]
            spreads = [max(x) / min(x) - 1 if all(x) else float("inf") for x in reps]
            live = [m for m in means if m > 0]
            med_f = statistics.median(live) if live else 0.0
            n_steady = sum(s < STEADY for s in spreads)
            ok_f = c["f0_hz"] is None or (med_f and abs(med_f / c["f0_hz"] - 1) < 0.10)
            rows.append({"board": b, "name": c["name"], "arm": c["arm"],
                         "f0_khz": round(c["f0_hz"] / 1e3, 2) if c["f0_hz"] else "",
                         "spread0_pct": round(100 * c["spread0"], 2) if c["spread0"] is not None else "",
                         "repeats": len(reps), "dead_repeats": sum(m == 0 for m in means),
                         "median_khz": round(med_f / 1e3, 2),
                         "median_spread_pct": round(100 * statistics.median(spreads), 2) if spreads else "",
                         "steady_repeats": n_steady,
                         "repeat_range_pct": round(100 * (max(live) / min(live) - 1), 1) if len(live) > 1 else "",
                         "confirmed": bool(reps) and n_steady >= 0.8 * len(reps) and bool(ok_f)})  # fmt: skip
    with open(os.path.join(out, "remeasure.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    cands = [r for r in rows if r["arm"] != "control"]
    conf = [r for r in cands if r["confirmed"]]
    lines = ["# Slow steady-looking circuits re-measured on their own boards", "",
             f"{len(cands)} candidates (steady once, below 300 kHz), each measured {cands[0]['repeats']}× again; "
             "confirmed = at least 8 of 10 repeats steady (spread < 3 %) and median frequency within 10 % of the "
             f"original. **Confirmed: {len(conf)} of {len(cands)}.**", "",
             "| Board | Candidates | Confirmed | Slowest confirmed | Control (8-node ring) |",
             "|---|---|---|---|---|"]  # fmt: skip
    for b in sorted({r["board"] for r in rows}):
        cb = [r for r in cands if r["board"] == b]
        cf = [r for r in cb if r["confirmed"]]
        ctl = next(r for r in rows if r["board"] == b and r["arm"] == "control")
        slow = min(cf, key=lambda r: r["median_khz"]) if cf else None
        lines.append(f"| {b} | {len(cb)} | {len(cf)} | "
                     f"{'—' if not slow else str(slow['median_khz']) + ' kHz (' + slow['name'] + ')'} | "
                     f"{ctl['median_khz'] / 1e3:.1f} MHz, {ctl['median_spread_pct']} %, "
                     f"{ctl['steady_repeats']}/{ctl['repeats']} steady |")  # fmt: skip
    lines += ["", "**Every candidate** (slowest first):", "",
              "| Board | Circuit | Original | Re-measured (median) | Steady repeats | Repeat-to-repeat range | "
              "Dead repeats | Confirmed |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for r in sorted(cands, key=lambda r: r["f0_khz"]):
        lines.append(f"| {r['board']} | {r['name']} | {r['f0_khz']} kHz, {r['spread0_pct']} % | {r['median_khz']} kHz, "
                     f"{r['median_spread_pct']} % | {r['steady_repeats']}/{r['repeats']} | {r['repeat_range_pct']} % | "
                     f"{r['dead_repeats']} | {'yes' if r['confirmed'] else 'no'} |")  # fmt: skip
    open(os.path.join(out, "report.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:12]))
    fig, ax = plt.subplots(figsize=(10, 5), dpi=150)
    for r in cands:
        x, y = r["median_khz"] or r["f0_khz"], max(float(r["median_spread_pct"] or 1000), 0.005)
        ax.plot([r["f0_khz"], x], [r["spread0_pct"], y], color="#C9CED6", lw=0.6, zorder=1)
        ax.scatter([x], [y], s=26, color="#1B9E77" if r["confirmed"] else "#EB6834", zorder=3)
        ax.scatter([r["f0_khz"]], [r["spread0_pct"]], s=10, color="#9AA3B2", zorder=2)
    ax.axhline(100 * STEADY, color="#5F6878", ls="--", lw=1)
    ax.text(11, 100 * STEADY * 1.15, "steady: spread < 3 %", fontsize=9, color="#5F6878")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("frequency (kHz)")
    ax.set_ylabel("window-to-window spread (%), median of the repeats")
    ax.set_title(f"Grey: the one original measurement → coloured: re-measured (green = confirmed, {len(conf)} of "
                 f"{len(cands)}; orange = not)", loc="left", fontsize=10)  # fmt: skip
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "remeasure.png"))


def main() -> int:
    """Build, measure or report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("build", "measure", "report"))
    ap.add_argument("out")
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--k", type=int, default=10)
    a = ap.parse_args()
    if a.what == "build":
        build(a.out, a.csv)
    elif a.what == "measure":
        measure(a.out, a.k)
    else:
        report(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
