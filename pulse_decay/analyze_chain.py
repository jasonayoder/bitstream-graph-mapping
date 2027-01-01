#!/usr/bin/env python3
"""Calibration of the configurable reservoir bitstream (``design6.py``) from its chain trials (no board needed).

    .venv312/bin/python pulse_decay/analyze_chain.py <run folder> [<results folder> <name>]
    .venv312/bin/python pulse_decay/analyze_chain.py --figure <picture.png> <label>=<run folder> <label>=<run folder>

Why (WORKLOG item 29): ``xres.py chain`` configures the bitstream as one chain — node 0 passes the input on, every
other node copies the node before it — and plays random input sequences. If one hop took exactly one sample and
pulses kept their width, node i would show the input i samples after node 0, bit for bit. On the chip neither has
to hold: a hop is eight lookup tables plus the wire between two nodes, and a lookup table passes rising and falling
edges at slightly different speeds (journal 37: that is what makes a circulating pulse shrink or grow). This script
measures both, per node:

- **rise lag / fall lag**: the number of samples after which a 0 → 1 step of the input shows at the node, and the
  same for a 1 → 0 step. They are found by trying every pair (rise lag a, fall lag b) and keeping the one whose
  prediction agrees best with the samples. Equal lags: an exact delayed copy. Fall lag larger: every pulse comes out
  longer (the node shows the OR of the input at the lags a … b). Fall lag smaller: every pulse comes out shorter,
  and pulses of a − b input bits or fewer vanish (the AND of the input at the lags b … a).
- **overlap**: of the samples at which the node or this prediction is 1, the share at which both are (1.000 = the
  node is exactly that; a plain share of agreeing samples would flatter a node that is almost always 0).
- **ones**: the node's number of samples at 1, relative to the input's ones (100 % = nothing lost; a signal that
  thins out from node to node shows here, whatever the lags say). Only the input steps that the node's captured
  samples can still show are counted: a node far down the chain sees the input so late that its end falls outside
  the capture.

Two cautions for reading the lags. They are whole samples (20.8 ns), and a hop takes about one sample: the edges
of most nodes arrive close to the moment the capture register looks, so "one sample longer / shorter" at a single
node can be the capture's view of an exact copy (pattern ``inputs`` shows which capture paths are that close). And
what a node shows cannot be better than what feeds it: a node with an exact copy proves that every node before it
in the chain still carried one.

From the nodes that follow the input (overlap of at least ``GOOD``) a straight line is fitted, rise lag against
node number: its slope is the time of one hop, good to about a nanosecond over twenty nodes.

Prints the table; with a results folder also writes ``<name>.md``. ``--figure``: one picture of two chain runs
(two bitstreams) — per node, how much of the input's ones is still there."""

from __future__ import annotations

import json
import os
import sys

T_SAMPLE_NS = 1000 / 48
WINDOW = 12  # largest difference between rise and fall lag that is tried
GOOD = 0.8  # overlap from which a node counts as following the input


def fit(recs: list[dict]) -> list[dict]:
    """Per node: {"rise", "fall", "overlap", "ones"} (see the module text; ``ones`` relative to the input's).
    ``recs``: the records of ``xres.py chain`` (``word`` = the input steps, ``x`` = per node its samples)."""
    import numpy as np

    u = np.array([[c == "1" for c in r["word"]] for r in recs])
    x = np.array([[[c == "1" for c in s] for s in r["x"]] for r in recs])  # trials × nodes × samples
    n_s, steps = x.shape[2], u.shape[1]
    pad = np.zeros((len(recs), 3 * n_s), bool)  # the input is 0 before and after the sequence
    pad[:, n_s : n_s + steps] = u
    shifted = [pad[:, n_s - lag : 2 * n_s - lag] for lag in range(n_s)]  # the input `lag` samples earlier
    out = []
    for j in range(x.shape[1]):
        best = (-1.0, 0, 0, 0)
        for a in range(n_s):
            for b in range(max(0, a - WINDOW), min(n_s - 1, a + WINDOW) + 1):
                pred = shifted[min(a, b)]
                for lag in range(min(a, b) + 1, max(a, b) + 1):
                    pred = pred | shifted[lag] if b > a else pred & shifted[lag]
                either = int((pred | x[:, j]).sum())
                overlap = int((pred & x[:, j]).sum()) / either if either else 0.0
                best = max(best, (overlap, -abs(a - b), a, b))  # equal overlap: the simpler description wins
        seen = u[:, : n_s - best[2]] if best[0] >= 0.5 else u  # the input steps that the captured samples can show
        out.append({"rise": best[2], "fall": best[3], "overlap": best[0], "ones": float(x[:, j].sum() / seen.sum())})
    return out


def hop(nodes: list[dict]) -> tuple[int, float] | None:
    """(number of nodes used, samples per hop): the slope of a straight line through the rise lags of the nodes
    that follow the input, against the node number; None with fewer than three such nodes or without a slope (the
    patterns without a chain)."""
    import numpy as np

    good = [(i, n["rise"]) for i, n in enumerate(nodes) if n["overlap"] >= GOOD]
    if len(good) < 3:
        return None
    i, r = (np.array(c, float) for c in zip(*good))
    return len(good), float(np.polyfit(i, r, 1)[0])


