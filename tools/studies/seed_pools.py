#!/usr/bin/env python3
"""Seed pools for the map-initialization study: collections of starting genomes for slow-oscillator MAP-Elites.

    .venv312/bin/python tools/studies/seed_pools.py <out folder> [--n 200] [--seed 1]                  # study 1
    .venv312/bin/python tools/studies/seed_pools.py <out folder> --set generators --n 4800 --seed 2   # study 2

Why (WORKLOG item 19): pure random sampling fills only 4.5–11.8 % of the 56 × 8 slow-oscillator map in an hour, and
random genomes almost never contain a feedback loop longer than 8 nodes. The user asked to compare it with seeding
"a bunch of random loops and mutations of them": each pool here is one arm of that comparison — MAP-Elites measures
the pool first (``seed_genomes`` in the config) and then mutates whatever entered the map. All genomes are for the
slow-oscillator search's mode (``twoin`` fabric8, own/0 inputs, pin gene, no input, clockless) and are built on the
PC; every bitstream still passes the safety checks when a run compiles it. Pools (``pool_<name>.json``,
``{"genomes": [hex, …], "about": …}``):

- ``loops``: one random loop (a closed path of grid neighbours, 2–64 nodes, grown from a pair of nodes by random
  outward bumps) with one inverting node, the others copying; output pin on the loop; every other node constant 0.
- ``loops_bg``: the same loops written into an otherwise random genome (random clutter for mutation to use).
- ``coupled``: two or three random loops sharing a node, which combines its two predecessors with XOR (both loops
  keep running through it); one inverting node per loop. Larger feedback tangles.
- ``biased``: loop-biased random genomes: a random genome in which a random walk of 4–60 steps makes every visited
  node read the node before it (a walk that revisits a node closes a loop of irregular length).
- ``elites``: the best circuit per (0.1-decade frequency, loop-tangle bin) from the 1-hour pilot and random baseline
  runs, all nine boards pooled (a plain warm start from earlier results).
- ``rings``: the 10 hand-built rings of 1–64 nodes (``results/2026-12-16_ring_oscillators``), each with mutants
  (3 expected bit flips) up to the pool size.
- ``slow``: every live circuit below 1 MHz from the random baseline (all erratic), with mutants up to the pool size.

Set ``generators`` (study 2, the user: "focus on methods of generating the initial seeds without using existing
ones"; no mutation, no earlier circuits — each run measures nothing but its pool, which is larger than an arm can
measure): ``loops``, ``loops_bg``, ``coupled`` and ``biased`` as above, an independent random stream per pool, and

- ``stratified``: one loop per genome whose size covers the map's seven loop rows equally (a node reading its own
  output; 2; 4; 6–8; 10–16; 18–32; 34–64 nodes), every other node constant 0.
- ``gate_loops``: a random loop in a random genome where every loop node applies a random 2-input function (one that
  depends on its predecessor) to its predecessor and a random second input, not only copy or invert.
- ``sparse``: random genomes in which only a random share (5–100 %) of the nodes is active, the rest constant 0.
- ``copy_heavy``: random genomes whose nodes mostly (80 %) copy or invert one of their inputs, so chains and loops
  form by themselves.
- ``self_loops``: random genomes with 1–8 nodes that read their own output (through a function that depends on it).
- ``loop_readout``: a random loop (rest constant 0) plus a random path of 1–12 nodes from it, each applying a random
  function to the node before it and a random second input; the output is at the end of the path, off the loop.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from node_probe import gene_for  # noqa: E402
from ring_oscillators import BUF, INV, mode  # noqa: E402

W = H = 8
XOR = 0b0110
DIRS = {(0, 1): "N", (0, -1): "S", (1, 0): "E", (-1, 0): "W"}


def inside(p):
    """Whether cell p is on the 8×8 grid."""
    return 0 <= p[0] < W and 0 <= p[1] < H


def grow_loop(rng, length, blocked=frozenset(), start=None):
    """A random closed path of grid neighbours with ``length`` nodes (even; 2 = a pair reading each other): start
    from a pair and repeatedly replace an edge (p, q) by the detour p → p+d → q+d → q through two free cells.
    ``start`` = (shared cell, None) makes the loop pass through that (blocked) cell. None if it gets stuck."""
    if start is None:
        while True:
            p = (rng.randrange(W), rng.randrange(H))
            q = (p[0] + 1, p[1]) if rng.random() < 0.5 else (p[0], p[1] + 1)
            if inside(q) and p not in blocked and q not in blocked:
                break
    else:
        p = start[0]
        cand = [(p[0] + du, p[1] + dv) for du, dv in DIRS if inside((p[0] + du, p[1] + dv))]
        cand = [c for c in cand if c not in blocked]
        if not cand:
            return None
        q = rng.choice(cand)
    cyc = [p, q]
    used = set(cyc) | set(blocked)
    tries = 0
    while len(cyc) < length and tries < 2000:
        tries += 1
        i = rng.randrange(len(cyc))
        a, b = cyc[i], cyc[(i + 1) % len(cyc)]
        du, dv = b[0] - a[0], b[1] - a[1]
        d = rng.choice([(-dv, du), (dv, -du)])  # perpendicular to the edge
        a2, b2 = (a[0] + d[0], a[1] + d[1]), (b[0] + d[0], b[1] + d[1])
        if inside(a2) and inside(b2) and a2 not in used and b2 not in used:
            cyc[i + 1 : i + 1] = [a2, b2]
            used |= {a2, b2}
    return cyc if len(cyc) >= min(length, 2) else None


def face(m, me, other):
    """The input code with which node ``me`` reads its neighbour ``other``."""
    return m.code(DIRS[(other[0] - me[0], other[1] - me[1])])


def empty_nodes(m):
    """Every node constant 0."""
    z = m.code("0")
    return {(u, v): {"A": z, "B": z, "f": 0, "reg": 0} for u in range(W) for v in range(H)}


def random_nodes(m, rng):
    """Every node random (inputs, function, register bit)."""
    return {(u, v): {"A": rng.randrange(8), "B": rng.randrange(8), "f": rng.randrange(16), "reg": rng.randrange(2)}
            for u in range(W) for v in range(H)}  # fmt: skip


def write_loop(m, nodes, cyc, rng):
    """Make the loop's nodes copy their predecessor (second input constant 0), one random node inverting."""
    z = m.code("0")
    k = rng.randrange(len(cyc))
    for i, p in enumerate(cyc):
        nodes[p] = {"A": face(m, p, cyc[i - 1]), "B": z, "f": INV if i == k else BUF, "reg": 0}


