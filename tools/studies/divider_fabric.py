#!/usr/bin/env python3
"""Rings and frequency-divider chains on the FULL fabric (22 × 30 nodes): the existence proof and the seed pools.

    .venv312/bin/python tools/studies/divider_fabric.py tile                       # find the chainable stage tile
    .venv312/bin/python tools/studies/divider_fabric.py chain   <out> [--stages 12]  # the hand-built chain + checks
    .venv312/bin/python tools/studies/divider_fabric.py measure <out> [--boards A,B,…] [--k 10]
    .venv312/bin/python tools/studies/divider_fabric.py report  <out>
    .venv312/bin/python tools/studies/divider_fabric.py pools   <out> [--n 1000] [--seed 1]

Why (WORKLOG item 22): steady oscillation below 100 kHz does not exist in the 8 × 8 fabric (rings stop at 4.3 MHz,
slow evolved circuits are erratic), and even a ring through all 660 nodes of the full fabric would run near 0.4 MHz.
A frequency divider halves a frequency with about 20 nodes (``divider_chain.py``: exact on all boards), so a ring
plus 9 halvings reaches ~68 kHz. This tool builds that on the full fabric:

- ``tile``: one divider stage (the master–slave toggle of ``divider_chain.py``, same race rules) placed in a 4 × 6
  box so that it can be **chained by translation**: its timing signal enters from the cell left of row 3 and its
  output (S or Sb) sits in the box's right column on row 3 — the next tile's entry. Found by ``divider_chain``'s
  annealing search; stored in ``divider_tile.json`` next to this file.
- ``chain``: an 8-node ring (bottom left) and ``stages`` tiles in bands of five (relays carry the signal back to
  the start of the next band); one genome per output tap (the ring and every third stage; every stage's output is
  a node the output pin gene can select). Checked in the decoded model with ``divider_chain``'s timing simulation.
- ``measure`` / ``report``: the taps on every board (``ring_oscillators.py``'s measurement; 5 × 200 ms windows):
  frequency, window-to-window spread and the ratio to the previous tap (8 = three exact halvings).
- ``pools``: the starting circuits of the evolution arms (``configs/fullfab/``): ``pool_gate_loops.json`` (random
  loops of random logic in random genomes, loop lengths up to 512, as in the 8 × 8 studies) and ``pool_blocks.json``
  (half of it rings of 8–64 nodes followed by 1–3 divider tiles at a random place, in an empty or a random
  background, the output on a random stage; half gate_loops circuits) and ``pool_wide.json`` (half of it a flat
  ring across the fabric with 1–3 tiles above it starting at the left edge, so that up to five stages fit — the
  seeds of arm D, whose stage-duplication mutation can then add stages; half gate_loops circuits)."""

from __future__ import annotations

import argparse
import glob
import json
import os
import random
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import divider_chain as dc  # noqa: E402
import seed_pools  # noqa: E402
from ring_oscillators import BUF, INV, cycle  # noqa: E402

TILE_W, TILE_H, TILE_ROW = 4, 6, 3
TILE_FILE = os.path.join(HERE, "divider_tile.json")
BANDS = (2, 10, 17, 23)  # first row of each band of tiles: row + 3 is a row the output pin gene can select
RING_SHAPES = {8: (2, 4), 16: (4, 4), 32: (4, 8), 64: (8, 8)}  # ring length -> (rows, columns) of its block


def mode():
    """The full fabric in the slow-oscillator search's settings: every logic tile, own/0 inputs, pin gene, no input."""
    from bgm.modes.base import get_mode

    return get_mode("twoin", inputs="news_own_zero", output="pin_gene", no_input=True)


def selectable(m) -> dict:
    """{node: pin gene} of every node the output pin gene can select."""
    out = {}
    for v in range(256):
        g = [(v >> (7 - i)) & 1 for i in range(8)]
        out.setdefault(tuple(m.pin_node(g)), g)
    return out