def report(recs: list[dict]) -> str:
    """The calibration as text (Markdown): the table per node, then what it adds up to."""
    nodes = fit(recs)
    pattern = recs[0].get("pattern", "chain")
    L = [f"{len(recs)} trials, variant {recs[0]['variant']}, pattern `{pattern}`, board {recs[0]['board']}.", "",
         "| Node | Rise lag (samples) | Fall lag | Pulses come out | Overlap | Ones (input = 100 %) |",
         "|---|---|---|---|---|---|"]  # fmt: skip
    for i, n in enumerate(nodes):
        d = n["fall"] - n["rise"]
        if n["overlap"] < 0.5:  # no pair of lags describes the node: the lags would mean nothing
            L.append(f"| {i} | – | – | not the input | {n['overlap']:.3f} | {n['ones']:.0%} |")
            continue
        how = f"{abs(d)} sample{'s' if abs(d) > 1 else ''} {'longer' if d > 0 else 'shorter'}" if d else "unchanged"
        L.append(f"| {i} | {n['rise']} | {n['fall']} | {how} | {n['overlap']:.3f} | {n['ones']:.0%} |")
    exact = [i for i, n in enumerate(nodes) if n["rise"] == n["fall"] and n["overlap"] >= 0.99]
    half = [i for i, n in enumerate(nodes) if n["ones"] >= 0.5]
    L += ["", f"- Exact delayed copies of the input (equal lags, overlap of at least 0.99): {len(exact)} of "
              f"{len(nodes)} nodes" + (f" ({', '.join(map(str, exact))})." if exact else "."),
          f"- Nodes that still have at least half of the input's ones: {len(half)} of {len(nodes)}"
          + (f"; the last of them is node {half[-1]}." if half else ".")]  # fmt: skip
    h = hop(nodes)
    if pattern == "chain" and h:
        L.append(f"- One hop takes {h[1]:.2f} samples ({h[1] * T_SAMPLE_NS:.1f} ns): the slope of the rise lags over "
                 f"the {h[0]} nodes that follow the input (overlap of at least {GOOD}).")  # fmt: skip
    return "\n".join(L)


def figure(path: str, runs: dict[str, list[dict]]) -> None:
    """The picture for comparing chain runs: the share of the input's ones that each node of the chain still shows,
    one line per run (``runs``: label -> its records). Why this number: it falls when pulses get shorter or
    vanish, whatever the capture makes of single edges."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colours = ("#2A78D6", "#EB6834")  # checked with the palette validator (colour-blind separation, contrast)
    fig, ax = plt.subplots(figsize=(9.5, 4.6), dpi=150)
    for (label, recs), col, mk in zip(runs.items(), colours, ("o", "s")):
        ones = [100 * n["ones"] for n in fit(recs)]
        ax.plot(range(len(ones)), ones, "-", lw=2, marker=mk, ms=5.5, color=col, mec="white", mew=1, label=label)
        ax.annotate(f"{ones[-1]:.0f} %", (len(ones) - 1, ones[-1]), xytext=(7, 0), textcoords="offset points",
                    va="center", fontsize=9, color="#14213D")  # fmt: skip
    ax.axhline(100, color="#14213D", lw=1, ls="--")
    ax.text(len(ones) - 1, 104, "the input itself", fontsize=8.5, color="#14213D", ha="right")
    ax.set_xlabel("node along the chain (node 0 passes the input on, every other node copies the node before it)")
    ax.set_ylabel("ones still there (input = 100 %)")
    ax.set_title("A signal copied from node to node in the configurable reservoir bitstream, on the chip",
                 loc="left", fontsize=10)  # fmt: skip
    ax.set_xticks(range(0, len(ones), 2))
    ax.set_ylim(0, max(190, ax.get_ylim()[1] + 30))  # room for the legend above the lines
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    ax.grid(axis="y", color="#E3E6EB", lw=0.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)


def load(folder: str) -> list[dict]:
    """The chain records of a run folder."""
    recs = [json.loads(x) for x in open(os.path.join(folder, "trials.jsonl"))]
    return [r for r in recs if r["stage"] == "chain"]


def main() -> int:
    """Read the chain trials of a run folder, print the calibration, optionally write it to a results folder; or
    draw the comparison picture."""
    if sys.argv[1] == "--figure":
        figure(sys.argv[2], {a.split("=", 1)[0]: load(a.split("=", 1)[1]) for a in sys.argv[3:]})
        return 0
    recs = load(sys.argv[1])
    text = report(recs)
    print(text)
    if len(sys.argv) > 3:
        os.makedirs(sys.argv[2], exist_ok=True)
        with open(os.path.join(sys.argv[2], sys.argv[3] + ".md"), "w") as f:
            f.write(f"# Chain calibration of the configurable reservoir bitstream: {sys.argv[3]}\n\n{text}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
