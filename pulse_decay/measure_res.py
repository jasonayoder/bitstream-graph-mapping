#!/usr/bin/env python3
"""Measure given reservoir networks on one or more boards, several times each: the transfer test.

    .venv312/bin/python pulse_decay/measure_res.py <genomes.json> <out> --names e0643,e0633 [--boards C | A,B,D]
        [--repeats 5] [--trials 700] [--task equal [--snr 24]] [--also-vrc v2] [--sim]

Why (WORKLOG item 29): a network found by the search on one board (``evolve_res.py``) is tuned to that chip's
delays. Does it work on another? And is a score real — does the network, built again from its description, give it
again with fresh input sequences? This builds every named network of a search's ``genomes.json`` once (same
toolchain and checks as everywhere in this folder), then measures each ``--repeats`` times on every board, all
boards at once (``boardpool.py``), with the search's own measurement (processing capacity, strict and windowed, and
repeatability; or, with ``--task equal``, the symbol error rate of channel equalisation). Within one repeat every
network on every board gets the same input sequences, and every repeat brings new ones: two networks are compared
on equal terms, repeat by repeat. Networks of several searches go into one file first (``collect_nets.py``, also for
copies with matched links). ``--also-vrc <variant>``: every named network that is a configuration of a configurable
bitstream (``design6``) is measured on that other configurable bitstream as well, as ``<name>@<variant>``, turn and
turn about with the original — the same network on two bitstreams (their candidate lists must be the same).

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

    equal = bool(rows) and "ser" in rows[0]
    value = (lambda r: r["ser"]) if equal else (lambda r: sum(r["strict"]))
    fmt = ".4f" if equal else ".2f"
    L = ["# Reservoir networks measured again", ""]
    if equal:
        L += ["Symbol error rate of channel equalisation: mean (range) over the repeats, per board; for comparison "
              "the error rate of the input bits alone and of the software bound (means over all boards).", "",
              "| Network | " + " | ".join(f"Board {b}" for b in boards) + " | Input bits alone | Software bound | "
              "Lowest / highest board |", "|---|" + "---|" * (len(boards) + 3)]  # fmt: skip
    else:
        L += ["Strict processing capacity: mean (range) over the repeats, per board; windowed capacity and the share "
              "of samples in which repeats of an input differ: means over all boards.", "",
              "| Network | " + " | ".join(f"Board {b}" for b in boards) + " | Windowed | Repeats differ | "
              "Lowest / highest board |", "|---|" + "---|" * (len(boards) + 3)]  # fmt: skip
    for n in names:
        cells, means = [], []
        for b in boards:
            v = [value(r) for r in rows if r["name"] == n and r["board"] == b]
            cells.append(f"{np.mean(v):{fmt}} ({min(v):{fmt}}–{max(v):{fmt}})" if v else "—")
            means += [float(np.mean(v))] if v else []
        rs = [r for r in rows if r["name"] == n]
        ratio = f"{min(means) / max(means):.2f}" if means and max(means) > 0 else "—"
        if equal:
            extra = f"{np.mean([r['ser_bits'] for r in rs]):.4f} | {np.mean([r['ser_bound'] for r in rs]):.4f}"
        else:
            extra = (f"{np.mean([sum(r['windowed']) for r in rs]):.1f} | "
                     f"{100 * np.mean([r['differ'] for r in rs]):.2f} %")  # fmt: skip
        L.append(f"| {n} | " + " | ".join(cells) + f" | {extra} | {ratio} |")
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
    ap.add_argument("--task", choices=("capacity", "equal"), default="capacity")
    ap.add_argument("--snr", type=float, default=24.0, help="--task equal: the channel's signal-to-noise ratio (dB)")
    ap.add_argument("--also-vrc", default="", help="measure configurations on this design6 variant as well")
    ap.add_argument("--sim", action="store_true", help="no board: the timing simulation (a test of this tool)")
    a = ap.parse_args()
    task = {"kind": "equal", "snr": a.snr} if a.task == "equal" else None
    os.makedirs(a.out, exist_ok=True)
    names, boards = a.names.split(","), a.boards.split(",")
    gpath = os.path.abspath(a.genomes)
    os.environ["PULSE_VARIANTS"] = gpath
    import design5
    from boardpool import Workers

    genomes = json.load(open(gpath))
    if a.also_vrc:  # the same networks as configurations of another bitstream, next to their originals
        both = []
        for n in names:
            both.append(n)
            if "vrc" in genomes[n]:
                genomes[f"{n}@{a.also_vrc}"] = dict(genomes[n], vrc=a.also_vrc)
                both.append(f"{n}@{a.also_vrc}")
        names = both
    design5.VARIANTS.update(genomes)
    say = lambda *x: print(time.strftime("%H:%M:%S"), *x, flush=True)  # noqa: E731
    to_build = sorted({genomes[n].get("vrc", n) for n in names})  # a configurable bitstream is built once
    with multiprocessing.Pool(evolve_res.WORKERS) as pool:
        built = pool.map(build_named, [(n, gpath, a.sim) for n in to_build])
    bitstreams = {}
    for n, e, reason in built:
        if e is None:
            raise SystemExit(f"{n}: not built ({reason})")
        bitstreams[n] = e if a.sim else evolve_res.load_entry(e)
    entries = {n: bitstreams[genomes[n].get("vrc", n)] for n in names}
    workers, rows, ok = Workers(boards, a.out, sim=a.sim), [], True
    try:
        for rep in range(a.repeats):
            for n in names:
                res = workers.measure(n, genomes[n], entries[n], rep, a.trials, task)  # one seed per repeat
                for b, m in res.items():
                    if "error" in m:
                        say(f"{n} on board {b}: failed ({m['error']})")
                        continue
                    rows.append(dict(m, name=n, board=b, rep=rep, time=time.time()))
                    with open(os.path.join(a.out, "measure.jsonl"), "a") as f:
                        f.write(json.dumps(rows[-1]) + "\n")
                say(f"repeat {rep} {n}: " + "  ".join(f"{b} {show(m)}" for b, m in sorted(res.items())))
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


def show(m: dict) -> str:
    """One board's result in a word: the error rate, the strict capacity, or that it failed."""
    return f"{m['ser']:.4f}" if "ser" in m else f"{sum(m['strict']):.2f}" if "strict" in m else "failed"


def build_named(args: tuple) -> tuple:
    """Pool worker: ``evolve_res.build_one`` (a top-level function of this module, so that it can be sent to a pool)."""
    return evolve_res.build_one(args)


if __name__ == "__main__":
    sys.exit(main())