def find_tile(seeds=24, iters=20000) -> dict:
    """Search the chainable stage tile (see the module docstring) and store it."""
    box = {(x, y) for x in range(TILE_W) for y in range(TILE_H)}
    src, out_cells = {(-1, TILE_ROW): 0}, {(TILE_W - 1, TILE_ROW)}
    best = None
    for s in range(seeds):
        cost, place = dc.place_stage(box, src, out_cells, s, iters)
        if best is None or cost < best[0]:
            best = (cost, place)
            print(f"seed {s}: cost {cost}", flush=True)
        if cost < 40:
            break
    cost, place = best
    if cost >= 50:
        raise SystemExit(f"no race-free chainable tile found (best cost {cost})")
    _, relays, reads, arrivals = dc.route(place, box, src, out_cells)
    out_sig = next(n for n in ("S", "Sb") if place[n] in out_cells)
    tile = {"cost": cost, "out": out_sig, "clock_arrivals": arrivals,
            "place": {n: list(p) for n, p in place.items()},
            "relays": [[list(p), sig, list(src_)] for p, (sig, src_) in relays.items()],
            "reads": {n: [[list(r[0]), r[1], r[2]] for r in rs] for n, rs in reads.items()}}  # fmt: skip
    json.dump(tile, open(TILE_FILE, "w"), indent=1)
    print(f"tile: cost {cost}, {len(relays)} relays, output {out_sig}, clock arrivals {arrivals} -> {TILE_FILE}")
    return tile


def load_tile() -> dict:
    """The stored tile."""
    return json.load(open(TILE_FILE))


def put_tile(layout: dict, tile: dict, ox: int, oy: int, k: int):
    """Write stage ``k`` into ``layout`` with the tile's origin at (ox, oy). Layout entries: cell ->
    ("logic", name, stage, [(read cell, tag), (read cell, tag)]) | ("relay", source cell) | ("ring", previous
    ring cell, inverting)."""

    def at(p):
        return (p[0] + ox, p[1] + oy)

    for p, _sig, src in tile["relays"]:
        layout[at(p)] = ("relay", at(src))
    for name, p in tile["place"].items():
        r = tile["reads"][name]
        layout[at(p)] = ("logic", name, k, [(at(r[0][0]), r[0][2]), (at(r[1][0]), r[1][2])])


def put_ring(layout: dict, length: int, ox: int, oy: int) -> list:
    """Write a ring of ``length`` nodes (block origin (ox, oy)); returns its cells in signal order."""
    cells = [(u + ox, v + oy) for u, v in cycle(*RING_SHAPES[length])]
    for i, p in enumerate(cells):
        layout[p] = ("ring", cells[i - 1], i == 0)
    return cells


def relay_path(layout: dict, cells: list):
    """Make ``cells[1:]`` relays, each copying the cell before it (``cells[0]`` is the signal's source)."""
    for a, b in zip(cells, cells[1:]):
        if b in layout:
            raise ValueError(f"relay path crosses an occupied cell {b}")
        layout[b] = ("relay", a)


def genome(m, layout: dict, tap, background=None):
    """The genome of a layout with the output on ``tap``; other nodes constant 0 or the given node settings."""
    zero = m.code("0")
    nodes = background or {(u, v): {"A": zero, "B": zero, "f": 0, "reg": 0} for u in range(m.W) for v in range(m.H)}
    for p, it in layout.items():
        if it[0] == "ring":
            nodes[p] = {"A": dc.face(m, p, it[1]), "B": zero, "f": INV if it[2] else BUF, "reg": 0}
        elif it[0] == "relay":
            nodes[p] = {"A": dc.face(m, p, it[1]), "B": zero, "f": BUF, "reg": 0}
        else:
            _, name, _k, ((ca, _), (cb, tag)) = it
            nodes[p] = {"A": dc.face(m, p, ca), "B": dc.face(m, p, cb), "f": dc.truth(name, tag), "reg": 0}
    return m.encode_nodes(nodes, selectable(m)[tuple(tap)])


