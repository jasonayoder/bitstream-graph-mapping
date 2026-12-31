#!/usr/bin/env python3
"""Analyse the channel-equalisation benchmark: symbol error rates of the reservoir and of reference equalisers
(no board needed).

    .venv312/bin/python pulse_decay/analyze_xeq.py <results folder> <name> <trials folder> [<trials folder> ...]

Why (WORKLOG item 27): ``xres.py equal`` feeds the quantised output of a distorting, noisy channel (``channel.py``)
into the reservoir. Here a linear readout recovers the symbol sent two steps earlier from the reservoir's PRESENT
state (all captured signals at one sample — no window: the memory must be in the reservoir); it is fitted on 60 % of
the stretches and tested on the other 40 %; its output is rounded to the nearest of the four symbols. Symbol error
rate (SER) = share of wrong symbols. The same readout on other inputs gives the references:

- **no equaliser:** the channel output of the right step alone, real-valued;
- **linear equaliser, real input:** the last ``TAPS`` channel outputs, unquantised — what a classical linear
  equaliser can do;
- **linear equaliser, quantised input:** the same after the reservoir's quantisation (as numbers);
- **bits only:** the input bits of the last ``TAPS`` steps, no combinations of them (the reservoir's chains alone);
- **software bound:** an arbitrary function of each of the last ``TAPS`` quantised samples (one indicator per level),
  added up — exactly what the reservoir's XOR nodes are wired to offer, computed without hardware.

One trials folder per noise level. Writes ``<name>.md`` and ``<name>.png``."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import channel  # noqa: E402
import rdesign  # noqa: E402

TAPS, LAG, RIDGE = 8, 2, 1e-2
SYMBOLS = np.array([-3, -1, 1, 3])


def ser(ftr, ytr, fte, yte) -> float:
    """Symbol error rate of a ridge readout fitted on (ftr, ytr), on the test rows."""
    a = np.hstack([ftr, np.ones((len(ftr), 1))])
    w = np.linalg.solve(a.T @ a + RIDGE * np.eye(a.shape[1]), a.T @ ytr)
    p = np.hstack([fte, np.ones((len(fte), 1))]) @ w
    return float(np.mean(SYMBOLS[np.argmin(np.abs(p[:, None] - SYMBOLS[None, :]), axis=1)] != yte))


def analyse(src: str) -> tuple[float, str, int, dict]:
    """(noise level in dB, variant, test symbols, {method: SER})."""
    R = [json.loads(x) for x in open(os.path.join(src, "trials.jsonl")) if '"equal"' in x]
    v, bits = R[0]["variant"], rdesign.channels(R[0]["variant"])
    d = np.array([r["d"] for r in R])
    u = np.array([r["u"] for r in R])
    lev = np.vectorize(lambda x: channel.level(x, bits))(u)
    X = np.array([[[int(c) for c in sig] for sig in r["x"]] for r in R])  # stretch × signal × sample
    pos = np.arange(TAPS + 1, d.shape[1])
    y = d[:, pos - channel.DELAY]
    taps = lambda a: np.stack([a[:, pos - k] for k in range(TAPS)], axis=2)  # noqa: E731
    onehot = np.stack([(lev[:, pos - k] == q) for k in range(TAPS) for q in range(2**bits)], axis=2).astype(float)
    bit = np.stack([(lev[:, pos - k] >> b) & 1 for k in range(TAPS) for b in range(bits)], axis=2).astype(float)
    feats = {"no equaliser (the channel output of that step)": u[:, pos - channel.DELAY][:, :, None],
             f"linear equaliser, real input ({TAPS} taps)": taps(u),
             f"linear equaliser, input quantised to {bits} bits": taps(
                 (lev + 0.5) / 2**bits * 2 * channel.CLIP - channel.CLIP),
             "the input bits only (no combinations)": bit,
             "software bound (any function of each sample)": onehot,
             "RESERVOIR, present state": X[:, :, pos + LAG].transpose(0, 2, 1).astype(float)}  # fmt: skip
    ntr = int(0.6 * len(R))
    out = {k: ser(f[:ntr].reshape(-1, f.shape[2]), y[:ntr].ravel(), f[ntr:].reshape(-1, f.shape[2]), y[ntr:].ravel())
           for k, f in feats.items()}  # fmt: skip
    return R[0]["snr"], v, y[ntr:].size, out


def main() -> int:
    """Analyse every trials folder, write <name>.md and <name>.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out, name, folders = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    res = sorted(analyse(src) for src in folders)
    methods = list(res[0][3])
    L = [f"# Channel equalisation, variant {res[0][1]}: symbol error rates", "",
         f"Symbols −3, −1, 1, 3 through the distorting channel of `channel.py`; recover the symbol {channel.DELAY} "
         f"steps back. Fitted on 60 % of the stretches, tested on the rest ({res[0][2]:,} symbols per noise level; an "
         "error rate below about 1 in 10,000 cannot be told from zero).", "",
         "| Equaliser | " + " | ".join(f"{s:g} dB" for s, *_ in res) + " |", "|---|" + "---|" * len(res)]  # fmt: skip
    for m in methods:
        L.append(f"| {m} | " + " | ".join(f"{r[3][m]:.4f}" for r in res) + " |")
    open(os.path.join(out, name + ".md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    col = ["#9AA3B2", "#14213D", "#8E5BD1", "#EB6834", "#1B9E77", "#2A78D6"]
    fig, ax = plt.subplots(figsize=(8.4, 4.8), dpi=150)
    for c, m in zip(col, methods):
        ys = [max(r[3][m], 5e-5) for r in res]
        ax.semilogy([r[0] for r in res], ys, "o-", color=c, lw=2.4 if m.startswith("RES") else 1.5, ms=5, label=m)
    ax.set_xlabel("signal-to-noise ratio of the channel (dB)")
    ax.set_ylabel("symbol error rate (test stretches)")
    ax.set_title("Channel equalisation: symbol error rate", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    ax.grid(axis="y", color="#E3E6EB", lw=0.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, name + ".png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
