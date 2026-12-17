#!/usr/bin/env python3
"""Hand-built frequency dividers behind a ring oscillator on the 8×8 clockless fabric: slow AND steady?

    .venv312/bin/python tools/studies/divider_chain.py design <out> [--seeds 8] [--iters 20000]
    .venv312/bin/python tools/studies/divider_chain.py simulate <out>          # timing simulation (no boards)
    .venv312/bin/python tools/studies/divider_chain.py measure <out> [--boards A,...,I] [--k 10]
    .venv312/bin/python tools/studies/divider_chain.py report <out>

Why (WORKLOG item 19): hand-built rings showed that the slowest steady ring of the 8×8 fabric runs at 4.3 MHz
(``results/2026-12-16_ring_oscillators``): a ring cannot be longer than 64 nodes. A frequency divider halves a
frequency with a fixed number of nodes per halving, so it reaches low frequencies with far fewer nodes than a ring
(100 kHz from a 35 MHz ring: 8–9 halvings, versus a ring of ~2,800 nodes). This tests whether dividers built from
the fabric's 2-input nodes work on the boards, and how steady their output is.

The circuit (mode ``twoin`` fabric8, own/0 inputs, pin gene, no input, clockless — the slow-oscillator search's mode;
"clock" below means only the ring's own signal passed on by copying nodes, no FPGA clock): an 8-node ring oscillator
(2 × 4 block in rows 0–1, one inverting node; ~35 MHz) drives two toggle stages (rows 2–7, one 4 × 6 box each).
Each stage is a master–slave flip-flop of 2-input NAND-type nodes with its inverted output fed back, so its output
changes once per period of its timing signal C (= the frequency of C / 2):

    master (open while C is 1):  a = ¬(C ∧ ¬S)   b = ¬(C ∧ S)    M = ¬(a ∧ Mb)   Mb = ¬(b ∧ M)
    slave  (open while C is 0):  c = ¬(¬C ∧ M)   d = ¬(¬C ∧ Mb)  S = ¬(c ∧ Sb)   Sb = ¬(d ∧ S)

(b may read a instead of S, and d may read c instead of Mb: same values.) The next stage's C is S or Sb. Every node
reads at most two neighbours (N, S, E, W), so the eight nodes cannot all sit next to what they read; ``design``
places each stage in its box by simulated annealing and connects the rest through relay nodes (copy one neighbour),
under two race rules: when C falls the slave opens and its new output must not reach a master gating node that is
still open, and when C rises the master's new output must not reach a slave gating node still open (with one node
delay of margin; relays on those data paths add margin). Unused nodes are constant 0. Result (2026-12-16): 47 of 64
nodes (16 logic, 23 relays, the ring); in simulation it divides correctly even with ±50 % node delays.

``simulate`` checks the decoded genome itself (``Mode.decode``) in an event-driven timing simulation: every node a
delay of 1.78 ns (the rings' measured delay per node) ± 15 % fixed per node and ± 3 % per transition, inertial (a
pulse shorter than the delay is swallowed), the ring starting at 0 and every other node at random; the output of
every stage must divide by 2.
``measure``: one genome per output tap (the ring and each stage's S), measured like the rings
(``ring_oscillators.py``: edge counts, 5 × 200 ms windows, every bitstream through the firmware interlock rules and
the safety mask or full pin check, one process per board, health check after each board)."""

from __future__ import annotations

import argparse
import heapq
import json
import math
import os
import random
import statistics
import subprocess
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from node_probe import gene_for  # noqa: E402
from ring_oscillators import BUF, INV, cycle, mode  # noqa: E402

