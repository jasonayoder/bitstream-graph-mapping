#!/usr/bin/env python3
"""Analyse a search over reservoir wirings (``evolve_res.py``): search.md and search.png (no board needed).

    .venv312/bin/python pulse_decay/analyze_evolve.py <search folder> <results folder> [name]

Why (WORKLOG item 28): shows whether mutation and selection found better reservoirs than random wiring. From
``log.jsonl`` and ``genomes.json``: every measurement's score (strict processing capacity) in the order of
measurement, the best network so far (by the mean of its measurements), the random start networks as the baseline;
the best network's line of descent; and how the final parents differ from the random start in what they are made
of — functions, input nodes (and how many of them only pass their input bit on, possible with ``--pass-nodes``),
how many nodes sit in feedback loops (a copy function counts only the source it copies). If
``<search folder>/confirm/confirm.json`` exists (repeat measurements of rebuilt networks), it is tabulated too, as
is ``confirm/measure.jsonl`` (``measure_res.py``). For a search with ``--qd`` the map of cells is added
(``<name>_map.png`` and two
tables: the highest cells, and what the networks in them are made of). Output files: ``<name>.md`` and
``<name>.png`` (default name: ``search``)."""

from __future__ import annotations

import collections
import json
import os
import sys

import numpy as np

MU = 4


def in_loops(nodes: list) -> int:
    """How many nodes lie on a feedback loop (edges: a node's effective sources -> the node)."""
    eff = {i: [lk[0] for k, lk in enumerate(x["links"]) if (x["fn"], k) not in (("a", 1), ("b", 0))]
           for i, x in enumerate(nodes)}  # fmt: skip
    reach = {i: set(s) for i, s in eff.items()}  # sources of sources, to a fixed point
    changed = True
    while changed:
        changed = False
        for i in reach:
            new = set().union(*(reach[s] for s in reach[i])) - reach[i]
            if new:
                reach[i] |= new
                changed = True
    return sum(i in reach[i] for i in reach)


