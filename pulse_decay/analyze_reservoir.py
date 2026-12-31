#!/usr/bin/env python3
"""Analyse the reservoir probe: summary.md and reservoir.png (no board needed).

    .venv312/bin/python pulse_decay/analyze_reservoir.py <run folder> <results folder>

Why (WORKLOG item 26): turns ``runs.jsonl`` / ``inputs.json`` of ``reservoir.py`` into the answers to the plan's
questions. For every input density of the drive stage:

- **Repeatability:** per state (mix:polarity) and feature, the share of steps in which repeats of the same input
  disagree (0 = the response is a function of the input).
- **Echo state property:** two inputs that differ only in their first steps: the share of (state, feature) pairs that
  differ between the two responses, against the steps since the inputs became equal; it must fall to the
  repeat-to-repeat level, and how fast it does is the reservoir's forgetting time.
- **Readout:** a linear readout (ridge regression, plus a constant) on all features of all states. Trained on one
  repeat and the first 60 % of the common steps, tested on ANOTHER repeat and the last 40 % — so noise between
  repeats counts against it. Tasks: recall the input k steps back (memory curve: squared correlation r² per k;
  memory capacity = their sum), and two tasks no linear function of the present input can do: XOR of the last two
  inputs before the present one, and the parity of the last three. Baseline: the same readout given the true inputs
  of the present and the previous ``TAPS`` steps (a perfect linear memory, no nonlinearity)."""

from __future__ import annotations

import json
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from design3 import FEATURES  # noqa: E402
from reservoir import QUIET, impulse_summary  # noqa: E402

WASH, KMAX, TAPS, RIDGE = 60, 16, 8, 1e-2


def readout(xtr, ytr, xte) -> np.ndarray:
    """Ridge regression with a constant: fitted on (xtr, ytr), predictions for xte."""
    a = np.hstack([xtr, np.ones((len(xtr), 1))])
    w = np.linalg.solve(a.T @ a + RIDGE * np.eye(a.shape[1]), a.T @ ytr)
    return np.hstack([xte, np.ones((len(xte), 1))]) @ w


def r2(y, yhat) -> float:
    """Squared correlation (0 if either is constant)."""
    if np.std(y) == 0 or np.std(yhat) == 0:
        return 0.0
    return float(np.corrcoef(y, yhat)[0, 1] ** 2)


def tasks(u: np.ndarray) -> dict:
    """{task name: target per step} for input ``u`` (targets that need earlier steps are 0 at the very start)."""
    back = lambda k: np.concatenate([np.zeros(k, int), u[: len(u) - k]])  # noqa: E731
    t = {f"recall {k}": back(k) for k in range(KMAX + 1)}
    t["xor"] = back(1) ^ back(2)
    t["parity3"] = back(1) ^ back(2) ^ back(3)
    return t


def evaluate(xa: np.ndarray, xb: np.ndarray, u: np.ndarray) -> dict:
    """{task: (r² on the test part, share of test steps classified correctly)}: fit on ``xa``'s first 60 % (after
    ``WASH`` steps), test on ``xb``'s last 40 %."""
    n = len(u)
    cut = WASH + int(0.6 * (n - WASH))
    out = {}
    for name, y in tasks(u).items():
        yhat = readout(xa[WASH:cut], y[WASH:cut], xb[cut:])
        out[name] = (r2(y[cut:], yhat), float(np.mean((yhat > 0.5) == (y[cut:] > 0.5))))
    return out