W = H = 8
RING_BLOCK = (2, 4)  # rows × columns of the ring, in the corner u 0..3, v 0..1
NODE_DELAY_NS = 1.78
BOXES = (  # the box each stage is placed in, and the cells its S or Sb must reach (the next stage's clock source)
    ({(u, v) for u in range(4) for v in range(2, 8)}, {(3, v) for v in range(2, 8)}),
    ({(u, v) for u in range(4, 8) for v in range(2, 8)}, None),
)
# one stage: logic node -> its two requirements; each lists the signals that may serve it with a tag: 0 = the
# logical value, 1 = its complement, "a" / "c" = the gating node a (c) instead of S (M), see node_value
REQ = {
    "a": (("C", 0),), "b": (("C", 0),), "c": (("C", 0),), "d": (("C", 0),),
    "M": (("a", 0),), "Mb": (("b", 0),), "S": (("c", 0),), "Sb": (("d", 0),),
}  # fmt: skip
REQ2 = {
    "a": (("S", 0), ("Sb", 1)),
    "b": (("S", 0), ("Sb", 1), ("a", "a")),
    "c": (("M", 0), ("Mb", 1)),
    "d": (("Mb", 0), ("M", 1), ("c", "c")),
    "M": (("Mb", 0),),
    "Mb": (("M", 0),),
    "S": (("Sb", 0),),
    "Sb": (("S", 0),),
}
NAMES = tuple(REQ)
GATES = ("a", "b", "c", "d")  # the nodes that read the stage's timing signal (the ring, or the previous stage)
ORDER = [(n, 0) for n in GATES] + [(n, s) for n in NAMES for s in (0, 1) if not (n in GATES and s == 0)]


def node_value(name, x, y, tag):
    """Output of stage node ``name`` given its read values x (first requirement) and y (second) and the tag of the
    signal serving the second (0 / 1 polarity, "a" or "c"). b may read a instead of S: while C = 1, a = S, so
    ¬(C ∧ a) = ¬(C ∧ S), and while C = 0 both are 1; likewise d may read c (¬(¬C ∧ c) = ¬(¬C ∧ Mb)). The first
    requirement of a latch node is its own gating node, the second its partner (always read exactly)."""
    if tag in ("a", "c"):
        return not (x and y) if name == "b" else not ((not x) and y)
    y = y ^ tag
    return {
        "a": lambda: not (x and not y),
        "b": lambda: not (x and y),
        "c": lambda: not ((not x) and y),
        "d": lambda: not ((not x) and y),
        "M": lambda: not (x and y),
        "Mb": lambda: not (x and y),
        "S": lambda: not (x and y),
        "Sb": lambda: not (x and y),
    }[name]()


def ring_cells():
    """The ring's nodes in signal order (node 0 inverts)."""
    return cycle(*RING_BLOCK)


def neighbours(p):
    """The four grid neighbours of p (possibly off the grid; callers filter)."""
    return [(p[0] + du, p[1] + dv) for du, dv in ((0, 1), (0, -1), (1, 0), (-1, 0))]


def route(place, box, sources, out_cells):
    """Connect one stage placed at ``place`` {name: cell} inside ``box``; ``sources`` {cell outside the box: clock
    arrival in node delays} are the carriers of its timing signal. A requirement is met by a neighbour carrying one
    of its signals, else by the shortest path of free box cells to a carrier, which become relays (copy one
    neighbour). Returns (cost, relays {cell: (signal, source cell)}, reads {name: [(cell, signal, tag, relays)] * 2},
    clock arrivals at a, b, c, d). Cost: 3 per relay, 100 per unmet requirement, 150 if S/Sb misses ``out_cells``,
    the latest clock arrival, and 50 per node delay of a race: after the clock falls the slave opens and its new
    output must not reach a master gating node that is still open, and after it rises the master's new output must
    not reach a slave gating node that is still open (each with one node delay of margin)."""
    carr = {c: "C" for c in sources}
    arr = dict(sources)
    relays, reads, cost = {}, {n: [None, None] for n in NAMES}, 0
    for n, p in place.items():
        carr[p] = n
    for n, slot in ORDER:
        me = place[n]
        opts = dict((REQ, REQ2)[slot][n])
        q = deque(x for x in neighbours(me) if x in box or x in sources)
        prev, seen, found = {}, set(q) | {me}, None
        while q:
            p = q.popleft()
            if carr.get(p) in opts:
                found = p
                break
            if p in carr:
                continue
            for x in neighbours(p):
                if x not in seen and (x in box or x in sources):
                    seen.add(x)
                    prev[x] = p
                    q.append(x)
        if found is None:
            cost += 100
            continue
        path = [found]
        while path[-1] in prev:
            path.append(prev[path[-1]])
        sig = carr[found]
        for i in range(1, len(path)):
            relays[path[i]] = (sig, path[i - 1])
            carr[path[i]] = sig
            if sig == "C":
                arr[path[i]] = arr[path[i - 1]] + 1
        cost += 3 * (len(path) - 1)
        reads[n][slot] = (path[-1], sig, opts[sig], len(path) - 1)
    t = []
    if all(reads[g][0] and reads[g][1] for g in GATES):
        t = [arr[reads[g][0][0]] for g in GATES]
        ta, tb, tc, td = t
        da = reads["a"][1][3]  # node delays from a change of S (M) to the gating nodes' data inputs
        db = reads["b"][1][3] + (1 + da if reads["b"][1][1] == "a" else 0)
        dc = reads["c"][1][3]
        dd = reads["d"][1][3] + (1 + dc if reads["d"][1][1] == "c" else 0)
        v1 = max(ta, tb) - min(tc, td) - (1 + min(da, db))
        v2 = max(tc, td) - min(ta, tb) - (1 + min(dc, dd))
        cost += 50 * (max(0, v1) + max(0, v2)) + max(t)
    else:
        cost += 200
    if out_cells is not None and not any(place[x] in out_cells for x in ("S", "Sb")):
        cost += 150
    return cost, relays, reads, t