def out_on(m, rng, cells):
    """A pin gene pointing at one of ``cells`` (never the input node: the pin gene would move to the next node)."""
    cells = [c for c in cells if tuple(c) != tuple(m.in_node)] or list(cells)
    return gene_for(m, rng.choice(cells))


def loop_length(rng):
    """Loop lengths spread on a log scale from 2 to 64 (even)."""
    return max(2, 2 * round(2 ** rng.uniform(1, 6) / 2))


def pool_loops(m, rng, n, background):
    """``loops`` / ``loops_bg``: one random loop each."""
    out = []
    while len(out) < n:
        cyc = grow_loop(rng, loop_length(rng))
        if not cyc:
            continue
        nodes = random_nodes(m, rng) if background else empty_nodes(m)
        write_loop(m, nodes, cyc, rng)
        out.append(m.encode_nodes(nodes, out_on(m, rng, cyc)))
    return out


def pool_coupled(m, rng, n):
    """``coupled``: 2–3 loops through one shared node (XOR of its two predecessors on the first two loops)."""
    out = []
    while len(out) < n:
        first = grow_loop(rng, loop_length(rng))
        if not first:
            continue
        nodes, loops = empty_nodes(m), [first]
        shared = rng.choice(first)
        for _ in range(rng.choice((1, 2))):
            used = {c for lp in loops for c in lp}
            other = grow_loop(
                rng, loop_length(rng), blocked=frozenset(used - {shared}) | {shared}, start=(shared, None)
            )
            if other:
                loops.append(other)
        if len(loops) < 2:
            continue
        for lp in loops:
            write_loop(m, nodes, lp, rng)
        # the shared node: A from the first loop's predecessor, B from the second's, XOR (both keep oscillating)
        i1, i2 = loops[0].index(shared), loops[1].index(shared)
        nodes[shared] = {"A": face(m, shared, loops[0][i1 - 1]), "B": face(m, shared, loops[1][i2 - 1]), "f": XOR,
                         "reg": 0}  # fmt: skip
        out.append(m.encode_nodes(nodes, out_on(m, rng, [c for lp in loops for c in lp])))
    return out


def pool_biased(m, rng, n):
    """``biased``: a random genome plus a random walk whose visited nodes read the node before them."""
    out = []
    for _ in range(n):
        nodes = random_nodes(m, rng)
        p = (rng.randrange(W), rng.randrange(H))
        walk = [p]
        for _ in range(rng.randint(4, 60)):
            nxt = [(p[0] + du, p[1] + dv) for du, dv in DIRS if inside((p[0] + du, p[1] + dv))]
            q = rng.choice(nxt)
            nodes[q]["A" if rng.random() < 0.5 else "B"] = face(m, q, p)
            walk.append(q)
            p = q
        out.append(m.encode_nodes(nodes, out_on(m, rng, walk[-8:])))
    return out


