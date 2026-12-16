#!/usr/bin/env python3
"""Hand-built ring oscillators of different loop lengths on the 8×8 fabric: do long loops give slow, steady output?

    .venv312/bin/python tools/studies/ring_oscillators.py build  <out>                    # genomes + checks (no boards)
    .venv312/bin/python tools/studies/ring_oscillators.py measure <out> [--boards A,...,I] [--k 10]
    .venv312/bin/python tools/studies/ring_oscillators.py report <out>

Why (WORKLOG item 19): evolution rarely builds feedback loops longer than a few nodes (random genomes: loops of 9–16
nodes 0.08 %, longer never), and the slow-oscillator map stays at the fast end. If a ring's frequency falls as
1 / (2 × length × stage delay), a loop through all 64 nodes should run near 0.5 MHz. This tests that directly with
designed circuits, on every board.

The circuits (mode ``twoin`` fabric8, own/0 inputs, pin gene, no input, clockless — the slow-oscillator search's mode):
a loop around a block of R × C nodes (loops between grid neighbours always have an even number of nodes), or one node
reading its own output (length 1). Exactly ONE node inverts (a ring oscillates only with an odd number of inversions),
the others copy their input; each node's second input is constant 0; every other node of the grid is constant 0. The
pin gene points at a ring node. Lengths 1, 2, 4, 8, 12, 16, 24, 32, 48, 64.

``measure``: each board measures every ring ``k`` times in random order (timed-analog-measurement firmware, edge
counts, the oscillation task's 5 × 200 ms windows; every bitstream passes the firmware interlock rules and the safety
mask or full check first); boards run in parallel, health check after each. ``report``: frequency and window-to-window
spread against loop length per board, ``rings.png``, ``RESULTS.md``."""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from node_probe import gene_for  # noqa: E402

BLOCKS = {1: None, 2: (2, 1), 4: (2, 2), 8: (2, 4), 12: (2, 6), 16: (4, 4), 24: (4, 6), 32: (4, 8), 48: (6, 8),
          64: (8, 8)}  # fmt: skip  # loop length -> (rows R, columns C) of the block it runs around
INV, BUF = 0b0101, 0b1010  # truth tables over (a, b) with index a + 2b: NOT a, a (b is constant 0 here)


def mode():
    """The slow-oscillator search's mode: twoin 8×8, own/0 inputs, pin gene, no input."""
    from bgm.modes.base import get_mode

    return get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)


def cycle(rows, cols):
    """A loop visiting every node of the block [0, cols) × [0, rows) once (rows even, or the 2 × 1 block): along row 0,
    snaking back through columns 1 … cols−1 of the other rows, down column 0."""
    if cols == 1:
        return [(0, v) for v in range(rows)]
    path = [(u, 0) for u in range(cols)]
    for v in range(1, rows):
        us = range(cols - 1, 0, -1) if v % 2 else range(1, cols)
        path += [(u, v) for u in us]
    path += [(0, v) for v in range(rows - 1, 0, -1)]
    return path


def ring_genome(m, length):
    """The genome of the ring of ``length`` nodes and the ring's nodes (the first one inverts)."""
    zero = m.code("0")
    nodes = {(u, v): {"A": zero, "B": zero, "f": 0, "reg": 0} for u in range(m.W) for v in range(m.H)}
    if length == 1:
        ring = [(1, 0)]
        nodes[(1, 0)] = {"A": m.code("own"), "B": zero, "f": INV, "reg": 0}
    else:
        ring = cycle(*BLOCKS[length])
        assert len(ring) == length and len(set(ring)) == length
        for i, p in enumerate(ring):
            prev = ring[i - 1]
            d = (prev[0] - p[0], prev[1] - p[1])
            face = {(0, 1): "N", (0, -1): "S", (1, 0): "E", (-1, 0): "W"}.get(d)
            face = m.face_name(d) if hasattr(m, "face_name") else face
            nodes[p] = {"A": m.code(face), "B": zero, "f": INV if i == 0 else BUF, "reg": 0}
    out = next(p for p in ring if p != tuple(m.in_node))
    return m.encode_nodes(nodes, gene_for(m, out)), ring, out


def build(out):
    """Make every ring genome and check it in the model: the decoded circuit's largest loop has exactly the ring's
    length, the output is on the ring, and only ring nodes are wired into the output."""
    from bgm.descriptors.registry import largest_loop_tangle

    m = mode()
    os.makedirs(out, exist_ok=True)
    rings = []
    for length in BLOCKS:
        g, ring, outn = ring_genome(m, length)
        ph = m.decode(g, clocked=False)
        cone = ph.reachable_from_outputs()
        tangle = largest_loop_tangle(ph)
        ok = tangle == length and set(cone) == set(ring)
        print(f"ring {length:2d}: output {outn}, loop tangle {tangle}, cone {len(cone)} nodes {'OK' if ok else 'WRONG'}")
        if not ok:
            raise RuntimeError(f"ring {length}: decoded loop {tangle}, cone {sorted(cone)}")
        rings.append({"length": length, "output": list(outn), "genome": g})
    json.dump({"rings": rings}, open(os.path.join(out, "rings.json"), "w"))