def place_stage(box, sources, out_cells, seed, iters):
    """Simulated annealing over the eight nodes' cells in ``box`` (moves and swaps); returns (cost, placement)."""
    rng = random.Random(seed)
    cells = sorted(box)
    place = dict(zip(NAMES, rng.sample(cells, 8)))
    cur = route(place, box, sources, out_cells)[0]
    best, best_place = cur, dict(place)
    for it in range(iters):
        new = dict(place)
        k = rng.choice(NAMES)
        if rng.random() < 0.5:
            o = rng.choice(NAMES)
            new[k], new[o] = new[o], new[k]
        else:
            used = set(new.values())
            new[k] = rng.choice([c for c in cells if c not in used])
        c = route(new, box, sources, out_cells)[0]
        temp = max(0.3, 20 * (1 - it / iters))
        if c <= cur or rng.random() < math.exp((cur - c) / temp):
            place, cur = new, c
            if c < best:
                best, best_place = c, dict(new)
    return best, best_place


def design(seeds, iters):
    """Place the stages box by box (stage 1 timed by the ring nodes next to its box, stage k by stage k−1's S or Sb
    on the box edge), keeping the best of ``seeds`` searches per stage. Returns (total cost, layout) with layout =
    {cell: ("ring", index) | ("relay", signal, source cell) | ("logic", name, stage, reads)}."""
    ring = ring_cells()
    layout = {p: ("ring", i) for i, p in enumerate(ring)}
    total = 0
    sources = None
    for k, (box, out_cells) in enumerate(BOXES):
        if sources is None:  # ring nodes touching the box; arrival = ring index (each node one delay later)
            sources = {p: i for i, p in enumerate(ring) if any(x in box for x in neighbours(p))}
        best = min((place_stage(box, sources, out_cells, 100 * k + s, iters) for s in range(seeds)),
                   key=lambda r: r[0])  # fmt: skip
        cost, place = best
        _, relays, reads, _ = route(place, box, sources, out_cells)
        total += cost
        for p, (sig, src) in relays.items():
            layout[p] = ("relay", f"{sig}{k + 1}" if sig != "C" else ("ring" if k == 0 else f"S{k}"), src)
        for n, p in place.items():
            layout[p] = ("logic", n, k, reads[n])
        nxt = [place[x] for x in ("S", "Sb") if out_cells is None or place[x] in out_cells]
        sources = {nxt[0]: 0}
    return total, layout


def truth(name, tag):
    """4-bit truth table (index a + 2b, a = the first read, b = the second) of stage node ``name``."""
    t = 0
    for a in (0, 1):
        for b in (0, 1):
            t |= int(bool(node_value(name, a, b, tag))) << (a + 2 * b)
    return t


def face(m, me, other):
    """The input code with which node ``me`` reads its neighbour ``other``."""
    d = {(0, 1): "N", (0, -1): "S", (1, 0): "E", (-1, 0): "W"}[(other[0] - me[0], other[1] - me[1])]
    return m.code(d)