def main() -> int:
    """Read the runs, write summary.md and reservoir.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    R = [json.loads(x) for x in open(os.path.join(src, "runs.jsonl"))]
    imp, drv = [r for r in R if r["stage"] == "impulse"], [r for r in R if r["stage"] == "drive"]
    L = [f"# Reservoir probe: summary (board {R[0]['board']}, variant {R[0]['variant']})", ""]
    fig, ax = plt.subplots(2, 2, figsize=(13, 8.6), dpi=150)
    col = {"died": "#2A78D6", "filled": "#EB6834", "running": "#1B9E77", "none": "#9AA3B2"}

    if imp:
        summ = impulse_summary(imp)
        tail = len(imp[0]["x"]) - QUIET
        L += ["## One pulse, then silence: how long is it remembered?", "",
              f"Memory = steps (1 step = 1 µs) from the pulse to the last step with an event; observed for {tail} "
              "steps; three repeats. d = died, f = filled the ring (steps until full), r = still running at the end.",
              "", "| Mix | High pulse | Low pulse |", "|---|---|---|"]  # fmt: skip
        cell = lambda v: " / ".join(f"{n}{f[0]}" for n, f in zip(*v))  # noqa: E731
        for m in sorted({k[0] for k in summ}):
            L.append(f"| {m} | {cell(summ[(m, 0)])} | {cell(summ[(m, 1)])} |")
        for (m, p), (lens, fates) in summ.items():
            fate = max(set(fates), key=fates.count)
            ax[0, 0].errorbar([m + (0.2 if p else -0.2)], [max(st.median(lens), 0.7)],
                              yerr=[[max(st.median(lens), 0.7) - max(min(lens), 0.7)],
                                    [max(lens) - st.median(lens)]], marker="s" if p else "o", ms=5,
                              color=col[fate], mfc="white" if p else col[fate], lw=1, capsize=2, ls="none")  # fmt: skip
        ax[0, 0].set_yscale("log")
        ax[0, 0].set_xlabel("mix (filled circle: high pulse, open square: low pulse)")
        ax[0, 0].set_title("Memory of one pulse (steps; blue died, orange filled the ring, green still running)",
                           loc="left", fontsize=10)  # fmt: skip

    inputs = json.load(open(os.path.join(src, "inputs.json"))) if drv else {}
    styles = ["-", "--", ":"]
    for di, tag in enumerate(sorted({r["input"].rsplit("-", 1)[0] for r in drv})):
        D = [r for r in drv if r["input"].startswith(tag + "-")]
        prefix = D[0]["prefix"]
        u = np.array([int(c) for c in inputs[tag + "-1"][prefix:]])
        states = sorted({(r["mix"], r["pol"]) for r in D})
        keys = [(m, p, f) for m, p in states for f in FEATURES]

        def mat(name, rep, keys=keys, D=D, prefix=prefix):
            """The state matrix (steps × features) of one repeat of one input, common part only."""
            x = {(r["mix"], r["pol"], r["feature"]): r["x"] for r in D if r["input"] == name and r["rep"] == rep}
            return np.array([[int(c) for c in x[k][prefix:]] for k in keys]).T

        r1 = sorted({r["rep"] for r in D if r["input"] == tag + "-1"})
        X1 = [mat(tag + "-1", r) for r in r1]
        X2 = mat(tag + "-2", 0)
        noise = np.mean([np.mean(a != b, axis=0) for i, a in enumerate(X1) for b in X1[i + 1 :]], axis=0)
        live = [i for i, k in enumerate(keys) if 0 < X1[0][:, i].mean() < 1]
        L += ["", f"## Input density {tag[1:]} ({len(u)} common steps, {len(states)} states × {len(FEATURES)} "
              f"features = {len(keys)}, of which {len(live)} change at all)", "",
              "### Repeatability: share of steps in which two repeats of the same input disagree", "",
              "| State (mix:polarity) | Events in | " + " | ".join(FEATURES) + " |",
              "|---|---|" + "---|" * len(FEATURES)]  # fmt: skip
        for si, (m, p) in enumerate(states):
            row = noise[si * len(FEATURES) : (si + 1) * len(FEATURES)]
            act = X1[0][:, si * len(FEATURES) + FEATURES.index("alive")].mean()
            L.append(f"| {m}:{p} | {act:.0%} of steps | " + " | ".join(f"{100 * x:.1f} %" for x in row) + " |")
        floor = float(np.mean(noise[live])) if live else 0.0
        diff = np.mean(X1[0][:, live] != X2[:, live], axis=1) if live else np.zeros(len(u))
        win = 10
        smooth = np.convolve(diff, np.ones(win) / win, mode="valid")
        settled = next((i for i, v in enumerate(smooth) if v <= floor * 1.5 + 0.005), None)
        L += ["", "### Echo state property", "",
              f"Two inputs with different first {prefix} steps, then identical: share of changing features that "
              f"differ, averaged over {win}-step windows: {smooth[0]:.1%} in the first window, {smooth[-1]:.1%} in "
              f"the last; repeat-to-repeat level {floor:.1%}. "
              + (f"Down to that level from step {settled}." if settled is not None else
                 "It never came down to that level: no echo state property at this setting.")]  # fmt: skip
        ax[0, 1].plot(np.arange(len(smooth))[:200], 100 * smooth[:200], styles[di % 3], color="#2A78D6", lw=1.8,
                      label=f"density {tag[1:]}: two inputs")  # fmt: skip
        ax[0, 1].axhline(100 * floor, color="#9AA3B2", lw=1, ls=styles[di % 3])

        res = evaluate(X1[0], X1[-1], u)
        base = evaluate(*(2 * [np.array([np.concatenate([np.zeros(k, int), u[:len(u) - k]])
                                        for k in range(TAPS + 1)]).T]), u)  # fmt: skip
        mc, mcb = (sum(r[f"recall {k}"][0] for k in range(KMAX + 1)) for r in (res, base))
        L += [
            "",
            "### Linear readout (trained on one repeat, tested on another and on later steps)",
            "",
            "| Task | Reservoir: r² | correct | Perfect linear memory of the inputs: r² | correct |",
            "|---|---|---|---|---|",
        ]
        for name in [f"recall {k}" for k in range(0, 9)] + ["xor", "parity3"]:
            L.append(f"| {name} | {res[name][0]:.2f} | {res[name][1]:.1%} | {base[name][0]:.2f} | "
                     f"{base[name][1]:.1%} |")  # fmt: skip
        L += ["", f"Memory capacity (sum of r² over recall 0–{KMAX}): reservoir {mc:.2f}, perfect linear memory of "
              f"{TAPS + 1} inputs {mcb:.2f}. Chance level for 'correct': {max(u.mean(), 1 - u.mean()):.1%} (recall), "
              "about 50–65 % (XOR, parity)."]  # fmt: skip
        ax[1, 0].plot(range(KMAX + 1), [res[f"recall {k}"][0] for k in range(KMAX + 1)], "o" + styles[di % 3],
                      color="#2A78D6", lw=1.8, ms=4, label=f"density {tag[1:]} (capacity {mc:.1f})")  # fmt: skip
        x0 = di * 3
        ax[1, 1].bar([x0, x0 + 1], [100 * res["xor"][1], 100 * res["parity3"][1]], color="#2A78D6", width=0.8)
        ax[1, 1].plot([x0, x0 + 1], [100 * base["xor"][1], 100 * base["parity3"][1]], "_", color="#14213D", ms=22,
                      mew=2)  # fmt: skip
        for xx, name in ((x0, "XOR"), (x0 + 1, "parity 3")):
            ax[1, 1].text(xx, 3, f"{name}\n{tag[1:]}", ha="center", va="bottom", color="white", fontsize=8)

    ax[0, 1].set_title("Forgetting a different past: features that differ between two inputs (%)\n"
                       "grey: the level between repeats of one input", loc="left", fontsize=10)  # fmt: skip
    ax[0, 1].set_xlabel("steps since the two inputs became identical")
    ax[1, 0].set_title("Memory curve: recalling the input k steps back (r², test repeat)", loc="left", fontsize=10)
    ax[1, 0].set_xlabel("k (steps back)")
    ax[1, 0].set_ylim(-0.03, 1.03)
    ax[1, 1].set_title("Nonlinear tasks: correct on test steps (%); line: linear memory of the inputs",
                       loc="left", fontsize=10)  # fmt: skip
    ax[1, 1].set_ylim(0, 100)
    ax[1, 1].set_xticks([])
    for a in (ax[0, 1], ax[1, 0]):
        if a.lines:
            a.legend(frameon=False, fontsize=9)
    for a in ax.flat:
        a.grid(axis="y", color="#E3E6EB", lw=0.8)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "reservoir.png"))
    open(os.path.join(out, "summary.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
