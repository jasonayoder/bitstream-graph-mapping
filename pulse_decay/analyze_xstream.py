#!/usr/bin/env python3
"""Analyse the streaming experiment of the XOR time-delay reservoirs: memory and nonlinear tasks on random input
sequences at 48 Mbit/s (no board needed).

    .venv312/bin/python pulse_decay/analyze_xstream.py <trials folder> <results folder> <name>

Why (WORKLOG item 26): Haynes et al. classify isolated words; a reservoir computer in the usual sense processes a
running input. ``xres.py stream`` plays random bit sequences (one bit per 20.8 ns) into the reservoirs and captures
their signals. This script asks, at every input position i, what a **linear readout** of the reservoir's last ``WIN``
samples (all captured signals) knows about the input's past:

- **Recall** of the bit k steps back (k = 0 … ``KMAX``): squared correlation r² and share correct; the sum of r² is
  the memory capacity.
- **Nonlinear tasks** that no linear function of the input bits can do: XOR of the bits 1 and 2 steps back, of the
  bits 3 and 4 steps back (both outside what the newest sample shows directly), parity of the bits 1–3 back.
- **Baseline:** the same readout given the true input bits i … i − ``KMAX`` (a perfect linear memory).
- **Repeatability:** for the sequences that were run five times, the share of samples in which repeats disagree,
  while the input is running and after it has stopped.

The readout is fitted on the first 60 % of the distinct sequences and tested on the other 40 %, which it has never
seen. Input bit i is on the node's sample i + ``LAG``. Writes ``<name>.md`` and ``<name>.png``."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rdesign  # noqa: E402
from frames4 import T_SAMPLE_NS  # noqa: E402

LAG, WIN, KMAX, RIDGE = 2, 3, 12, 1e-1
TASKS = ("xor 1,2", "xor 3,4", "parity 1-3", "parity 1-4", "parity 1-5")


def targets(u: np.ndarray) -> dict:
    """{task: target (sequences × positions)}; positions without enough past are masked out by the caller."""
    back = lambda k: np.roll(u, k, axis=1)  # noqa: E731
    t = {f"recall {k}": back(k) for k in range(KMAX + 1)}
    t["xor 1,2"] = back(1) ^ back(2)
    t["xor 3,4"] = back(3) ^ back(4)
    t["parity 1-3"] = back(1) ^ back(2) ^ back(3)
    t["parity 1-4"] = back(1) ^ back(2) ^ back(3) ^ back(4)
    t["parity 1-5"] = back(1) ^ back(2) ^ back(3) ^ back(4) ^ back(5)
    return t


def fit_test(ftr, ytr, fte, yte) -> tuple[float, float]:
    """Ridge readout with a constant, fitted on (ftr, ytr); returns (r², share correct) on the test rows."""
    a = np.hstack([ftr, np.ones((len(ftr), 1))])
    w = np.linalg.solve(a.T @ a + RIDGE * np.eye(a.shape[1]), a.T @ ytr)
    p = np.hstack([fte, np.ones((len(fte), 1))]) @ w
    r2 = 0.0 if p.std() == 0 or yte.std() == 0 else float(np.corrcoef(p, yte)[0, 1] ** 2)
    return r2, float(np.mean((p > 0.5) == (yte > 0.5)))


def main() -> int:
    """Read the trials, write <name>.md and <name>.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    src, out, name = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    R = [json.loads(x) for x in open(os.path.join(src, "trials.jsonl")) if '"stream"' in x]
    v = R[0]["variant"]
    res, s = rdesign.labels(v), rdesign.samples(v)
    sig = rdesign.signals(v)
    wb = rdesign.steps(v)
    first, reps = {}, {}
    for r in R:  # the first run of every sequence is the data; further runs measure repeatability
        if r["word"] in first:
            reps.setdefault(r["word"], {})[len(reps.get(r["word"], {}))] = r
        else:
            first[r["word"]] = r
    words = list(first)
    u = np.array([[int(c) for c in w] for w in words])
    X = np.array(
        [[[int(c) for c in first[w]["x"][j]] for j in range(len(sig))] for w in words]
    )  # seq × signal × sample
    pos = np.arange(KMAX + 1, wb)  # input positions with a complete past inside the sequence
    ntr = int(0.6 * len(words))
    tg = targets(u)

    def features(cols):
        """Readout input per (sequence, position): the last WIN samples of the chosen signals."""
        f = [X[:, cols, :][:, :, pos + LAG + 1 - d] for d in range(WIN)]  # each: seq × signals × positions
        return np.concatenate(f, axis=1).transpose(0, 2, 1)  # seq × positions × features

    def score(f):
        tr, te = f[:ntr].reshape(-1, f.shape[2]), f[ntr:].reshape(-1, f.shape[2])
        return {k: fit_test(tr, y[:ntr][:, pos].ravel(), te, y[ntr:][:, pos].ravel()) for k, y in tg.items()}

    sets = {c: [i for i, (rr, _, _) in enumerate(sig) if rr == r] for r, c in enumerate(res)}
    sets["all reservoirs"] = list(range(len(sig)))
    results = {k: score(features(cols)) for k, cols in sets.items()}
    base = np.stack([np.roll(u, k, axis=1)[:, pos] for k in range(KMAX + 1)], axis=2)
    results["true inputs (linear memory)"] = score(base)

    L = [f"# Streaming experiment, variant {v}, board {R[0]['board']}: {len(words):,} random sequences of {wb} bits at "
         f"{1000 / T_SAMPLE_NS:.0f} Mbit/s", "",
         f"Linear readout of the last {WIN} samples of the captured signals, fitted on {ntr:,} sequences, tested on "
         f"the other {len(words) - ntr:,} ({(len(words) - ntr) * len(pos):,} test points). Chance: 50 % correct.", "",
         "| Readout input | Memory capacity | " + " | ".join(f"recall {k}" for k in (0, 1, 2, 3, 4, 6, 8)) + " | "
         + " | ".join(TASKS) + " |", "|---|---|" + "---|" * (7 + len(TASKS))]  # fmt: skip
    for k, r in results.items():
        mc = sum(r[f"recall {i}"][0] for i in range(KMAX + 1))
        L.append(f"| {k} | {mc:.2f} | " + " | ".join(f"{r[f'recall {i}'][1]:.1%}" for i in (0, 1, 2, 3, 4, 6, 8))
                 + " | " + " | ".join(f"{r[t][1]:.1%}" for t in TASKS) + " |")  # fmt: skip
    L += ["", "(Recall and task columns: share of test points correct.)", "", "## Repeatability", "",
          f"{len(reps)} sequences were run five times. Share of samples in which a repeat differs from the first run:",
          "", "| Reservoir | while the input runs | first 0.3 µs after it | later |", "|---|---|---|---|"]  # fmt: skip
    nd = np.zeros((len(res), s))
    for w, rr in reps.items():
        a = np.array([[int(c) for c in first[w]["x"][j]] for j in range(len(sig))])
        for r2_ in rr.values():
            b = np.array([[int(c) for c in r2_["x"][j]] for j in range(len(sig))])
            for r in range(len(res)):
                cols = [i for i, (q, _, _) in enumerate(sig) if q == r]
                nd[r] += np.mean(a[cols] != b[cols], axis=0)
    nd /= max(1, sum(len(x) for x in reps.values()))
    end = wb + LAG
    for r, c in enumerate(res):
        L.append(f"| {c} | {nd[r, LAG:end].mean():.2%} | "
                 f"{nd[r, end:end + 15].mean():.2%} | {nd[r, end + 15:].mean():.2%} |")  # fmt: skip
    open(os.path.join(out, name + ".md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    col = ["#2A78D6", "#EB6834", "#1B9E77", "#8E5BD1", "#14213D", "#9AA3B2"]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), dpi=150)
    cap = lambda r: sum(r[f"recall {i}"][0] for i in range(KMAX + 1))  # noqa: E731
    if len(res) > 4:  # a network: the figure shows the three nodes with the most memory, all together, the baseline
        best = sorted(list(results)[: len(res)], key=lambda k: -cap(results[k]))[:3]
        results = {k: v for k, v in results.items() if k in best or k in list(results)[len(res) :]}
    for c, (k, r) in zip(col, results.items()):
        ax[0].plot(range(KMAX + 1), [r[f"recall {i}"][0] for i in range(KMAX + 1)], "o-", ms=3.5, lw=1.6, color=c,
                   label=k)  # fmt: skip
    ax[0].set_title("Memory curve: recalling the bit k steps back (r², unseen sequences)", loc="left", fontsize=10)
    ax[0].set_xlabel("k (steps of 20.8 ns back)")
    ax[0].legend(frameon=False, fontsize=8)
    wdt = 0.8 / len(results)
    for n, (c, r) in enumerate(zip(col, results.values())):
        ax[1].bar(np.arange(len(TASKS)) + n * wdt, [100 * r[t][1] for t in TASKS], width=wdt * 0.92, color=c)
    ax[1].axhline(50, color="#9AA3B2", lw=1, ls="--")
    ax[1].set_xticks(np.arange(len(TASKS)) + 0.4 - wdt / 2, TASKS)
    ax[1].set_ylim(40, 100)
    ax[1].set_title("Nonlinear tasks: correct on unseen sequences (%); colours as left", loc="left", fontsize=10)
    t = (np.arange(s) - 1) * T_SAMPLE_NS
    for c, r in zip(col, range(len(res))):
        ax[2].plot(t, 100 * nd[r], lw=1.6, color=c)
    ax[2].axvline((end - 1) * T_SAMPLE_NS, color="#9AA3B2", lw=1)
    ax[2].set_title("Repeats that differ from the first run (%); line: the input ends", loc="left", fontsize=10)
    ax[2].set_xlabel("ns after the first input bit")
    for a in ax:
        a.grid(axis="y", color="#E3E6EB", lw=0.8)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, name + ".png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
