#!/usr/bin/env python3
"""
batch3.py - multi-output graph bitstreams for the pulsecount_v2 firmware (all 10 shared FPGA pins).

Each design drives all 10 RP2350-shared FPGA pins at once. Every pin is predicted from the exact
graph cycle model (batch2.predict) and cross-checked against pin-level simulation of the packed
bitstream (icebox_vlog + yosys sim), plus the usual decompile / contention / stray-span / node-sim
checks. Nothing here touches hardware.

Designs
  b3_mixed       10 different graphs, one per pin (counters, pulse, functions, LFSRs, random, ring)
  b3_mut_lut     b3_mixed with ONE LUT changed (fn_and output AND -> OR); same placement
  b3_mut_edge    b3_mixed with ONE edge rewired (ring10: node 0 fed from node 6 instead of 9)
  b3_shared_fn   ONE graph: two rings (periods 8, 14) shared by 8 function nodes; 10 outputs
  b3_shared_div  ONE pipelined divider chain; stages t1..t10 go to 10 pins (12 MHz .. 23 kHz)
For the two mutants the bit differences against b3_mixed are counted per tile, and the model
predicts which pins change.

Writes build/batch3/manifest.json and BATCH3.md.
Hardware pass rule (later, pulsecount_v2 exact window): |measured - pred| <= 1e-4 * pred + 3 + edges/period.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import batch2 as B              # noqa: E402
import graph_asc as G           # noqa: E402
import pulse_test as P          # noqa: E402
import span_route as S          # noqa: E402

OUT = os.path.join(HERE, "build", "batch3")
os.makedirs(OUT, exist_ok=True)
S.OUT = OUT
CLK = 48_000_000
PINS = S.CANDIDATE_PINS                       # ["27","18","19","20","21","23","25","26","9","11"]
FPGA_TO_GPIO = {27: 20, 18: 27, 19: 23, 20: 22, 21: 26, 23: 25, 25: 30, 26: 24, 9: 28, 11: 29}
lut = P.lut
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


def sim_rate(rises, prefix, period):
    """Rising-edge rate from pin simulation, after the start-up prefix (batch2's rule)."""
    after = [c for c in rises if c >= prefix + 5]
    if len(after) < 2:
        return 0.0 if not after else None
    span = period * ((after[-1] - after[0]) // period) if period else 0
    e = sum(1 for c in after if after[0] <= c < after[0] + span)
    return CLK * e / span if span else None


def build_multi(name, parts, io_bits):
    """parts: list of (label, graph, pos, out_node, pin). Graphs may be shared between parts."""
    merged = {}
    for _, g2, _, _, _ in parts:
        merged.update(g2)
    preds = {}
    for label, g, pos, out, pin in parts:
        # model only the output's fan-in cone: the whole design's state period would be the LCM of
        # all subgraph periods (too long), but a pin depends only on the nodes that reach it
        cone, todo = set(), [out]
        while todo:
            n = todo.pop()
            if n not in cone:
                cone.add(n)
                todo.extend(merged[n]["inputs"])
        prefix, period, edges = B.predict({n: merged[n] for n in cone}, out)
        preds[pin] = (label, out, prefix, period, edges, CLK * edges / period)
    ic, phys, routes, graph, pos = S.build_design(name, [(g, p, o, pin) for _, g, p, o, pin in parts], io_bits)
    binf, rt = S.finish(name, ic)
    dec, cont, stray, mism = S.checks(name, rt, phys, pos, graph, routes)
    cycles = max(pr[2] + 3 * pr[3] for pr in preds.values()) + 40
    rises = S.pin_rates(f"{OUT}/{name}_rt.asc", [p for *_, p in parts], cycles, name)
    size_ok = os.path.getsize(binf) == P.SIZE
    design_ok = dec and cont == 0 and stray == 0 and mism == 0 and size_ok
    say(f"### {name}")
    say(f"nodes {len(graph)}, decompile {dec}, contention {cont}, stray spans {stray}, node-sim mismatches "
        f"{mism}, size {os.path.getsize(binf)} -> {'OK' if design_ok else 'FAIL'}")
    say()
    say("| FPGA pin | GPIO | graph / output node | period (clocks) | edges/period | route sw | predicted /s | simulated /s | ok |")
    say("|---|---|---|---|---|---|---|---|---|")
    pins_out, all_ok = [], design_ok
    for label, g, p, out, pin in parts:
        lab, o, prefix, period, edges, pred = preds[pin]
        sim = sim_rate(rises[pin], prefix, period)
        ok = sim is not None and abs(sim - pred) < 1e-6 and edges > 0
        all_ok &= ok
        say(f"| {pin} | {FPGA_TO_GPIO[int(pin)]} | {lab} / `{o}` | {period} | {edges} | {len(routes[pin])} | "
            f"{pred:,.2f} | {'-' if sim is None else f'{sim:,.2f}'} | {'PASS' if ok else 'FAIL'} |")
        pins_out.append({"pin": pin, "gpio": FPGA_TO_GPIO[int(pin)], "label": lab, "out": o,
                         "period_cycles": period, "edges_per_period": edges, "prefix_cycles": prefix,
                         "predicted_pulses_per_s": pred, "simulated": sim, "slack_counts": 3 + edges})
    rates = sorted(r["predicted_pulses_per_s"] for r in pins_out)
    close = [(a, b) for a, b in zip(rates, rates[1:]) if b - a < 0.01 * b]
    say()
    say(f"{name}: {'PASS' if all_ok else 'FAIL'}; distinct rates (>1 % apart): "
        f"{'yes' if not close else f'no, {len(close)} close pair(s)'}")
    say()
    return {"name": name, "bin": binf, "pass": all_ok, "pins": pins_out}, pos


def asc_bits(path):
    """{(kind, x, y): [row strings]} from an .asc file."""
    tiles, cur = {}, None
    for line in open(path):
        line = line.strip()
        if line.startswith((".logic_tile", ".io_tile", ".ramb_tile", ".ramt_tile")):
            k, x, y = line.split()[:3]
            cur = (k[1:], int(x), int(y))
            tiles[cur] = []
        elif line.startswith("."):
            cur = None
        elif cur is not None and line:
            tiles[cur].append(line)
    return tiles


def bit_diff(a_name, b_name):
    a, b = asc_bits(f"{OUT}/{a_name}_rt.asc"), asc_bits(f"{OUT}/{b_name}_rt.asc")
    per_tile = {}
    for t in set(a) | set(b):
        ra, rb = a.get(t, []), b.get(t, [])
        n = sum(ca != cb for x, y in zip(ra, rb) for ca, cb in zip(x, y))
        if n:
            per_tile[t] = n
    return per_tile


def divider_chain(n, pre):
    """Pipelined divide-by-2 chain (model-checked: t_i rate = 48 MHz / 2^(i+1))."""
    g = {f"{pre}t0": {"dff": True, "inputs": [f"{pre}t0"], "lut": lut(lambda q: 1 - q, 1)}}
    for i in range(1, n):
        if i == 1:
            g[f"{pre}p1"] = {"dff": True, "inputs": [f"{pre}t0"], "lut": lut(lambda a: a, 1)}
        else:
            g[f"{pre}p{i}"] = {"dff": True, "inputs": [f"{pre}p{i - 1}", f"{pre}t{i - 1}"],
                               "lut": lut(lambda p, t: p & t, 2)}
        g[f"{pre}t{i}"] = {"dff": True, "inputs": [f"{pre}t{i}", f"{pre}p{i}"], "lut": lut(lambda q, p: q ^ p, 2)}
    return g


def place(graph, block, seed=0):
    return B.place_in_block(graph, block[0], block[1], seed=seed)


if __name__ == "__main__":
    say("# Batch 3: multi-output graph bitstreams (offline verification)")
    say()
    say("All 10 shared FPGA pins are driven in every design. GPIO = the RP2350 pin that counts it")
    say("(measured map, docs/03). Predictions: exact graph cycle model; simulated: pin-level simulation")
    say("of the packed bitstream.")
    say()
    io_bits = S.learn_output_io_bits(PINS)
    blocks = [(2, 3), (8, 4), (10, 9), (13, 14), (15, 20), (21, 6), (22, 14), (3, 22), (9, 26), (14, 3)]
    manifest = []

    # ---------------------------------------------------------------- b3_mixed
    subs = []
    g, o = B.modn_counter(5, prefix="m5_");            subs.append(("mod5", g, o))
    g, o = B.modn_counter(12, prefix="m12_");          subs.append(("mod12", g, o))
    g, o = B.modn_counter(63, prefix="m63_");          subs.append(("mod63", g, o))
    g, o = B.modn_counter(50, prefix="p50_", pulse=True); subs.append(("pulseN50", g, o))
    g, o = B.two_ring_function(lambda a, b: a & b, "fand_"); subs.append(("fn_and", g, o))
    g, o = B.two_ring_function(lambda a, b: a ^ b, "fxor_"); subs.append(("fn_xor", g, o))
    g, o = B.lfsr5((5, 3), "lmax_");                   subs.append(("lfsr5_max", g, o))
    g, o = B.lfsr5((5, 4, 2), "lalt_");                subs.append(("lfsr5_p30", g, o))   # period 30 (batch 2's (5,4,3,2) is maximal too)
    seed = 0
    while True:                                        # same selection rule as batch 2
        g, o = B.random_graph(10, seed, f"rg{seed}_")
        seed += 1
        try:
            pre, per, e = B.predict(g, o, max_cycles=5000)
        except RuntimeError:
            continue
        if 6 <= per <= 2000 and e >= 1:
            subs.append((f"rand_s{seed - 1}", g, o))
            break
    g, o = B.ring(10, "r10_");                         subs.append(("ring10", g, o))
    positions = [place(g, blocks[i]) for i, (_, g, _) in enumerate(subs)]
    parts = [(lab, g, positions[i], o, PINS[i]) for i, (lab, g, o) in enumerate(subs)]
    rec, _ = build_multi("b3_mixed", parts, io_bits)
    manifest.append(rec)
    base = {r["pin"]: r["predicted_pulses_per_s"] for r in rec["pins"]}

    # ---------------------------------------------------------------- mutants (same placement)
    for mname, idx, mutate, what in [
        ("b3_mut_lut", 4, lambda g: g.__setitem__("fand_o", {**g["fand_o"], "lut": lut(lambda a, b: a, 2)}),
         "fn_and output LUT: AND -> pass input A (one LUT; AND -> OR would not change the edge rate)"),
        ("b3_mut_edge", 9, lambda g: g.__setitem__("r10_0", {**g["r10_0"], "inputs": ["r10_6"]}),
         "ring10: node r10_0 now fed from r10_6 instead of r10_9 (one edge)"),
    ]:
        mparts = []
        for i, (lab, g, p, o, pin) in enumerate(parts):
            if i == idx:
                g = {k: dict(v) for k, v in g.items()}
                mutate(g)
                lab = lab + "*"
            mparts.append((lab, g, p, o, pin))
        say(f"Mutation: {what}.")
        say()
        mrec, _ = build_multi(mname, mparts, io_bits)
        changed = [r["pin"] for r in mrec["pins"] if abs(r["predicted_pulses_per_s"] - base[r["pin"]]) > 1e-6]
        diff = bit_diff("b3_mixed", mname)
        mrec["mutation"] = what
        mrec["pins_predicted_to_change"] = changed
        mrec["bit_diff"] = {f"{k[0]} {k[1]} {k[2]}": n for k, n in sorted(diff.items())}
        say(f"Predicted to change vs b3_mixed: pin(s) {', '.join(changed) or 'none'} "
            f"(GPIO {', '.join(str(FPGA_TO_GPIO[int(p)]) for p in changed)}); all other 9 pins identical.")
        say(f"Bitstream difference vs b3_mixed: {sum(diff.values())} bit(s) in {len(diff)} tile(s): "
            + ", ".join(f"{k[0]} ({k[1]},{k[2]}): {n}" for k, n in sorted(diff.items())))
        say()
        manifest.append(mrec)

    # ---------------------------------------------------------------- b3_shared_fn
    # three shared rings (periods 8, 10, 14) feed 7 registered 3-input functions. The functions were
    # chosen so all 10 pins have distinct edge rates (many 2-input functions of two square waves have
    # IDENTICAL rates, e.g. AND/OR/NAND/NOR, so an edge count cannot tell them apart).
    ga, oa = B.ring(4, "sa_")
    gb, ob = B.ring(5, "sb_")
    gc, oc = B.ring(7, "sc3_")
    g = {**ga, **gb, **gc}
    outs = [("ringA(8)", oa), ("ringB(10)", ob), ("ringC(14)", oc)]
    for fname, t in [("a.b.!c (LUT 8)", 8), ("AND3 (LUT 128)", 128), ("!b.!c (LUT 3)", 3), ("LUT 49", 49),
                     ("LUT 53", 53), ("LUT 73", 73), ("XOR3 (LUT 150)", 150)]:
        n = f"sf_{t}"
        g[n] = {"dff": True, "inputs": [oa, ob, oc], "lut": t}
        outs.append((fname, n))
    pos = place(g, (11, 12))
    parts = [(lab, g, pos, o, PINS[i]) for i, (lab, o) in enumerate(outs)]
    rec, _ = build_multi("b3_shared_fn", parts, io_bits)
    manifest.append(rec)

    # ---------------------------------------------------------------- b3_shared_div
    # ONE pipelined divider chain: t0 toggles every clock, p_i (registered) = p_{i-1} AND t_{i-1},
    # t_i toggles on p_i, so t_i = 48 MHz / 2^(i+1). Outputs t1..t10 -> 12 MHz .. 23.4 kHz on 10 pins.
    # (A 10-bit counter with a shared wrap detector did not fit a 2x2 block in 40 attempts: fan-out
    # of the wrap/carry nets exceeds the block's local routing. This chain has fan-in/out <= 3.)
    g = divider_chain(11, "dv_")
    outs = [(f"t{i} (/2^{i + 1})", f"dv_t{i}") for i in range(1, 11)]
    rec = None
    for blk in [(16, 16), (2, 10), (8, 14), (10, 20), (14, 24), (20, 10)]:   # avoid RAM columns x=6, 19
        for seed in range(5):
            try:
                pos = place(g, blk, seed=seed)
                parts = [(lab, g, pos, on, PINS[i]) for i, (lab, on) in enumerate(outs)]
                rec, _ = build_multi("b3_shared_div", parts, io_bits)
                break
            except (RuntimeError, G.RouteError, KeyError) as ex:
                print(f"  b3_shared_div: block {blk} seed {seed}: {ex}")
        if rec:
            break
    assert rec, "b3_shared_div could not be placed and routed"
    manifest.append(rec)

    json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    say(f"All designs pass offline: {all(r['pass'] for r in manifest)} "
        f"({sum(r['pass'] for r in manifest)}/{len(manifest)})")
    open(os.path.join(HERE, "BATCH3.md"), "w").write("\n".join(MD) + "\n")
