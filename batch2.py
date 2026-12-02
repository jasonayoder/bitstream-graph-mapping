#!/usr/bin/env python3
"""
batch2.py - second batch of hardware-checkable graphs for the CURRENT pulsecount firmware.

Every graph is clocked digital logic (registered nodes; combinational nodes form a DAG), placed
in a compact block of mutually adjacent tiles, and its output node is routed over spans to FPGA
pin 27. Predictions come from an exact cycle model of the GRAPH (state = all register values;
run until the state repeats; rising edges of the output per period). The model is cross-checked
against pin-level simulation of the icebox_vlog netlist of the packed bitstream.

Tests
  modN_*     modulo-N counter + toggle output             -> 48e6 / (2N)
  pulseN50   1-clock pulse every 50 clocks (21 ns wide)   -> 48e6 / 50   (narrow-pulse check)
  fn_*       two rings (periods 8 and 14) -> AND/OR/XOR/NAND node (function test; also a
             LUT-only mutation series)
  mut_*      mutation pairs: ring10 vs one rewired edge (ring7) vs one added node (ring11)
  lfsr5_*    5-bit XNOR LFSRs, maximal and non-maximal taps
  rand_*     small random registered graphs with short periods
  place_*    the same modN(12) counter at four places on the chip (placement sweep)

Writes build/batch2/manifest.json (for pulse_run.py) and BATCH2.md.
Pass band on hardware: [-0.1 %, 0 %] of prediction, +/- (3 + rising edges per output period).
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import graph_asc as G           # noqa: E402
import pulse_test as P          # noqa: E402
import span_route as S          # noqa: E402

OUT = os.path.join(HERE, "build", "batch2")
os.makedirs(OUT, exist_ok=True)
S.OUT = OUT
CLK = 48_000_000
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


lut = P.lut


# ------------------------------------------------------------------ exact graph model
def predict(graph, out, max_cycles=200_000):
    """Exact cycle model. Registers start at 0. Returns (prefix, period, edges_per_period)."""
    comb = [n for n in graph if not graph[n]["dff"]]
    order, done = [], set(n for n in graph if graph[n]["dff"])
    while len(order) < len(comb):
        progressed = False
        for n in comb:
            if n not in done and all(s in done for s in graph[n]["inputs"]):
                order.append(n)
                done.add(n)
                progressed = True
        assert progressed, "combinational loop"
    regs = [n for n in graph if graph[n]["dff"]]
    state = {n: 0 for n in regs}

    def evaluate(st):
        val = dict(st)
        for n in order:
            ins = [val[s] for s in graph[n]["inputs"]]
            idx = sum(b << i for i, b in enumerate(ins))
            val[n] = (graph[n]["lut"] >> idx) & 1
        nxt = {}
        for n in regs:
            ins = [val[s] for s in graph[n]["inputs"]]
            idx = sum(b << i for i, b in enumerate(ins))
            nxt[n] = (graph[n]["lut"] >> idx) & 1
        return val, nxt

    seen, outs = {}, []
    for c in range(max_cycles):
        key = tuple(state[n] for n in regs)
        if key in seen:
            start = seen[key]
            seq = outs[start:]
            period = len(seq)
            edges = sum(1 for i in range(period) if seq[i] == 1 and seq[i - 1] == 0)
            return start, period, edges
        seen[key] = c
        val, state = evaluate(state)
        outs.append(val[out])
    raise RuntimeError("no period found")


# ------------------------------------------------------------------ graph builders
def block_slots(x, y, w=2, h=2):
    return [(x + dx, y + dy, lc) for dy in range(h) for dx in range(w) for lc in range(8)]


def place_in_block(graph, x, y, w=2, h=2, seed=0):
    """Place nodes in a w x h block of tiles (all mutually adjacent for w,h <= 2)."""
    slots = block_slots(x, y, w, h)
    rnd = random.Random(seed)
    for attempt in range(40):
        rnd.shuffle(slots)
        pos = {n: slots[i] for i, n in enumerate(graph)}
        try:
            template = P.make_template()
            G.compile_graph(graph, template, pos)
            return pos
        except G.RouteError:
            continue
    raise RuntimeError("could not place/route block")


def modn_counter(N, prefix="c", pulse=False):
    """Synchronous modulo-N counter (k = bits) with a registered toggle (or pulse) output.
    Carries and the wrap detector are LUT trees of depth <= 2."""
    k = max(1, (N - 1).bit_length())
    g = {}
    b = [f"{prefix}b{i}" for i in range(k)]
    # wrap detector w = (count == N-1): AND of literals, grouped by 4
    target = N - 1
    lits = list(range(k))
    groups = [lits[i:i + 4] for i in range(0, k, 4)]
    gnames = []
    for gi, grp in enumerate(groups):
        n = f"{prefix}w{gi}"
        tbits = [(target >> i) & 1 for i in grp]
        g[n] = {"dff": False, "inputs": [b[i] for i in grp],
                "lut": lut(lambda *v, tb=tbits: int(all(x == t for x, t in zip(v, tb))), len(grp))}
        gnames.append(n)
    if len(gnames) == 1:
        w = gnames[0]
    else:
        w = f"{prefix}w"
        g[w] = {"dff": False, "inputs": gnames, "lut": lut(lambda *v: int(all(v)), len(gnames))}
    # carries: c_i = AND(b_0..b_{i-1}); c_0 = 1 (implicit)
    carry = {}
    for i in range(1, k):
        src = b[:i]
        if len(src) <= 4:
            n = f"{prefix}k{i}"
            g[n] = {"dff": False, "inputs": src, "lut": lut(lambda *v: int(all(v)), len(src))}
        else:
            n = f"{prefix}k{i}"
            g[n] = {"dff": False, "inputs": [carry[4]] + src[4:],
                    "lut": lut(lambda *v: int(all(v)), 1 + len(src[4:]))}
        carry[i] = n
    for i in range(k):
        if i == 0:
            g[b[0]] = {"dff": True, "inputs": [b[0], w], "lut": lut(lambda q, ww: 0 if ww else 1 - q, 2)}
        else:
            g[b[i]] = {"dff": True, "inputs": [b[i], carry[i], w],
                       "lut": lut(lambda q, c, ww: 0 if ww else q ^ c, 3)}
    o = f"{prefix}o"
    if pulse:
        g[o] = {"dff": True, "inputs": [w], "lut": lut(lambda ww: ww, 1)}
    else:
        g[o] = {"dff": True, "inputs": [o, w], "lut": lut(lambda q, ww: q ^ ww, 2)}
    return g, o


def ring(m, prefix):
    g = {}
    for i in range(m):
        n = f"{prefix}{i}"
        if i == 0:
            g[n] = {"dff": True, "inputs": [f"{prefix}{m - 1}"], "lut": lut(lambda a: 1 - a, 1)}
        else:
            g[n] = {"dff": True, "inputs": [f"{prefix}{i - 1}"], "lut": lut(lambda a: a, 1)}
    return g, f"{prefix}{m - 1}"


def two_ring_function(fn, name):
    ga, oa = ring(4, f"{name}a")
    gb, ob = ring(7, f"{name}b")
    g = {**ga, **gb}
    o = f"{name}o"
    g[o] = {"dff": True, "inputs": [oa, ob], "lut": lut(fn, 2)}
    return g, o


def lfsr5(taps, name):
    """5-bit XNOR Fibonacci LFSR; taps are 1-based bit positions."""
    g = {}
    fb = f"{name}fb"
    g[fb] = {"dff": False, "inputs": [f"{name}{t - 1}" for t in taps],
             "lut": lut(lambda *v: 1 - (sum(v) & 1), len(taps))}
    for i in range(5):
        src = fb if i == 0 else f"{name}{i - 1}"
        g[f"{name}{i}"] = {"dff": True, "inputs": [src], "lut": lut(lambda a: a, 1)}
    return g, f"{name}4"


def random_graph(n, seed, name):
    rnd = random.Random(seed)
    g = {}
    names = [f"{name}{i}" for i in range(n)]
    for nm in names:
        k = rnd.randint(1, 3)
        ins = rnd.sample(names, k)
        g[nm] = {"dff": True, "inputs": ins, "lut": G.random_lut(k, rnd)}
    return g, names[-1]


# ------------------------------------------------------------------ build / verify one test
def build_test(name, graph, out, block, seed=0):
    x, y = block
    pos = place_in_block(graph, x, y, seed=seed)
    prefix, period, edges = predict(graph, out)
    pred = CLK * edges / period
    ic, phys, routes, graph_, pos_ = S.build_design(name, [(graph, pos, out, "27")], {})
    binf, rt = S.finish(name, ic)
    dec, cont, stray, mism = S.checks(name, rt, phys, pos_, graph_, routes)
    cycles = prefix + 3 * period + 40
    edges_sim = S.pin_rates(f"{OUT}/{name}_rt.asc", ["27"], cycles, name)["27"]
    # simulated rising edges per period, after the start-up prefix (+ registered output delay)
    after = [c for c in edges_sim if c >= prefix + 5]
    sim_rate = None
    if len(after) >= 2:
        span = period * ((after[-1] - after[0]) // period) if period else 0
        e = sum(1 for c in after if after[0] <= c < after[0] + span)
        sim_rate = CLK * e / span if span else None
    if edges == 0:
        sim_rate = 0.0 if not after else None
    size_ok = os.path.getsize(binf) == P.SIZE
    ok = (dec and cont == 0 and stray == 0 and mism == 0 and size_ok and sim_rate is not None
          and abs(sim_rate - pred) < 1e-6 and edges > 0)
    rec = {"name": name, "bin": binf, "predicted_pulses_per_s": pred, "pass": ok,
           "period_cycles": period, "edges_per_period": edges, "prefix_cycles": prefix,
           "slack_counts": 3 + edges, "nodes": len(graph), "route_switches": len(routes["27"])}
    say(f"| {name} | {len(graph)} | {period} | {edges} | {len(routes['27'])} | {dec} | {cont} | {stray} | "
        f"{mism} | {pred:,.2f} | {sim_rate if sim_rate is None else f'{sim_rate:,.2f}'} | {'PASS' if ok else 'FAIL'} |")
    return rec


if __name__ == "__main__":
    say("# Batch 2: graphs for the current pulsecount firmware (offline verification)")
    say()
    say("| test | nodes | period (clocks) | edges/period | route switches | decompile | contention | stray spans | "
        "node-sim mismatches | predicted pulses/s | simulated pulses/s | result |")
    say("|---|---|---|---|---|---|---|---|---|---|---|---|")
    tests = []
    blocks = iter([(2, 3), (8, 4), (10, 9), (13, 14), (15, 20), (21, 6), (22, 14), (3, 22), (9, 26), (14, 3),
                   (16, 9), (20, 25), (2, 12), (11, 21), (7, 17), (22, 2), (12, 27), (3, 27), (16, 27), (21, 19)])
    for N in (5, 12, 50, 63):
        g, o = modn_counter(N, prefix=f"m{N}_")
        tests.append(build_test(f"mod{N}", g, o, next(blocks)))
    g, o = modn_counter(50, prefix="p50_", pulse=True)
    tests.append(build_test("pulseN50", g, o, next(blocks)))
    for fname, fn in [("and", lambda a, b: a & b), ("or", lambda a, b: a | b),
                      ("xor", lambda a, b: a ^ b), ("nand", lambda a, b: 1 - (a & b))]:
        g, o = two_ring_function(fn, f"f{fname}_")
        tests.append(build_test(f"fn_{fname}", g, o, next(blocks)))
    # mutation pairs on a 10-node ring
    g, o = ring(10, "r10_")
    tests.append(build_test("mut_ring10", g, o, next(blocks)))
    g2 = {k: dict(v) for k, v in g.items()}
    g2["r10_0"] = {"dff": True, "inputs": ["r10_6"], "lut": lut(lambda a: 1 - a, 1)}   # rewire one edge
    tests.append(build_test("mut_rewire_ring7", g2, "r10_6", next(blocks)))
    g3, o3 = ring(11, "r11_")                                                         # one node added
    tests.append(build_test("mut_add_ring11", g3, o3, next(blocks)))
    for taps, nm in [((5, 3), "lfsr5_max"), ((5, 4, 3, 2), "lfsr5_alt")]:
        g, o = lfsr5(taps, f"{nm}_")
        tests.append(build_test(nm, g, o, next(blocks)))
    # small random registered graphs with short, non-trivial periods
    found, seed = 0, 0
    while found < 3 and seed < 500:
        g, o = random_graph(10, seed, f"rg{seed}_")
        seed += 1
        try:
            pre, per, e = predict(g, o, max_cycles=5000)
        except RuntimeError:
            continue
        if 6 <= per <= 2000 and e >= 1:
            tests.append(build_test(f"rand_s{seed - 1}", g, o, next(blocks)))
            found += 1
    # placement sweep: identical counter at four places
    for i, blk in enumerate([(2, 2), (22, 27), (12, 15), (3, 28)]):
        g, o = modn_counter(12, prefix=f"pl{i}_")
        tests.append(build_test(f"place_mod12_{blk[0]}_{blk[1]}", g, o, blk))
    json.dump(tests, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    say()
    say(f"All pass offline: {all(t['pass'] for t in tests)} ({sum(t['pass'] for t in tests)}/{len(tests)})")
    open(os.path.join(HERE, "BATCH2.md"), "w").write("\n".join(MD) + "\n")