def measure_board(out, board, k, seed):
    """One board: build and check the bitstreams, then measure every ring k times in random order; health check."""
    from bgm.backends.icefarm import TimedAnalogMeasurementBackend
    from bgm.tasks import get_task
    from bgm.tasks.pulsecount import window_freqs

    rings = json.load(open(os.path.join(out, "rings.json")))["rings"]
    task = get_task("oscillation", spread_scale=0.03)
    be = TimedAnalogMeasurementBackend(mode(), serials=[board], clocked=False, workers=1, health_check=False)
    rows = []
    try:
        with tempfile.TemporaryDirectory() as td:
            paths = be._build([r["genome"] for r in rings], td)  # S3 + safety mask or full S4 on every bitstream
            order = [i for i in range(len(rings)) for _ in range(k)]
            random.Random(seed).shuffle(order)
            res = be.measure_files([paths[i] for i in order], task.stimulus("train", 0))
            for i, (serial, segs) in zip(order, res):
                fr = window_freqs(segs, 1)
                rows.append({"board": board, "serial": serial, "length": rings[i]["length"], "freqs_hz": fr})
    finally:
        be.close()
        hc = subprocess.run([os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), be.serials[0]],
                            capture_output=True, text=True, cwd=ROOT)  # fmt: skip
        ok = "1/1 evaluations passed" in hc.stdout
        print(f"board {board}: {len(rows)} measurements, health {'PASS' if ok else 'FAIL'}", flush=True)
    return rows, ok


def measure(out, boards, k):
    """All boards in parallel; every measurement into measurements.jsonl."""
    with ThreadPoolExecutor(len(boards)) as ex:
        results = list(ex.map(lambda b: measure_board(out, b, k, hash(b) % 1000), boards))
    with open(os.path.join(out, "measurements.jsonl"), "w") as f:
        for rows, _ in results:
            f.writelines(json.dumps(r) + "\n" for r in rows)
    json.dump({b: ok for b, (_, ok) in zip(boards, results)}, open(os.path.join(out, "health.json"), "w"))


def report(out):
    """Frequency and window-to-window spread against loop length, per board: RESULTS.md and rings.png."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = [json.loads(x) for x in open(os.path.join(out, "measurements.jsonl"))]
    boards = sorted({r["board"] for r in rows})
    lengths = sorted({r["length"] for r in rows})
    stat = {}
    for b in boards:
        for n in lengths:
            fs = [r["freqs_hz"] for r in rows if r["board"] == b and r["length"] == n]
            means = [sum(f) / len(f) for f in fs]
            spreads = [(max(f) / min(f) - 1) if min(f) > 0 else float("inf") for f in fs]
            dead = sum(1 for f in fs if min(f) <= 0)
            stat[(b, n)] = {"f": statistics.median(means), "spread": statistics.median(spreads), "dead": dead,
                            "between": (statistics.pstdev(means) / statistics.mean(means)) if all(means) else None,
                            "n": len(fs)}  # fmt: skip
    lines = ["# Hand-built ring oscillators: frequency and steadiness against loop length", "",
             "Median over the repeats of each ring on each board: mean frequency of the 5 windows (MHz) / "
             "window-to-window spread (max/min − 1).", "",
             "| Loop | " + " | ".join(boards) + " |", "|---|" + "---|" * len(boards)]  # fmt: skip
    for n in lengths:
        cells = []
        for b in boards:
            s = stat[(b, n)]
            cells.append("dead" if s["dead"] == s["n"] else f"{s['f'] / 1e6:.3g} / {100 * s['spread']:.1f} %")
        lines.append(f"| {n} | " + " | ".join(cells) + " |")
    open(os.path.join(out, "RESULTS.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), dpi=150)
    for b in boards:
        xs = [n for n in lengths if stat[(b, n)]["dead"] < stat[(b, n)]["n"]]
        hi = b in ("C", "E")
        kw = {"lw": 2 if hi else 1.2, "color": {"C": "#EB6834", "E": "#2A78D6"}.get(b, "#9AA3B2"), "marker": "o",
              "ms": 4}  # fmt: skip
        axes[0].plot(xs, [stat[(b, n)]["f"] for n in xs], **kw)
        axes[1].plot(xs, [100 * stat[(b, n)]["spread"] for n in xs], **kw)
        if xs:
            axes[0].text(xs[-1] * 1.08, stat[(b, xs[-1])]["f"], b, fontsize=9, va="center", color=kw["color"])
    ref = [n for n in lengths if n > 1]
    axes[0].plot(ref, [17.5e6 * 2 / n for n in ref], ls="--", color="#5F6878", lw=1)
    axes[0].text(ref[-1], 17.5e6 * 2 / ref[-1] * 0.7, "1 / length, from 17.5 MHz at 2", fontsize=8, color="#5F6878",
                 ha="right")  # fmt: skip
    for ax, yl in ((axes[0], "frequency (Hz)"), (axes[1], "window-to-window spread (%)")):
        ax.set_xscale("log", base=2)
        ax.set_xticks(lengths, [str(n) for n in lengths])
        ax.set_xlabel("loop length (nodes)")
        ax.set_ylabel(yl)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_yscale("log")
    axes[1].set_yscale("log")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "rings.png"))


def main() -> int:
    """Build, measure or report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("build", "measure", "report"))
    ap.add_argument("out")
    ap.add_argument("--boards", default="A,B,C,D,E,F,G,H,I")
    ap.add_argument("--k", type=int, default=10)
    a = ap.parse_args()
    if a.what == "build":
        build(a.out)
    elif a.what == "measure":
        measure(a.out, a.boards.split(","), a.k)
    else:
        report(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