def genome(m, layout, tap):
    """The genome of the layout with the output (pin gene) at cell ``tap``."""
    zero = m.code("0")
    nodes = {(u, v): {"A": zero, "B": zero, "f": 0, "reg": 0} for u in range(W) for v in range(H)}
    ring = ring_cells()
    for p, item in layout.items():
        if item[0] == "ring":
            i = item[1]
            nodes[p] = {"A": face(m, p, ring[i - 1]), "B": zero, "f": INV if i == 0 else BUF, "reg": 0}
        elif item[0] == "relay":
            nodes[p] = {"A": face(m, p, item[2]), "B": zero, "f": BUF, "reg": 0}
        else:
            _, name, k, reads = item
            (ca, _, _, _), (cb, _, tag, _) = reads
            nodes[p] = {"A": face(m, p, ca), "B": face(m, p, cb), "f": truth(name, tag), "reg": 0}
    return m.encode_nodes(nodes, gene_for(m, tap))


def simulate(ph, taps, seed, t_end_ns=4000.0, settle_ns=1000.0, zero=()):
    """Event-driven timing simulation of a decoded circuit: per-node delay 1.78 ns ± 15 % (fixed) ± 3 % (per
    transition), inertial; nodes in ``zero`` start at 0 (the ring: a configured chip starts from a known state, and a
    ring started at random can carry several waves at once), the others at random. Returns {tap: frequency in Hz
    over [settle, end]} from rising edges."""
    rng = random.Random(seed)
    keys = list(ph.nodes)
    base = {k: NODE_DELAY_NS * rng.uniform(0.85, 1.15) for k in keys}
    val = {k: 0 if k in zero else rng.randint(0, 1) for k in keys}
    readers = {k: [] for k in keys}
    for k, n in ph.nodes.items():
        for s in n.inputs:
            if s[0] == "node":
                readers[s[1]].append(k)

    def inval(s):
        return val[s[1]] if s[0] == "node" else (s[1] if s[0] == "const" else 0)

    def target(k):
        n = ph.nodes[k]
        return n.value([inval(s) for s in n.inputs])

    pending, heap, seq = {}, [], 0
    for k in keys:
        if target(k) != val[k]:
            seq += 1
            pending[k] = seq
            heapq.heappush(heap, (base[k] * rng.uniform(0.97, 1.03), seq, k))
    rises = {t: [] for t in taps}
    while heap:
        t, sq, k = heapq.heappop(heap)
        if t > t_end_ns:
            break
        if pending.get(k) != sq:
            continue  # cancelled (inertial)
        del pending[k]
        nv = target(k)
        if nv == val[k]:
            continue
        val[k] = nv
        if k in rises and nv == 1 and t > settle_ns:
            rises[k].append(t)
        for r in readers[k]:
            want = target(r)
            if want != val[r]:
                if r not in pending:
                    seq += 1
                    pending[r] = seq
                    heapq.heappush(heap, (t + base[r] * rng.uniform(0.97, 1.03), seq, r))
            elif r in pending:
                del pending[r]  # the input change was undone before the output moved: swallowed
    out = {}
    for tap, ts in rises.items():
        out[tap] = (len(ts) - 1) / ((ts[-1] - ts[0]) * 1e-9) if len(ts) >= 2 else 0.0
    return out


def taps_of(layout, stages):
    """Output taps: the ring (last ring node) and each stage's S node, with their names."""
    ring = ring_cells()
    taps = [("ring", ring[-1])]
    for p, item in layout.items():
        if item[0] == "logic" and item[1] == "S":
            taps.append((f"stage {item[2] + 1}", p))
    return sorted(taps, key=lambda t: (t[0] != "ring", t[0]))


def draw(layout):
    """Text picture of the layout (row v = 7 at the top)."""
    rows = []
    for v in range(H - 1, -1, -1):
        cells = []
        for u in range(W):
            it = layout.get((u, v))
            if it is None:
                cells.append("  .  ")
            elif it[0] == "ring":
                cells.append(f" R{it[1]:<2} ")
            elif it[0] == "relay":
                cells.append(f"~{it[1]:<4}"[:5])
            else:
                cells.append(f"{it[1]}{it[2] + 1:<3}"[:5].center(5))
        rows.append(" ".join(cells))
    return "\n".join(rows)


