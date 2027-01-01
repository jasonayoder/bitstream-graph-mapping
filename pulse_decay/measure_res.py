#!/usr/bin/env python3
"""Measure given reservoir networks on one or more boards, several times each: the transfer test.

    .venv312/bin/python pulse_decay/measure_res.py <genomes.json> <out> --names e0643,e0633 [--boards C | A,B,D]
        [--repeats 5] [--trials 700] [--sim]

Why (WORKLOG item 29): a network found by the search on one board (``evolve_res.py``) is tuned to that chip's
delays. Does it work on another? And is a score real — does the network, built again from its description, give it
again with fresh input sequences? This builds every named network of a search's ``genomes.json`` once (same
toolchain and checks as everywhere in this folder), then measures each ``--repeats`` times on every board, all
boards at once with the same input sequences (``boardpool.py``), with the search's own measurement (processing
capacity, strict and windowed, and repeatability).

Writes ``<out>/measure.jsonl`` (one line per network, board and repeat), ``<out>/measure.md`` (per network and board:
mean and range of the strict capacity; the last column is the lowest board mean divided by the highest — 1 means
the network is the same reservoir on every board) and the raw trials in ``<out>/board_<letter>/``. Boards are
released and health-checked at the end."""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import evolve_res  # noqa: E402


def table(rows: list[dict], names: list[str], boards: list[str]) -> list[str]:
    """The Markdown table of ``measure.md``."""
    import numpy as np

    L = ["# Reservoir networks measured again", "",
         "Strict processing capacity: mean (range) over the repeats, per board; windowed capacity and the share of "
         "samples in which repeats of an input differ: means over all boards.", "",
         "| Network | " + " | ".join(f"Board {b}" for b in boards) + " | Windowed | Repeats differ | "
         "Lowest / highest board |", "|---|" + "---|" * (len(boards) + 3)]  # fmt: skip
    for n in names:
        cells, means = [], []
        for b in boards:
            v = [sum(r["strict"]) for r in rows if r["name"] == n and r["board"] == b]
            cells.append(f"{np.mean(v):.2f} ({min(v):.2f}–{max(v):.2f})" if v else "—")
            means += [float(np.mean(v))] if v else []
        rs = [r for r in rows if r["name"] == n]
        L.append(f"| {n} | " + " | ".join(cells) + f" | {np.mean([sum(r['windowed']) for r in rs]):.1f} | "
                 f"{100 * np.mean([r['differ'] for r in rs]):.2f} % | {min(means) / max(means):.2f} |")  # fmt: skip
    return L


def main() -> int:
    """Build the networks, measure them on every board, write the results."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("genomes")
    ap.add_argument("out")
    ap.add_argument("--names", required=True, help="networks of the genomes file, comma-separated")
    ap.add_argument("--boards", default="C", help="board letters, comma-separated")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--trials", type=int, default=evolve_res.TRIALS)
    ap.add_argument("--sim", action="store_true", help="no board: the timing simulation (a test of this tool)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    names, boards = a.names.split(","), a.boards.split(",")
    gpath = os.path.abspath(a.genomes)
    os.environ["PULSE_VARIANTS"] = gpath
    import design5
    from boardpool import Workers

    genomes = json.load(open(gpath))
    design5.VARIANTS.update(genomes)
    say = lambda *x: print(time.strftime("%H:%M:%S"), *x, flush=True)  # noqa: E731
    with multiprocessing.Pool(evolve_res.WORKERS) as pool:
        built = pool.map(build_named, [(n, gpath, a.sim) for n in names])
    entries = {}
    for n, e, reason in built:
        if e is None:
            raise SystemExit(f"{n}: not built ({reason})")
        entries[n] = e if a.sim else evolve_res.load_entry(e)
    workers, rows, ok = Workers(boards, a.out, sim=a.sim), [], True
    try:
        for rep in range(a.repeats):
            for n in names:
                res = workers.measure(n, genomes[n], entries[n], 1000 * rep + names.index(n), a.trials)
                for b, m in res.items():
                    if "error" in m:
                        say(f"{n} on board {b}: failed ({m['error']})")
                        continue
                    rows.append(dict(m, name=n, board=b, rep=rep, time=time.time()))
                    with open(os.path.join(a.out, "measure.jsonl"), "a") as f:
                        f.write(json.dumps(rows[-1]) + "\n")
                say(f"repeat {rep} {n}: " + "  ".join(f"{b} {sum(m['strict']):.2f}" if "strict" in m else f"{b} failed"
                                                      for b, m in sorted(res.items())))  # fmt: skip
                if workers.left:
                    raise RuntimeError(f"a board left: {workers.left}")
    finally:
        left = workers.close()
        ok = all(left.values())
        say("boards released; health:", " ".join(f"{b} {'PASS' if v else 'FAIL'}" for b, v in left.items()))
    text = table(rows, names, boards)
    open(os.path.join(a.out, "measure.md"), "w").write("\n".join(text) + "\n")
    print("\n".join(text))
    return 0 if ok else 1


def build_named(args: tuple) -> tuple:
    """Pool worker: ``evolve_res.build_one`` (a top-level function of this module, so that it can be sent to a pool)."""
    return evolve_res.build_one(args)


if __name__ == "__main__":
    sys.exit(main())
