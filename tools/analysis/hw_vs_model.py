#!/usr/bin/env python3
"""Hardware score vs model score for every evaluation of a hardware run, re-simulated offline (no boards needed).

    python tools/analysis/hw_vs_model.py runs/2026-12-03_hw-seq10-fabric8-core \
        --out results/2026-12-03_hw_seq10_fabric8_core

Why: the claim "hardware equals the model wherever the model settles" should rest on every circuit a run tried, not on
a sample. The tool reads the run's ``config.yaml`` and ``evaluations.jsonl`` (genome + hardware fitness per
evaluation), rebuilds each generation's training stimulus, simulates every genome in bgm's cycle model
(``backends/sim.py``) and scores it with the same task. It writes ``hw_vs_model.json`` (one record per evaluation:
generation, hardware score, model score, whether the model settled) and ``hw_vs_model.png`` (two panels: circuits
whose model settles, and circuits with oscillating loops). Digital stream tasks only (not the analog tone tasks).
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import sys

import yaml

from bgm.backends.sim import SimBackend
from bgm.modes.base import get_mode
from bgm.recorder.run import hex_genome
from bgm.tasks import get_task


def compare(run_dir: str, settle_iters: int = 50, workers: int = 4) -> list[dict]:
    """Re-simulate every logged evaluation of ``run_dir``; one record per evaluation (hardware vs model score)."""
    cfg = yaml.safe_load(open(os.path.join(run_dir, "config.yaml")))
    mode = get_mode(cfg["mode"]["name"], **cfg["mode"]["params"])
    task = get_task(cfg["task"]["name"], **cfg["task"]["params"])
    sim = SimBackend(mode, workers=workers, settle_iters=settle_iters, clocked=cfg.get("clocked", True))
    by_gen = collections.defaultdict(list)
    for line in open(os.path.join(run_dir, "evaluations.jsonl")):
        r = json.loads(line)
        by_gen[r["generation"]].append(r)
    out = []
    try:
        for g, rows in sorted(by_gen.items()):
            stim = task.stimulus("train", cfg["seed"], g)  # the same stimulus the hardware saw in that generation
            evs = sim.evaluate([hex_genome(r["genome"]) for r in rows], stim)
            for r, e in zip(rows, evs):
                out.append(
                    {
                        "generation": g,
                        "i": r["i"],
                        "hw": r["fitness"],
                        "model": task.score_evaluation(stim, e).fitness,
                        "settles": bool(e.info["converged"]),
                    }
                )
    finally:
        sim.close()
    return out


def tally(recs: list[dict]) -> dict:
    """Counts: evaluations, settling ones and how many of those match exactly, oscillating ones and how many differ."""
    same = [r for r in recs if r["settles"]]
    osc = [r for r in recs if not r["settles"]]
    eq = lambda r: abs(r["hw"] - r["model"]) < 1e-9  # noqa: E731
    return {
        "evaluations": len(recs),
        "settles": len(same),
        "settles_equal": sum(map(eq, same)),
        "oscillates": len(osc),
        "oscillates_differ": sum(not eq(r) for r in osc),
    }


def plot(recs: list[dict], path: str) -> None:
    """Two scatter panels (model score on x, hardware score on y); dot area = number of evaluations at that point."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = tally(recs)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), dpi=150, sharey=True)
    panels = [
        (True, "#2A78D6", f"Model settles: {t['settles_equal']:,} of {t['settles']:,} score exactly the same"),
        (False, "#EB6834", f"Oscillating loop: {t['oscillates_differ']} of {t['oscillates']} differ"),
    ]
    for ax, (settles, color, title) in zip(axes, panels):
        pts = collections.Counter((round(r["model"], 2), round(r["hw"], 2)) for r in recs if r["settles"] == settles)
        xs, ys = zip(*pts) if pts else ((), ())
        ax.plot([0.3, 1.0], [0.3, 1.0], color="#B9B6AE", lw=1, zorder=0)
        ax.scatter(xs, ys, s=[8 + 3 * c**0.5 * 4 for c in pts.values()], color=color, alpha=0.6, lw=0)
        if settles:  # point at the exceptions: settled circuits whose hardware score differs
            for r in recs:
                if r["settles"] and abs(r["hw"] - r["model"]) > 1e-9:
                    ax.annotate(
                        f"exception (generation {r['generation']}, evaluated once)",
                        xy=(r["model"], r["hw"]),
                        xytext=(0.52, 0.36),
                        fontsize=8,
                        arrowprops={"arrowstyle": "-|>", "color": "#555"},
                    )
        ax.set_xlim(0.3, 1.0)
        ax.set_ylim(0.3, 1.0)
        ax.set_aspect("equal")
        ax.set_xlabel("model score (balanced accuracy)", fontsize=9)
        ax.set_title(title, fontsize=9.5, loc="left")
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("hardware score (board C)", fontsize=9)
    fig.text(
        0.01,
        0.01,
        f"All {t['evaluations']:,} hardware evaluations of one run, re-simulated offline. Dot area = "
        "number of evaluations; grey line = equal scores.",
        fontsize=8,
        color="#555",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path)


def main() -> int:
    """Compare, print the tally, write JSON and the figure."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--out", required=True, help="folder for hw_vs_model.json and hw_vs_model.png")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    recs = compare(a.run_dir, workers=a.workers)
    t = tally(recs)
    print(json.dumps(t))
    with open(os.path.join(a.out, "hw_vs_model.json"), "w") as f:
        json.dump({"run": a.run_dir, "tally": t, "records": recs}, f)
    plot(recs, os.path.join(a.out, "hw_vs_model.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
