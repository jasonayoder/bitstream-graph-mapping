#!/usr/bin/env python3
"""
Digital-task fabric on hardware (docs/17): the user's fabric contract on the iCE40, built on mode 1
(tone/twoin.py). 8 x 8 grid of 2-input LUT tiles (inputs N/E/S/W, optional register), tile (0,0) = the
clamped input tile fed from pin 26, output fixed at the far corner (rows-1, cols-1) -> pin 27 (W3 arm).

Layout: logical (u, v) -> tile (17 - u, 30 - v): (0,0) at (17,30) (reached directly by pin 26),
far corner (7,7) at (10,23). Streams are cycle-synchronous (firmware state `stream`, stepped clock):
input bit t is applied before rising edge t, the output is read after edge t (Step(): settle, register,
settle). Start state: zero (state after configuration), episodes back to back (decision Q-c).
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import twoin as T2            # noqa: E402

OUT_DIR = os.path.join(ROOT, "build", "fabric")
GENOME_BITS = T2.BITS_PER_NODE


def config(n=8):
    return T2.Config(cols=[17 - u for u in range(n)], rows=[30 - v for v in range(n)],
                     in_node=(0, 0), out_node=(n - 1, n - 1), clamp_input=True, buf_lc=7, node_lc=0)


def use_out_dir():
    T2.OUT_DIR = OUT_DIR
    os.makedirs(OUT_DIR, exist_ok=True)


# ------------------------------------------------------------------ Step() model
def simulate_stream(cfg, genome, bits, settle_iters=400):
    """Per cycle t: input = bits[t]; settle; every registered node takes its next value from the same
    snapshot (rising edge t); settle; read the output node. Registers start at 0. Returns (outs, converged)."""
    nodes = T2.effective_nodes(cfg, genome)
    faces = {p: T2.face_sources(cfg, *p) for p in nodes}
    regs = {p: 0 for p, n in nodes.items() if n["reg"]}
    val = {p: 0 for p in nodes}
    conv = True

    def ins(p, x):
        n, fs = nodes[p], faces[p]
        def get(d):
            s = fs[d]
            if s is None:
                return cfg.edge_const
            if s[0] == "input":
                return x
            return val[s[1]]
        return get(T2.DIRS[n["A"]]), get(T2.DIRS[n["B"]])

    def settle(x):
        nonlocal conv
        for _ in range(settle_iters):
            ch = False
            for p, n in nodes.items():
                nv = regs[p] if p in regs else T2.node_value(n, *ins(p, x))
                if nv != val[p]:
                    val[p], ch = nv, True
            if not ch:
                return
        conv = False

    outs = []
    for x in bits:
        settle(x)
        nxt = {p: T2.node_value(nodes[p], *ins(p, x)) for p in regs}
        regs.update(nxt)
        settle(x)
        outs.append(val[cfg.out_node])
    return outs, conv


# ------------------------------------------------------------------ task: delay line
def markov_stream(n, rnd, p_switch=0.25):
    x = [int(rnd.random() < 0.5)]
    for _ in range(n - 1):
        x.append(1 - x[-1] if rnd.random() < p_switch else x[-1])
    return x


def delay_line_corpus(seed, episodes, cycles=128):
    rnd = random.Random(seed)
    return [markov_stream(cycles, rnd) for _ in range(episodes)]


def balanced_accuracy(pairs):
    """pairs: [(target, output)] -> 0.5 * (TPR + TNR); a class with no samples counts 0.5."""
    tp = sum(1 for t, o in pairs if t == 1 and o == 1)
    p = sum(1 for t, _ in pairs if t == 1)
    tn = sum(1 for t, o in pairs if t == 0 and o == 0)
    n = sum(1 for t, _ in pairs if t == 0)
    return 0.5 * ((tp / p if p else 0.5) + (tn / n if n else 0.5))


def score_delay(episodes, outs_concat, d=8):
    """episodes: list of bit lists (played back to back); outs_concat: sampled output per cycle.
    Scored cycles: t >= d within each episode (zero start, state carries between episodes)."""
    pairs, k = [], 0
    for ep in episodes:
        o = outs_concat[k:k + len(ep)]
        k += len(ep)
        pairs += [(ep[t - d], o[t]) for t in range(d, len(ep))]
    return balanced_accuracy(pairs)


# ------------------------------------------------------------------ reference circuits
def path_row0_lastcol(cfg):
    n = cfg.W
    return [(u, 0) for u in range(n)] + [(n - 1, v) for v in range(1, n)]


def delay_reference(cfg, d=8):
    """Path along row 0 and the last column; the first d+1 tiles after the input tile registered."""
    path = path_row0_lastcol(cfg)
    nodes = {(u, v): {"A": 0, "B": 0, "f": 0, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    for i in range(1, len(path)):
        prev, p = path[i - 1], path[i]
        dd = (prev[0] - p[0], prev[1] - p[1])
        face = {v: k for k, v in T2.DV.items()}[dd]
        nodes[p] = {"A": T2.DIRS.index(face), "B": T2.DIRS.index(face), "f": T2.BUF, "reg": int(i <= d + 1)}
    return T2.encode(cfg, nodes)


def constant_genome(cfg, value):
    nodes = {(u, v): {"A": 0, "B": 0, "f": 0b1111 if value else 0, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    return T2.encode(cfg, nodes)