def long_chain(stages: int):
    """The hand-built chain: ring at the bottom left, tiles in bands of five. Returns (layout, ring cells, the
    output cell of every stage)."""
    tile, layout, outs = load_tile(), {}, []
    ring = put_ring(layout, 8, 0, 0)
    src = ring[-1]  # (0, 1): the column-0 relays run up from here
    for k in range(stages):
        band, i = divmod(k, 5)
        ox, oy = 1 + TILE_W * i, BANDS[band]
        entry = (ox - 1, oy + TILE_ROW)
        if i == 0:  # bring the signal to the band's entry: up column 0, or around from the previous band's end
            if band == 0:
                path = [src] + [(0, y) for y in range(src[1] + 1, entry[1] + 1)]
            else:
                px, py = outs[-1]
                ret = {1: 8, 2: 16, 3: 29}[band]  # a free row between (or above) the bands
                path = [(px, py), (px + 1, py)] + [(px + 1, y) for y in range(py + 1, ret + 1)]
                path += [(x, ret) for x in range(px, -1, -1)]
                step = 1 if entry[1] > ret else -1
                path += [(0, y) for y in range(ret + step, entry[1] + step, step)]
            relay_path(layout, path)
        put_tile(layout, tile, ox, oy, k)
        outs.append((ox + TILE_W - 1, oy + TILE_ROW))
    return layout, ring, outs


def simulate(m, g, taps: dict, ring, t_end_ns: float, seeds=3) -> list[dict]:
    """Frequencies of the taps {name: cell} in the decoded genome, for a few random starts (ring started at 0)."""
    ph = m.decode(g, clocked=False)
    out = []
    for s in range(seeds):
        f = dc.simulate(ph, list(taps.values()), s, t_end_ns=t_end_ns, settle_ns=t_end_ns * 0.2, zero=set(ring))
        out.append({n: f[c] for n, c in taps.items()})
    return out


def cmd_chain(out: str, stages: int):
    """Build the chain, check it in the model, write circuits.json (one genome per tap)."""
    m = mode()
    layout, ring, outs = long_chain(stages)
    sel = selectable(m)
    taps = {"ring": next(c for c in ring if c in sel)}
    taps.update({f"stage {k + 1}": outs[k] for k in range(2, stages, 3)})
    assert all(c in sel for c in taps.values()), "a tap is not selectable by the pin gene"
    g0 = genome(m, layout, taps["ring"])
    sim_taps = {"ring": taps["ring"], **{f"stage {k + 1}": outs[k] for k in range(min(stages, 9))}}
    res = simulate(m, g0, sim_taps, ring, t_end_ns=120_000.0)
    lines, ok = [], True
    for r in res:
        fs = list(r.values())
        good = all(f > 0 for f in fs) and all(abs(fs[i - 1] / fs[i] - 2) < 0.03 for i in range(1, len(fs)))
        ok &= good
        lines.append("  ".join(f"{n} {f / 1e3:.1f} kHz" for n, f in r.items()) + ("  OK" if good else "  WRONG"))
    text = "\n".join(lines) + f"\n{'every' if ok else 'NOT every'} simulated stage halves its input\n"
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "simulation.txt"), "w").write(text)
    print(text)
    if not ok:
        raise SystemExit("the chain does not divide in the model")
    used = len(layout)
    circuits = [{"name": n, "tap": list(c), "genome": genome(m, layout, c)} for n, c in taps.items()]
    json.dump(
        {"stages": stages, "nodes_used": used, "circuits": circuits}, open(os.path.join(out, "circuits.json"), "w")
    )
    print(f"{stages} stages, {used} of {m.W * m.H} nodes used; taps: {', '.join(taps)}")