def main() -> int:
    """Read the log, write search.md and search.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    src, out = sys.argv[1], sys.argv[2]
    name = sys.argv[3] if len(sys.argv) > 3 else "search"
    os.makedirs(out, exist_ok=True)
    L = [json.loads(x) for x in open(os.path.join(src, "log.jsonl"))]
    G = json.load(open(os.path.join(src, "genomes.json")))
    start = sorted({r["name"] for r in L if r["parent"] is None})
    sc, run, ys = collections.defaultdict(list), [], []
    for r in L:
        if "score" not in r:  # the first search's log has no score field: its score was the strict capacity
            r["score"] = sum(r["strict"])
        sc[r["name"]].append(r["score"])
        ys.append(r["score"])
        run.append(max(np.mean(v) for v in sc.values()))
    mean = {n: float(np.mean(v)) for n, v in sc.items()}
    parents = sorted(mean, key=mean.get, reverse=True)[:MU]
    rand = [mean[n] for n in start]
    hours = (L[-1]["time"] - L[0]["time"]) / 3600
    cfg_path = os.path.join(src, "config.json")
    cfg = json.load(open(cfg_path)) if os.path.exists(cfg_path) else {}
    what = {
        "strict": "strict processing capacity",
        "windowed": "windowed processing capacity",
        "nonlinear": "strict processing capacity of orders 2 to 4",
        "parity3": "r² of the parity of the bits 1, 2, 3 steps back",
        "ser": "−log10 of the symbol error rate",
    }[cfg.get("score", "strict")]
    equal = "ser" in L[0]
    n_nodes = len(G[parents[0]]["nodes"])
    by = lambda n, key: np.mean([r[key] for r in L if r["name"] == n], axis=0)  # noqa: E731
    T = ["# Search over reservoir wirings: summary", "",
         f"{len(L)} measurements of {len(sc)} networks of {n_nodes} nodes in {hours:.1f} hours"
         + (f", boards {cfg['boards']} (score: the {cfg['across']} over the boards)" if cfg.get("boards") else "")
         + f". Score: {what}"
         + ("" if equal else f" (a strict capacity is at most {n_nodes}, the number of signals)") + ".", "",
         f"- Random start ({len(rand)} networks): lowest {min(rand):.2f}, median {np.median(rand):.2f}, highest "
         f"{max(rand):.2f}.",
         "- Best so far (mean of a network's measurements) after "
         + ", ".join(f"{k}: {run[k - 1]:.1f}" for k in (25, 50, 100, 200, 400) if k <= len(run))
         + f", at the end: {run[-1]:.2f}.",
         f"- Mutated networks scoring above the best random one: {np.mean(np.array(ys[len(start):]) > max(rand)):.0%}.",
         ""]  # fmt: skip
    if equal:  # the same in error rates (score 1 = 10 %, 2 = 1 %), next to the yardsticks measured on the same data
        rate = lambda score: f"{100 * 10**-score:.1f} %"  # noqa: E731
        yard = {k: float(np.mean([r[k] for r in L])) for k in ("ser_bits", "ser_linear", "ser_bound")}
        T[-1:] = [f"- As symbol error rates: random start {rate(max(rand))} to {rate(min(rand))}; best so far after "
                  + ", ".join(f"{k}: {rate(run[k - 1])}" for k in (25, 50, 100, 200, 400, 800) if k <= len(run))
                  + f", at the end: {rate(run[-1])}.",
                  f"- Yardsticks on the same input stretches (means over all measurements): the input bits of the "
                  f"last steps alone {100 * yard['ser_bits']:.2f} %, a linear equaliser on the unquantised signal "
                  f"{100 * yard['ser_linear']:.2f} %, the software bound {100 * yard['ser_bound']:.2f} %.",
                  ""]  # fmt: skip
        T += ["| Final parent | Measurements | Score (mean; range) | Symbol error rate | Input bits alone | "
              "Software bound | Linear equaliser, real input |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    else:
        T += ["| Final parent | Measurements | Score (mean; range) | Strict capacity by order 1 / 2 / 3 / 4 | "
              "Windowed | Repeats differ |", "|---|---|---|---|---|---|"]  # fmt: skip
    for n in parents:
        rng = f"{mean[n]:.2f} ({min(sc[n]):.2f}–{max(sc[n]):.2f})"
        if equal:
            cells = " | ".join(f"{by(n, k):.4f}" for k in ("ser", "ser_bits", "ser_bound", "ser_linear"))
            T.append(f"| {n} | {len(sc[n])} | {rng} | {cells} |")
            continue
        o = by(n, "strict")
        T.append(f"| {n} | {len(sc[n])} | {rng} | "
                 + " / ".join(f"{x:.1f}" for x in o) + f" | {by(n, 'windowed').sum():.1f} | "
                 f"{100 * np.mean([r['differ'] for r in L if r['name'] == n]):.2f} % |")  # fmt: skip
    chain, x = [], parents[0]
    par = {r["name"]: (r["parent"], r["mutations"]) for r in L}
    while x:
        chain.append(x)
        x = par[x][0]
    kinds = collections.Counter(m.split()[2] for c in chain[:-1] for m in par[c][1])
    head = ("| | Input nodes | of these plain (only pass the input bit on) | Copy functions | AND / OR types | XOR | "
            f"Nodes in feedback loops | Two-bit delays (of {2 * n_nodes}) |")  # fmt: skip
    T += ["", f"## Line of descent of {parents[0]}", "",
          f"{len(chain) - 1} steps from the random network {chain[-1]} ({mean[chain[-1]]:.2f}): "
          + " → ".join(f"{mean[c]:.1f}" for c in chain[::-1]) + ".",
          "Mutations on the way: " + ", ".join(f"{v} × {k}" for k, v in kinds.most_common()) + ".", "",
          "## What the networks are made of", "", head, "|---|---|---|---|---|---|---|---|"]  # fmt: skip

    def made(names):
        """The table row for these networks: what they are made of, as means over the networks."""
        rows = []
        for n in names:
            nd = G[n]["nodes"]
            f = collections.Counter(q.get("fn") for q in nd)  # a plain input node has no function
            rows.append([sum(q["in"] is not None for q in nd), f[None], f["a"] + f["b"],
                         f["and"] + f["or"] + f["a&~b"] + f["~a&b"], f["xor"], in_loops(nd),
                         sum(lk[1] == 7 for q in nd for lk in q["links"])])  # fmt: skip
        return " | ".join(f"{a:.1f}" for a in np.mean(rows, axis=0))

    T += [
        f"| random start (mean of {len(start)}) | {made(start)} |",
        f"| final parents (mean of {MU}) | {made(parents)} |",
    ]
    mpath = os.path.join(src, "confirm", "measure.jsonl")
    if os.path.exists(mpath):  # repeat measurements made with measure_res.py
        M = [json.loads(x) for x in open(mpath)]
        T += ["", "## Repeat measurements of rebuilt networks (fresh sequences, `measure_res.py`)", "",
              "| Network | Kind | Board | Measurements | Symbol error rate: mean (range) | Input bits alone | "
              "Software bound | Linear equaliser, real input |" if equal else
              "| Network | Kind | Board | Measurements | Strict capacity: mean (range) | Windowed | Repeats differ |",
              "|---|---|---|---|---|---|---|" + ("---|" if equal else "")]  # fmt: skip
        for n, b in sorted({(m["name"], m["board"]) for m in M}):
            ms = [m for m in M if (m["name"], m["board"]) == (n, b)]
            if equal:
                v = [m["ser"] for m in ms]
                T.append(f"| {n} | {'random start' if n in start else 'final parent' if n in parents else 'other'} | "
                         f"{b} | {len(v)} | {np.mean(v):.4f} ({min(v):.4f}–{max(v):.4f}) | "
                         + " | ".join(f"{np.mean([m[k] for m in ms]):.4f}"
                                      for k in ("ser_bits", "ser_bound", "ser_linear")) + " |")  # fmt: skip
                continue
            v = [sum(m["strict"]) for m in ms]
            T.append(f"| {n} | {'random start' if n in start else 'final parent' if n in parents else 'other'} | {b} "
                     f"| {len(v)} | {np.mean(v):.2f} ({min(v):.2f}–{max(v):.2f}) | "
                     f"{np.mean([sum(m['windowed']) for m in ms]):.1f} | "
                     f"{100 * np.mean([m['differ'] for m in ms]):.2f} % |")  # fmt: skip
    if cfg.get("qd"):  # the map: per cell (memory, nonlinear capacity, both rounded down) its best network
        kind = collections.defaultdict(list)
        for r in L:
            kind[r["name"]].append((r["strict"][0], sum(r["strict"][1:])))
        cells = {}
        for n in sorted(mean, key=mean.get, reverse=True):
            k = np.mean(kind[n], axis=0)
            cells.setdefault((int(k[0]), int(k[1])), n)
        T += ["", "## The map (MAP-Elites): memory against nonlinear processing", "",
              f"{len(cells)} cells filled. Per value of the memory capacity (order 1, rounded down): the highest "
              "nonlinear capacity (orders 2 to 4) reached, and that cell's network.", "",
              "| Memory capacity | Highest nonlinear capacity | Network | Total |", "|---|---|---|---|"]  # fmt: skip
        for m in sorted({c[0] for c in cells}):
            top = max(c[1] for c in cells if c[0] == m)
            T.append(f"| {m}–{m + 1} | {top}–{top + 1} | {cells[(m, top)]} | {mean[cells[(m, top)]]:.1f} |")
        T += ["", "What these networks are made of:", "", "| Network (memory capacity)" + head[1:],
              "|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for m in sorted({c[0] for c in cells}):
            n = cells[(m, max(c[1] for c in cells if c[0] == m))]
            T.append(f"| {n} ({m}–{m + 1}) | {made([n])} |")
        fm, am = plt.subplots(figsize=(7.2, 5.2), dpi=150)
        grid = np.full((max(c[1] for c in cells) + 1, max(c[0] for c in cells) + 1), np.nan)
        for (m, q), n in cells.items():
            grid[q, m] = mean[n]
        im = am.imshow(grid, origin="lower", cmap="Blues", aspect="auto")
        for (m, q), n in cells.items():
            am.text(m, q, f"{mean[n]:.0f}", ha="center", va="center", fontsize=7,
                    color="white" if mean[n] > np.nanmax(grid) * 0.6 else "#14213D")  # fmt: skip
        am.set_xlabel("memory: capacity of order 1 (rounded down)")
        am.set_ylabel("nonlinear processing: capacity of orders 2–4 (rounded down)")
        am.set_title(f"Map of {n_nodes}-node reservoirs: the best total capacity in every cell", loc="left",
                     fontsize=10)  # fmt: skip
        fm.colorbar(im, label="total strict capacity")
        fm.tight_layout()
        fm.savefig(os.path.join(out, name + "_map.png"))
    cpath = os.path.join(src, "confirm", "confirm.json")
    if os.path.exists(cpath):
        C = json.load(open(cpath))
        T += ["", "## Repeat measurements of rebuilt networks (fresh sequences)", "",
              "| Network | Kind | Measurements | Strict capacity: mean (range) | Windowed | Repeats differ |",
              "|---|---|---|---|---|---|"]  # fmt: skip
        for n, ms in C.items():
            v = [sum(m["strict"]) for m in ms]
            T.append(f"| {n} | {'random start' if n in start else 'final parent'} | {len(v)} | {np.mean(v):.2f} "
                     f"({min(v):.2f}–{max(v):.2f}) | {np.mean([sum(m['windowed']) for m in ms]):.1f} | "
                     f"{100 * np.mean([m['differ'] for m in ms]):.2f} % |")  # fmt: skip
    open(os.path.join(out, name + ".md"), "w").write("\n".join(T) + "\n")
    print("\n".join(T))

    fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=150)
    k = np.arange(1, len(ys) + 1)
    ax.axhspan(min(rand), max(rand), color="#EEF0F3", lw=0)
    ax.plot(k, ys, ".", ms=3.5, color="#9AA3B2", label="every measurement")
    ax.plot(k, run, "-", lw=2.2, color="#2A78D6", label="best network so far (mean of its measurements)")
    if equal:  # the axis reads as an error rate (up = fewer errors), with the yardsticks the networks are up against
        for key, label in (("ser_bits", "the input bits of the last steps alone"),
                           ("ser_linear", "linear equaliser on the unquantised signal"),
                           ("ser_bound", "software bound")):  # fmt: skip
            y = -np.log10(yard[key])
            ax.axhline(y, color="#14213D", lw=1, ls="--")
            ax.text(len(ys) * 0.01, y + 0.03, f"{label}: {100 * yard[key]:.2f} %", fontsize=8.5, color="#14213D")
        rates = [r for r in (0.5, 0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001) if r > yard["ser_bound"] / 2]
        ax.set_yticks([-np.log10(r) for r in rates], [f"{100 * r:g} %" for r in rates])
        ax.set_ylim(0, -np.log10(yard["ser_bound"]) + 0.25)
        what = "symbol error rate (up = fewer errors)"
    span = ax.get_ylim()[1] - ax.get_ylim()[0]
    ax.text(len(ys) * 0.99, max(rand) + 0.012 * span, "range of the random start networks", ha="right",
            fontsize=8.5, color="#3E4656", bbox={"fc": "white", "ec": "none", "alpha": 0.85, "pad": 1.5})  # fmt: skip
    if cfg.get("score", "strict") in ("strict", "nonlinear"):  # these cannot exceed the number of signals
        ax.set_ylim(0, n_nodes * 1.03)
        ax.axhline(n_nodes, color="#14213D", lw=1, ls="--")
        ax.text(2, n_nodes * 0.955, f"the most a readout of {n_nodes} signals can have", fontsize=8.5,
                color="#14213D")  # fmt: skip
    ax.set_xlabel("measurements on the chip")
    ax.set_ylabel(what)
    ax.set_title(f"Search over the wiring of a {n_nodes}-node Boolean-network reservoir", loc="left", fontsize=10,
                 pad=24)  # fmt: skip
    ax.legend(frameon=False, fontsize=9, loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=2)  # clear of the points
    ax.grid(axis="y", color="#E3E6EB", lw=0.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, name + ".png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