def mutants(rng, genomes, n, flips=3.0):
    """The genomes, then mutated copies (``flips`` expected bit flips) of them in turn up to n."""
    out = [list(g) for g in genomes][:n]
    i = 0
    while len(out) < n:
        g = genomes[i % len(genomes)]
        p = flips / len(g)
        out.append([b ^ (rng.random() < p) for b in g])
        i += 1
    return out


def run_evaluations(pattern):
    """Every evaluation of the runs matching ``pattern`` (runs/…/evaluations.jsonl)."""
    for f in sorted(glob.glob(os.path.join(ROOT, "runs", pattern, "evaluations.jsonl"))):
        for line in open(f):
            yield json.loads(line)


def pool_elites(n):
    """``elites``: best objective per (0.1-decade frequency, loop-tangle bin) over the pilot and baseline runs."""
    from bgm.recorder import hex_genome

    best = {}
    for pat in ("*_hw-slow-osc-me-*", "*_hw-slow-osc-random-*"):
        for e in run_evaluations(pat):
            f = (e.get("metrics") or {}).get("f_mean_hz") or 0
            if e["fitness"] <= 0 or f <= 0:
                continue
            key = (round(10 * math.log10(f)), int(e["measures"][1]))
            if key not in best or e["fitness"] > best[key][0]:
                best[key] = (e["fitness"], e["genome"])
    keys = sorted(best)
    if len(keys) > n:  # spread evenly over the cells
        keys = [keys[round(i * (len(keys) - 1) / (n - 1))] for i in range(n)]
    return [list(hex_genome(best[k][1])) for k in keys]


def pool_slow(rng, n):
    """``slow``: every live circuit below 1 MHz from the random baseline, with mutants up to n."""
    from bgm.recorder import hex_genome

    gs = [list(hex_genome(e["genome"])) for e in run_evaluations("*_hw-slow-osc-random-*")
          if (e.get("metrics") or {}).get("alive") and 0 < (e["metrics"].get("f_mean_hz") or 0) < 1e6]  # fmt: skip
    return mutants(rng, gs, n)


def pool_rings(rng, n):
    """``rings``: the 10 hand-built rings with mutants up to n."""
    rings = json.load(open(os.path.join(ROOT, "results", "2026-12-16_ring_oscillators", "rings.json")))["rings"]
    return mutants(rng, [r["genome"] for r in rings], n)


DEPENDS_ON_A = [f for f in range(16) if (f & 1) != (f >> 1 & 1) or (f >> 2 & 1) != (f >> 3 & 1)]
COPY_FUNCS = (BUF, INV, 0b1100, 0b0011)  # a, not a, b, not b (index a + 2b)
ROW_LENGTHS = {1: (1, 1), 2: (2, 2), 3: (4, 4), 4: (6, 8), 5: (10, 16), 6: (18, 32), 7: (34, 64)}