def cmd_design(out, seeds, iters):
    """Search a layout, check it in simulation, write circuits.json (one genome per tap) and layout.txt."""
    m = mode()
    stages = len(BOXES)
    cost, layout = design(seeds, iters)
    pic = draw(layout)
    relays = sum(1 for it in layout.values() if it[0] == "relay")
    print(pic)
    print(f"cost {cost}, relays {relays}, cells used {len(layout)} of 64")
    if cost >= 100:
        raise SystemExit("not routable: more search iterations, another seed or fewer stages")
    os.makedirs(out, exist_ok=True)
    taps = taps_of(layout, stages)
    circuits = [{"name": name, "tap": list(p), "genome": genome(m, layout, p)} for name, p in taps]
    for c in circuits:  # the genome decodes to the intended output
        assert tuple(m.decode(c["genome"], clocked=False).outputs["out"][1]) == tuple(c["tap"]), c["name"]
    record = {"stages": stages, "seeds": seeds, "cost": cost, "circuits": circuits,
              "layout": [[p, it] for p, it in layout.items()]}  # fmt: skip
    json.dump(record, open(os.path.join(out, "circuits.json"), "w"))
    open(os.path.join(out, "layout.txt"), "w").write(
        pic + f"\n\nR0..R7 ring (R0 inverts); a b M Mb c d S Sb + stage number: the toggle stages; ~X: relay of "
        f"signal X; . constant 0. Cost {cost}, {relays} relays, {len(layout)} of 64 cells.\n"
    )
    cmd_simulate(out)


def cmd_simulate(out, seeds=20):
    """Timing simulation of the decoded genome (all taps watched at once): frequency of each tap per seed, and the
    ratio to the previous tap (2.0 = a working halving)."""
    m = mode()
    d = json.load(open(os.path.join(out, "circuits.json")))
    ph = m.decode(d["circuits"][0]["genome"], clocked=False)
    taps = [(c["name"], tuple(c["tap"])) for c in d["circuits"]]
    lines, ok = [], True
    for s in range(seeds):
        f = simulate(ph, [p for _, p in taps], s, zero=set(ring_cells()))
        fs = [f[p] for _, p in taps]
        ratios = [fs[i - 1] / fs[i] if fs[i] else float("inf") for i in range(1, len(fs))]
        good = all(abs(r - 2) < 0.02 for r in ratios)
        ok &= good
        verdict = "  OK" if good else "  WRONG (ratios " + ", ".join(f"{r:.2f}" for r in ratios) + ")"
        lines.append(f"seed {s:2d}: " + "  ".join(f"{n} {x / 1e6:6.3f} MHz" for (n, _), x in zip(taps, fs)) + verdict)
    text = "\n".join(lines) + f"\n{'all' if ok else 'NOT all'} {seeds} seeds divide by 2 at every stage\n"
    open(os.path.join(out, "simulation.txt"), "w").write(text)
    print(text)
    return ok


def cmd_measure(out, boards, k):
    """Measure every tap genome k times on every board (ring_oscillators.py's measurement, one process per board)."""
    procs = [subprocess.Popen([sys.executable, os.path.join(HERE, "ring_oscillators.py"), "measure-one", out,
                               "--boards", b, "--k", str(k), "--circuits", "circuits.json"], cwd=ROOT)
             for b in boards]  # fmt: skip
    print("boards finished, exit codes", [p.wait() for p in procs])