def cmd_measure(out: str, boards: list[str], k: int):
    """Every tap k times on every board (one process per board)."""
    procs = [subprocess.Popen([sys.executable, os.path.join(HERE, "ring_oscillators.py"), "measure-one", out,
                               "--boards", b, "--k", str(k), "--circuits", "circuits.json", "--fabric", "full"],
                              cwd=ROOT)
             for b in boards]  # fmt: skip
    print("boards finished, exit codes", [p.wait() for p in procs])


def cmd_report(out: str):
    """RESULTS.md: per tap and board the median frequency, spread and ratio to the previous tap."""
    names = [c["name"] for c in json.load(open(os.path.join(out, "circuits.json")))["circuits"]]
    rows = [json.loads(x) for f in sorted(glob.glob(os.path.join(out, "measurements_*.jsonl"))) for x in open(f)]
    boards = sorted({r["board"] for r in rows})
    L = ["# Hand-built divider chain on the full fabric", "",
         "Per tap and board: frequency / spread between windows / ratio to the previous tap.",
         "", "| Tap | " + " | ".join(boards) + " |", "|---|" + "---|" * len(boards)]  # fmt: skip
    prev = {}
    for n in names:
        cells = []
        for b in boards:
            fs = [r["freqs_hz"] for r in rows if r["board"] == b and r["name"] == n]
            ok = [f for f in fs if all(f)]
            if not ok:
                cells.append("dead")
                continue
            f = statistics.median(statistics.mean(x) for x in ok)
            sp = statistics.median(max(x) / min(x) - 1 for x in ok)
            ratio = f" / ÷{prev[b] / f:.2f}" if b in prev else ""
            unit = f"{f / 1e6:.2f} MHz" if f >= 1e6 else f"{f / 1e3:.2f} kHz"
            cells.append(
                f"{unit} / {100 * sp:.2g} %{ratio}" + ("" if len(ok) == len(fs) else f" ({len(fs) - len(ok)} dead)")
            )
            prev[b] = f
        L.append(f"| {n} | " + " | ".join(cells) + " |")
    open(os.path.join(out, "RESULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def block_seed(m, rng, tile, sel):
    """One starting circuit with building blocks: a ring of 8–64 nodes followed by 1–3 divider tiles in a row, at a
    random place; the output on a random stage (or the ring); background empty or random."""
    for _ in range(200):
        length, k = rng.choice(list(RING_SHAPES)), rng.randint(1, 3)
        rr, rc = RING_SHAPES[length]
        w, h = rc + TILE_W * k, max(rr, TILE_H)
        ox, oy = rng.randrange(m.W - w + 1), rng.randrange(m.H - h + 1)
        ty = oy  # the tiles' first row; the ring block must cover the tiles' entry row
        ry = min(max(ty + TILE_ROW - rng.randrange(rr), oy), oy + h - rr)
        if not ry <= ty + TILE_ROW < ry + rr:
            continue
        layout = {}
        put_ring(layout, length, ox, ry)
        outs = []
        for i in range(k):
            put_tile(layout, tile, ox + rc + TILE_W * i, ty, i)
            outs.append((ox + rc + TILE_W * (i + 1) - 1, ty + TILE_ROW))
        taps = [c for c in outs if c in sel]
        if not taps:
            continue
        tap = rng.choice(taps[-2:])
        bg = seed_pools.random_nodes(m, rng) if rng.random() < 0.5 else None
        return genome(m, layout, tap, bg)
    raise RuntimeError("no placement with a selectable output found")


def wide_seed(m, rng, tile, sel):
    """One starting circuit with room to grow: a flat ring across the fabric (2–8 rows × 22 columns = 44–176 nodes,
    about 6.4–1.6 MHz) with 1–3 divider tiles in the band above it, starting at the left edge, so that up to five
    stages fit (the ring left of the tiles, as in ``block_seed``, leaves room for three at most — the 550 kHz limit
    of arms B and C). The ring's corner feeds the first tile through relays in column 0; the output is on the last
    stage; background empty or random."""
    for _ in range(200):
        rr, k = rng.choice((2, 4, 6, 8)), rng.randint(1, 3)
        ty = rng.randrange(rr, m.H - TILE_H + 1)  # the tiles' first row; the ring lies directly below
        out_cell = (TILE_W * k, ty + TILE_ROW)
        if out_cell not in sel:
            continue
        layout = {}
        cells = [(u, v + ty - rr) for u, v in cycle(rr, m.W)]
        for i, p in enumerate(cells):
            layout[p] = ("ring", cells[i - 1], i == 0)
        relay_path(layout, [(0, ty - 1)] + [(0, y) for y in range(ty, ty + TILE_ROW + 1)])
        for i in range(k):
            put_tile(layout, tile, 1 + TILE_W * i, ty, i)
        bg = seed_pools.random_nodes(m, rng) if rng.random() < 0.5 else None
        return genome(m, layout, out_cell, bg)
    raise RuntimeError("no placement with a selectable output found")


def cmd_pools(out: str, n: int, seed: int):
    """The starting pools of the evolution arms."""
    from bgm.descriptors.registry import largest_loop_tangle
    from bgm.recorder import genome_hex

    m, tile = mode(), load_tile()
    sel = selectable(m)
    seed_pools.W, seed_pools.H = m.W, m.H  # the loop generators of the 8 × 8 studies, on the full grid
    seed_pools.loop_length = lambda rng: max(2, 2 * round(2 ** rng.uniform(1, 9) / 2))  # 2 … 512, log scale
    seed_pools.out_on = lambda m_, rng, cells: sel[rng.choice([tuple(c) for c in cells if tuple(c) in sel]
                                                              or list(sel))]  # fmt: skip
    gate = seed_pools.pool_gate_loops(m, random.Random(seed * 1000 + 1), n)
    rng = random.Random(seed * 1000 + 2)
    blocks = [block_seed(m, rng, tile, sel) for _ in range(n // 2)]
    more = seed_pools.pool_gate_loops(m, random.Random(seed * 1000 + 3), n - n // 2)
    mixed = [g for pair in zip(blocks, more) for g in pair]
    rng = random.Random(seed * 1000 + 4)
    wide = [g for pair in zip([wide_seed(m, rng, tile, sel) for _ in range(n // 2)], more) for g in pair]
    os.makedirs(out, exist_ok=True)
    for name, gs, about in (("gate_loops", gate, "random loops (2–512 nodes) of random logic in random genomes"),
                            ("blocks", mixed, "alternating: ring + 1–3 divider tiles; gate_loops"),
                            ("wide", wide, "alternating: flat ring + 1–3 divider tiles; gate_loops")):  # fmt: skip
        ts = [largest_loop_tangle(m.decode(g, clocked=False)) for g in gs[:100]]
        print(f"pool_{name}: {len(gs)} genomes; loop tangle of the first 100: median {statistics.median(ts)}, "
              f"max {max(ts)}", flush=True)  # fmt: skip
        json.dump({"about": about, "genomes": [genome_hex(g) for g in gs]},
                  open(os.path.join(out, f"pool_{name}.json"), "w"))  # fmt: skip


def main() -> int:
    """Run one command."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("tile", "chain", "measure", "report", "pools"))
    ap.add_argument("out", nargs="?")
    ap.add_argument("--stages", type=int, default=12)
    ap.add_argument("--boards", default="A,B,C,D,E,F,I")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    if a.what == "tile":
        find_tile()
    elif a.what == "chain":
        cmd_chain(a.out, a.stages)
    elif a.what == "measure":
        cmd_measure(a.out, a.boards.split(","), a.k)
    elif a.what == "report":
        cmd_report(a.out)
    else:
        cmd_pools(a.out, a.n, a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