def pool_stratified(m, rng, n):
    """``stratified``: loops spread equally over the map's seven loop-size rows."""
    out = []
    while len(out) < n:
        row = 1 + len(out) % 7
        lo, hi = ROW_LENGTHS[row]
        nodes = empty_nodes(m)
        if row == 1:
            p = rng.choice([c for c in nodes if c != tuple(m.in_node)])  # the output cannot sit on the input node
            nodes[p] = {"A": m.code("own"), "B": m.code("0"), "f": INV, "reg": 0}
            out.append(m.encode_nodes(nodes, out_on(m, rng, [p])))
            continue
        target = 2 * rng.randint((lo + 1) // 2, hi // 2)
        cyc = grow_loop(rng, target)
        if not cyc or not lo <= len(cyc) <= hi:
            continue
        write_loop(m, nodes, cyc, rng)
        out.append(m.encode_nodes(nodes, out_on(m, rng, cyc)))
    return out


def pool_gate_loops(m, rng, n):
    """``gate_loops``: a loop of random 2-input functions (each depending on the predecessor) in a random genome."""
    out = []
    while len(out) < n:
        cyc = grow_loop(rng, loop_length(rng))
        if not cyc:
            continue
        nodes = random_nodes(m, rng)
        for i, p in enumerate(cyc):
            nodes[p] = {"A": face(m, p, cyc[i - 1]), "B": rng.randrange(8), "f": rng.choice(DEPENDS_ON_A), "reg": 0}
        out.append(m.encode_nodes(nodes, out_on(m, rng, cyc)))
    return out


def pool_sparse(m, rng, n):
    """``sparse``: random genomes with only a random share (5–100 %) of active nodes."""
    out = []
    for _ in range(n):
        share = rng.uniform(0.05, 1.0)
        nodes, rnd = empty_nodes(m), random_nodes(m, rng)
        active = [p for p in nodes if rng.random() < share and p != tuple(m.in_node)] or [(1, 0)]
        for p in active:
            nodes[p] = rnd[p]
        out.append(m.encode_nodes(nodes, out_on(m, rng, active)))
    return out


def pool_copy_heavy(m, rng, n):
    """``copy_heavy``: random genomes whose nodes mostly copy or invert one input."""
    out = []
    for _ in range(n):
        nodes = random_nodes(m, rng)
        for p in nodes:
            if rng.random() < 0.8:
                nodes[p]["f"] = rng.choice(COPY_FUNCS)
        out.append(m.encode_nodes(nodes, out_on(m, rng, list(nodes))))
    return out


def pool_self_loops(m, rng, n):
    """``self_loops``: random genomes with 1–8 nodes reading their own output."""
    out = []
    for _ in range(n):
        nodes = random_nodes(m, rng)
        cells = rng.sample(sorted(c for c in nodes if c != tuple(m.in_node)), rng.randint(1, 8))
        for p in cells:
            nodes[p] = {"A": m.code("own"), "B": rng.randrange(8), "f": rng.choice(DEPENDS_ON_A), "reg": 0}
        out.append(m.encode_nodes(nodes, out_on(m, rng, cells)))
    return out


def pool_loop_readout(m, rng, n):
    """``loop_readout``: a loop plus a random path of 1–12 processing nodes from it; output at the path's end."""
    out = []
    while len(out) < n:
        cyc = grow_loop(rng, loop_length(rng))
        if not cyc:
            continue
        nodes = empty_nodes(m)
        write_loop(m, nodes, cyc, rng)
        used, prev, path = set(cyc), rng.choice(cyc), []
        for _ in range(rng.randint(1, 12)):
            nxt = [q for q in ((prev[0] + du, prev[1] + dv) for du, dv in DIRS) if inside(q) and q not in used]
            if not nxt:
                break
            q = rng.choice(nxt)
            nodes[q] = {"A": face(m, q, prev), "B": rng.randrange(8), "f": rng.choice(DEPENDS_ON_A), "reg": 0}
            used.add(q)
            path.append(q)
            prev = q
        if not path or path[-1] == tuple(m.in_node):
            continue
        out.append(m.encode_nodes(nodes, out_on(m, rng, [path[-1]])))
    return out


GENERATORS = {
    "loops": lambda m, r, n: pool_loops(m, r, n, background=False),
    "loops_bg": lambda m, r, n: pool_loops(m, r, n, background=True),
    "coupled": pool_coupled,
    "biased": pool_biased,
    "stratified": pool_stratified,
    "gate_loops": pool_gate_loops,
    "sparse": pool_sparse,
    "copy_heavy": pool_copy_heavy,
    "self_loops": pool_self_loops,
    "loop_readout": pool_loop_readout,
}


def main() -> int:
    """Build every pool and check that each genome decodes (and, for the loop pools, that its loop is there)."""
    from bgm.descriptors.registry import largest_loop_tangle
    from bgm.recorder import genome_hex

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--set", default="study1", choices=("study1", "generators"),
                    help="study1: the seven pools of 2026-12-17 (one shared random stream, reproducible); "
                    "generators: the ten generated pools of study 2 (one random stream per pool)")  # fmt: skip
    a = ap.parse_args()
    m = mode()
    rng = random.Random(a.seed)
    if a.set == "generators":
        pools = {k: g(m, random.Random(a.seed * 1000 + i), a.n) for i, (k, g) in enumerate(GENERATORS.items())}
    else:
        pools = {
            "loops": pool_loops(m, rng, a.n, background=False),
            "loops_bg": pool_loops(m, rng, a.n, background=True),
            "coupled": pool_coupled(m, rng, a.n),
            "biased": pool_biased(m, rng, a.n),
            "elites": pool_elites(a.n),
            "rings": pool_rings(rng, a.n),
            "slow": pool_slow(rng, a.n),
        }
    os.makedirs(a.out, exist_ok=True)
    doc = {k: v.split("\n\n")[0].strip() for k, v in (x.split(":", 1) for x in __doc__.split("\n- ")[1:])}
    for name, gs in pools.items():
        tangles = [largest_loop_tangle(m.decode(g, clocked=False)) for g in gs]
        hist = {}
        for t in tangles:
            b = 0 if t == 0 else min(7, 1 + (t - 1).bit_length())
            hist[b] = hist.get(b, 0) + 1
        print(f"{name:12s} {len(gs):5d} genomes; loop-tangle bins {dict(sorted(hist.items()))}", flush=True)
        json.dump({"about": doc.get(f"``{name}``", name), "genomes": [genome_hex(g) for g in gs]},
                  open(os.path.join(a.out, f"pool_{name}.json"), "w"))  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