def cmd_report(out):
    """Per tap and board: median frequency, window-to-window spread, ratio to the previous tap; RESULTS.md and
    dividers.png."""
    import glob

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    d = json.load(open(os.path.join(out, "circuits.json")))
    names = [c["name"] for c in d["circuits"]]
    rows = [json.loads(x) for f in sorted(glob.glob(os.path.join(out, "measurements_*.jsonl"))) for x in open(f)]
    boards = sorted({r["board"] for r in rows})
    stat = {}
    for b in boards:
        for n in names:
            fs = [r["freqs_hz"] for r in rows if r["board"] == b and r["name"] == n]
            means = [statistics.mean(f) if all(f) else 0.0 for f in fs]
            spreads = [max(f) / min(f) - 1 for f in fs if all(f)]
            stat[(b, n)] = {"f": statistics.median(means) if means else 0.0,
                            "spread": statistics.median(spreads) if spreads else float("inf"),
                            "dead": sum(1 for f in fs if not all(f)), "n": len(fs)}  # fmt: skip
    lines = ["# Frequency dividers behind an 8-node ring: frequency, steadiness and division ratio per tap", "",
             "Median over the repeats: mean frequency of the 5 windows / window-to-window spread (max/min − 1) / ratio "
             "to the previous tap (2 = a working halving).", "",
             "| Tap | " + " | ".join(boards) + " |", "|---|" + "---|" * len(boards)]  # fmt: skip
    for i, n in enumerate(names):
        cells = []
        for b in boards:
            s = stat[(b, n)]
            if s["dead"] == s["n"]:
                cells.append("dead")
                continue
            r = stat[(b, names[i - 1])]["f"] / s["f"] if i and s["f"] else None
            cells.append(f"{s['f'] / 1e6:.3g} MHz / {100 * s['spread']:.2g} %" + (f" / ÷{r:.2f}" if r else ""))
        lines.append(f"| {n} | " + " | ".join(cells) + " |")
    open(os.path.join(out, "RESULTS.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), dpi=150)
    xs = list(range(len(names)))
    for b in boards:
        hi = b in ("C", "E")
        kw = {"lw": 2 if hi else 1.2, "color": {"C": "#EB6834", "E": "#2A78D6"}.get(b, "#9AA3B2"), "marker": "o",
              "ms": 4}  # fmt: skip
        ok = [i for i in xs if stat[(b, names[i])]["f"] > 0]
        axes[0].plot(ok, [stat[(b, names[i])]["f"] / 1e6 for i in ok], **kw)
        axes[1].plot(ok, [100 * stat[(b, names[i])]["spread"] for i in ok], **kw)
    f0 = statistics.median(stat[(b, names[0])]["f"] for b in boards) / 1e6
    axes[0].plot(xs, [f0 / 2**i for i in xs], ls="--", color="#5F6878", lw=1)
    axes[0].text(xs[-1], f0 / 2 ** xs[-1] * 0.55, "dashed: ring ÷ 2 per stage", ha="right", fontsize=9, color="#5F6878")
    from matplotlib.lines import Line2D

    axes[1].legend(handles=[Line2D([], [], color=c, lw=2, label=lab) for c, lab in
                            (("#EB6834", "board C"), ("#2A78D6", "board E"), ("#9AA3B2", "other boards"))],
                   frameon=False, fontsize=9)  # fmt: skip
    for ax, yl, ticks, lim in ((axes[0], "frequency (MHz)", (2, 5, 10, 20, 50), (1.5, 60)),
                               (axes[1], "window-to-window spread (%)", (0.01, 0.1, 1, 10), (0.005, 10))):  # fmt: skip
        ax.set_xticks(xs, names)
        ax.set_xlabel("output tap")
        ax.set_ylabel(yl)
        ax.set_yscale("log")
        ax.set_yticks(ticks, [f"{t:g}" for t in ticks])
        ax.minorticks_off()
        ax.set_ylim(*lim)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "dividers.png"))


def main() -> int:
    """Design, simulate, measure or report."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("design", "simulate", "measure", "report"))
    ap.add_argument("out")
    ap.add_argument("--seeds", type=int, default=8, help="searches per stage (the best is kept)")
    ap.add_argument("--iters", type=int, default=20000, help="annealing steps per search")
    ap.add_argument("--boards", default="all", help="board letters, or all = every board not removed")
    ap.add_argument("--k", type=int, default=10)
    a = ap.parse_args()
    if a.what == "design":
        cmd_design(a.out, a.seeds, a.iters)
    elif a.what == "simulate":
        return 0 if cmd_simulate(a.out) else 1
    elif a.what == "measure":
        from bgm.config.lab import expand_names

        cmd_measure(a.out, expand_names(a.boards.split(",")), a.k)
    else:
        cmd_report(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
