#!/usr/bin/env python3
"""Kernel quality and generalisation rank of a reservoir, the figure of merit of Haynes et al. 2015 (no board needed).

    .venv312/bin/python pulse_decay/analyze_xkernel.py <results folder> <name> <trials folder> [<trials folder> ...]

Why (WORKLOG item 27): the paper scores a reservoir with two ranks (after Legenstein & Maass 2007). Take M input
sequences and the reservoir's state after each, as an M-row matrix. **Kernel quality** K = rank / M for inputs that
differ where it matters (here: in their last 32 bits): 1 means every input got its own, linearly independent state.
**Generalisation** G = rank / M for inputs that differ only in their distant past (here: in their first 32 bits, the
last 32 being the same): 1 / M means the past is forgotten completely. Good reservoirs have K high and G low; the
paper's score is their difference Δ = K − G.

The state: all captured signals at the last ``WIN`` samples of the input. Every sequence was run three times and each
bit is the majority of the three, so that single noise flips do not count as rank. Besides the plain rank the script
gives the **effective rank** (singular values above ``TOL`` of the largest) — two states that differ in a few bits
out of a hundred are different to the plain rank and nearly the same to a readout. Writes ``<name>.md``."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rdesign  # noqa: E402

WIN, TOL, LAG = 3, 0.1, 2


def ranks(src: str) -> tuple[str, int, list]:
    """(variant, M, per draw [(K plain, K effective, G plain, G effective)])."""
    R = [json.loads(x) for x in open(os.path.join(src, "trials.jsonl")) if '"kernel"' in x]
    v = R[0]["variant"]
    last = rdesign.steps(v) + LAG - 1  # the sample that shows the last input bit
    out, m = [], 0
    for draw in sorted({r["draw"] for r in R}):
        row = []
        for kind in ("kernel", "general"):
            rs = [r for r in R if r["draw"] == draw and r["kind"] == kind]
            m = len({r["m"] for r in rs})
            states = []
            for i in range(m):
                reps = np.array([[[int(x[s]) for s in range(last - WIN + 1, last + 1)] for x in r["x"]]
                                 for r in rs if r["m"] == i])  # fmt: skip
                states.append((reps.mean(0) > 0.5).astype(float).ravel())
            a = np.array(states)
            sv = np.linalg.svd(a - a.mean(0), compute_uv=False)
            row += [np.linalg.matrix_rank(a) / m, (float(np.sum(sv > TOL * sv[0])) + 1) / m if sv[0] > 0 else 1 / m]
        out.append(tuple(row))
    return v, m, out


def main() -> int:
    """Analyse every trials folder, write <name>.md."""
    out, name, folders = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    L = ["# Kernel quality and generalisation (after Haynes et al. 2015)", "",
         f"State = all captured signals at the last {WIN} samples of a 64-bit input, majority of three runs. K: M "
         "sequences that differ in their last 32 bits; G: M sequences that differ only in their first 32 bits. "
         f"Rank / M, mean over the draws (range); effective = singular values above {TOL:g} of the largest.", "",
         "| Variant | Signals × samples | M | K plain | G plain | Δ plain | K effective | G effective | Δ effective |",
         "|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for src in folders:
        v, m, rows = ranks(src)
        a = np.array(rows)
        cell = [f"{a[:, c].mean():.2f} ({a[:, c].min():.2f}–{a[:, c].max():.2f})" for c in range(4)]
        L.append(
            f"| {v} | {len(rdesign.signals(v))} × {WIN} | {m} | {cell[0]} | {cell[2]} | "
            f"{(a[:, 0] - a[:, 2]).mean():+.2f} | {cell[1]} | {cell[3]} | {(a[:, 1] - a[:, 3]).mean():+.2f} |"
        )
    open(os.path.join(out, name + ".md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
