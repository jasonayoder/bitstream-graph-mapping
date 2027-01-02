#!/usr/bin/env python3
"""Which recent input bits does a reservoir network hold plainly? (no board needed)

    .venv312/bin/python pulse_decay/analyze_taps.py <search folder> <network> [<network> …] [--out <file.md>]

Why (WORKLOG item 30): a linear readout of a network's present state can only use an input bit of k steps ago if
some node carries that bit **plainly** — as an (almost) exact copy, or its inverse. A node that XORs the bit onto
something else hides it from a linear readout. The hand-made equaliser network (``design5.equaliser_net``) is built
around chains of such plain copies; the searched Boolean networks (``design5.boolean_net``) have no node that simply
passes an input bit on — every input node XORs the bit onto a function of two other nodes — so a plain copy exists
only where that function happens to stay silent. This script shows how far a search got towards the plain solution.

For every input channel (for the equalisation task: channel 0 is the sample's most significant bit) and every
number of steps back k = 0 … 7 it finds, over all nodes, the largest share of samples in which the node equals that
bit (or its inverse), from the raw trials the search logged for the network (its first measurement, the first
``TRIALS`` of them). 1.00 = a plain copy exists; about 0.5 = nothing of the bit is visible in any single node.
Sample index of input step i on a node: i + 2 (the shell's lag, as in ``rdesign``).

Prints one table per network (Markdown); ``--out`` also writes them to a file."""

from __future__ import annotations

import glob
import json
import os
import sys

TRIALS, BACK, LAG, PLAIN = 150, 8, 2, 0.99


def taps(folder: str, name: str) -> tuple[list[list[float]], list[list[int]]]:
    """(best agreement, node that gives it) per [channel][steps back] for network ``name`` of the search in
    ``folder`` (its ``genomes.json`` and ``board_<letter>/<name>/<time>/trials.jsonl``)."""
    import numpy as np

    spec = json.load(open(os.path.join(folder, "genomes.json")))[name]
    b, steps = spec["B"], spec["L"]
    runs = sorted(glob.glob(os.path.join(folder, "board_*", name, "*", "trials.jsonl")))
    recs = [json.loads(x) for x in open(runs[0])][:TRIALS]
    u = np.array([[[r["word"][t * b + ch] == "1" for t in range(steps)] for ch in range(b)] for r in recs])
    x = np.array([[[c == "1" for c in s] for s in r["x"]] for r in recs])  # trials × nodes × samples
    best, who = [], []
    for ch in range(b):
        best.append([])
        who.append([])
        for k in range(BACK):
            n = min(steps, x.shape[2] - LAG - k)
            same = (x[:, :, LAG + k : LAG + k + n] == u[:, ch, None, :n]).mean(axis=(0, 2))
            same = np.maximum(same, 1 - same)  # an inverted copy serves a linear readout as well
            best[-1].append(float(same.max()))
            who[-1].append(int(same.argmax()))
    return best, who


def table(folder: str, name: str) -> str:
    """The Markdown table of one network, with the count of plain copies."""
    best, who = taps(folder, name)
    rows = [f"**{name}** — largest share of samples in which some node equals the input bit (or its inverse); in "
            "brackets the node.", "",
            "| Input channel | " + " | ".join(f"{k} back" for k in range(BACK)) + " |",
            "|---|" + "---|" * BACK]  # fmt: skip
    for ch, (bs, ws) in enumerate(zip(best, who)):
        rows.append(f"| {ch} | " + " | ".join(f"{a:.2f} ({w})" for a, w in zip(bs, ws)) + " |")
    plain = sum(a >= PLAIN for bs in best for a in bs)
    rows += ["", f"Plain copies (share of at least {PLAIN}): {plain} of {len(best) * BACK}."]
    return "\n".join(rows)


def main() -> int:
    """Print the tables of the named networks; optionally write them to a file."""
    args, out = sys.argv[1:], None
    if "--out" in args:
        out = args[args.index("--out") + 1]
        args = args[: args.index("--out")] + args[args.index("--out") + 2 :]
    text = "\n\n".join(table(args[0], n) for n in args[1:])
    print(text)
    if out:
        with open(out, "w") as f:
            f.write("# Which recent input bits do these networks hold plainly?\n\n" + text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
