#!/usr/bin/env python3
"""Summarise an evolution run: per-mode fitness per generation (table + PNG), best individuals.

    .venv312/bin/python tone/evolve_report.py r1
Writes build/evolve/<run>/report.md and fitness.png.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
run = sys.argv[1]
d = os.path.join(ROOT, "build", "evolve", run)
rows = [json.loads(l) for l in open(os.path.join(d, "gens.jsonl"))]
modes = sorted({r["mode"] for r in rows})
md = [f"# Evolution run {run}", "", f"{len(rows)} generations logged.", ""]
fig, ax = plt.subplots(figsize=(9, 4.8))
colors = {"clocked": "#2b6cb0", "clockless": "#dd6b20"}
for m in modes:
    rs = [r for r in rows if r["mode"] == m]
    gens = [r["gen"] for r in rs]
    best = [max(r["fitness"]) for r in rs]
    med = [sorted(r["fitness"])[len(r["fitness"]) // 2] for r in rs]
    mean = [sum(r["fitness"]) / len(r["fitness"]) for r in rs]
    ax.plot(gens, best, color=colors.get(m), lw=2, label=f"{m} best")
    ax.plot(gens, mean, color=colors.get(m), lw=1, ls="--", label=f"{m} mean")
    md += [f"## {m}", "", "| gen | best | median | mean | nonzero (>0.001) | sequence |", "|---|---|---|---|---|---|"]
    for r, b, me, mn in zip(rs, best, med, mean):
        nz = sum(f > 0.001 for f in r["fitness"])
        md.append(f"| {r['gen']} | {b:.4f} | {me:.4f} | {mn:.4f} | {nz} | {r['seq']} |")
    top = max(rs, key=lambda r: max(r["fitness"]))
    bi = top["best"]
    md += ["", f"Best ever: gen {top['gen']}, fitness {max(top['fitness']):.4f}; segments "
           f"(tone, dur_us, high_us, edges): {[s[:4] for s in top['segments'][bi]]}", ""]
ax.set_xlabel("generation (per mode)")
ax.set_ylabel("Thompson fitness")
ax.grid(alpha=.3)
ax.legend()
ax.set_title(f"run {run}: Thompson-cell 10x10, pop {len(rows[0]['fitness'])}")
fig.savefig(os.path.join(d, "fitness.png"), dpi=130, bbox_inches="tight")
open(os.path.join(d, "report.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md[:12]))
