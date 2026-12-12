"""Cross-board study, part 1 (journal 24 section C; no hardware): summarise how the SAME evolved circuits behave on
all 9 boards — which oscillate on which board, the repeat difference on one board vs. the difference between boards
(Spearman rank correlations). Reads runs/cross/cross_*.json (written by tools/studies/proxy_study.py), prints the
tables used in the journal and writes runs/cross/genomes_summary.json. One-off analysis: hard-coded paths, run from the
repository root:  python tools/studies/cross_board_genomes.py"""
import glob
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # proxy_study (same folder)
from proxy_study import spearman

names = {
    "C47D0549D1C3DCA2": "A",
    "EFB54F1CAC02552B": "B",
    "0DD72323B12CBB01": "C",
    "776AD2A4E188A95A": "D",
    "34F650D6EEA51406": "E",
    "800CE6BD9F87C6F5": "F",
    "B6E59229BFBEB098": "G",
    "BD034A15C6F8EA5C": "H",
    "28D025075881B72E": "I",
}
E, D, R = {}, {}, {}
for f in glob.glob("runs/cross/cross_*.json"):
    b = names[f.split("cross_")[-1][:-5]]
    rows = json.load(open(f))
    n = max(r["i"] for r in rows) + 1
    e = np.array([[r["edges_per_ms"] for r in rows if r["i"] == i] for i in range(n)])
    E[b] = e.mean(1)
    D[b] = np.array([np.mean([r["duty"] for r in rows if r["i"] == i]) for i in range(n)])
    R[b] = np.median(np.abs(e[:, 0] - e[:, 1]) / np.maximum(e.mean(1), 1e-9) * 100)
B = sorted(E)
M = np.array([E[b] for b in B])  # boards x genomes
osc = M > 0
print(
    "genomes:",
    M.shape[1],
    "| oscillate on all 9 boards:",
    int(osc.all(0).sum()),
    "| on none:",
    int((~osc).all(0).sum()),
    "| on some:",
    int((osc.any(0) & ~osc.all(0)).sum()),
)
print("per board oscillating:", dict(zip(B, osc.sum(1).tolist())))
print("repeat difference (median %, same board):", {b: round(float(R[b]), 2) for b in B})
allb = osc.all(0)
ratio = M[:, allb] / M[B.index("I")][allb]
print(
    "frequency relative to board I (median over genomes that oscillate everywhere):",
    {b: round(float(np.median(ratio[i])), 2) for i, b in enumerate(B)},
)
print(
    "rank correlation of frequencies with board I:",
    {b: round(spearman(M[i][allb], M[B.index("I")][allb]), 3) for i, b in enumerate(B)},
)
cv = M[:, allb].std(0) / M[:, allb].mean(0)
print(
    "board-to-board CV of a genome's frequency: median %.1f %%, range %.1f-%.1f %%"
    % (100 * np.median(cv), 100 * cv.min(), 100 * cv.max())
)
print(
    "frequency range over genomes on board I: %.3g - %.3g MHz"
    % (M[B.index("I")][allb].min() / 1000, M[B.index("I")][allb].max() / 1000)
)
json.dump(
    {"boards": B, "edges_per_ms": M.tolist(), "duty": [D[b].tolist() for b in B]},
    open("runs/cross/genomes_summary.json", "w"),
)
