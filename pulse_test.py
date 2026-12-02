#!/usr/bin/env python3
"""
Offline build + verification of graph bitstreams for the iCEFARM pulse-count firmware.

Firmware contract (iCEFARM 0.1.16, firmware/pulse_count/main.cpp, verified against the
deployed binary's strings):
  - receives exactly 104090 bytes over USB CDC, writes them all to FPGA CRAM
  - FPGA clock: RP2350 clk_usb / 1 = 48 MHz on FPGA pin 35
  - counts rising edges on RP2350 GPIO 20 = FPGA pin 27 for 1 s after configuration
icepack makes 104086 bytes unless the .asc has a .comment section, which adds the
4-byte empty comment block ff 00 00 ff (what nextpnr-built bitstreams contain).

Fixed I/O template (same for every candidate):
  - pin 35 -> IO tile (12,31) io_1 -> fabout -> glb_netwk_4  (bits copied from the arachne
    seed; identical IoCtrl/PINTYPE bits to iCEFARM's nextpnr reference bitstream)
  - pin 27 <- IO tile (18,31) io_1 D_OUT_0 <- local track <- logic_op_bot_<lc>, i.e. the
    output node must sit in logic tile (18,30). PINTYPE/IoCtrl bits copied from iCEFARM's
    reference bitstream. No span wires anywhere.

Test graphs (all registered, neighbour links only):
  T1 ring16        Johnson ring, 16 nodes            -> 48e6/32  pulses/s
  T2 ring240       Johnson ring, 240 nodes           -> 48e6/480
  T3 ring480       Johnson ring, 480 nodes           -> 48e6/960
  T4 lfsr8         8-bit XNOR LFSR stepped once per ring8 period -> (48e6/16)*E/255
  T5 ring16_moved  T1's ring placed elsewhere + relay chain to (18,30) -> same as T1

For each: compile, attach output, colbuf fix, .comment, pack; check size/header, decompile,
contention (logic + IO tiles), no spans; simulate icebox_vlog netlist (pin-level) and the
graph reference model; compare measured edges/cycle with the analytic prediction.
Writes build/pulse/*.bin, build/pulse/manifest.json and PULSE_OFFLINE.md.
"""
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import graph_asc as G          # noqa: E402
import experiment_lib as X     # noqa: E402
import icebox                  # noqa: E402

OUT = os.path.join(HERE, "build", "pulse")
os.makedirs(OUT, exist_ok=True)
REF_BIN = "/home/yoder1/Desktop/iCEFARM/examples/pulse_count_driver/precompiled_circuits/circuit_generated_2Khz.bin"
CLK_HZ = 48_000_000
SIZE = 104090
CLK_TILE, OUT_TILE, OUT_LOGIC = (12, 31), (18, 31), (18, 30)
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


def setbits(rows, pattern):
    rows = [list(r) for r in rows]
    for b in pattern:
        m = re.match(r"(!?)B(\d+)\[(\d+)\]", b)
        rows[int(m.group(2))][int(m.group(3))] = "0" if m.group(1) else "1"
    return ["".join(r) for r in rows]


# ------------------------------------------------------------------ I/O template
def make_template():
    t = icebox.iceconfig()
    t.setup_empty_5k()
    seed = icebox.iceconfig()
    seed.read_file(os.path.join(HERE, "build", "seed.asc"))
    t.io_tiles[CLK_TILE] = list(seed.io_tiles[CLK_TILE])       # clock input -> glb_netwk_4
    db = t.tile_db(*OUT_TILE)
    rows = t.io_tiles[OUT_TILE]
    want = [("IOB_1", "PINTYPE_0"), ("IOB_1", "PINTYPE_3"), ("IOB_1", "PINTYPE_4"),
            ("IoCtrl", "REN_0"), ("IoCtrl", "cf_bit_39")]
    for e in db:
        if len(e) > 2 and (e[1], e[2]) in want:
            rows = setbits(rows, e[0])
    t.io_tiles[OUT_TILE] = rows
    return t


def attach_output(ic, lc):
    """Connect LC `lc` of logic tile (18,30) to pin 27 through IO tile (18,31)."""
    db = ic.tile_db(*OUT_TILE)
    dout = {e[2]: e for e in db if e[1] == "buffer" and e[3] == "io_1/D_OUT_0"}
    feed = [e for e in db if e[1] == "buffer" and e[2] == f"logic_op_bot_{lc}" and e[3] in dout]
    assert feed, f"no IO track for LC{lc}"
    rows = setbits(ic.io_tiles[OUT_TILE], feed[0][0])
    rows = setbits(rows, dout[feed[0][3]][0])
    ic.io_tiles[OUT_TILE] = rows
    return feed[0][3]


# ------------------------------------------------------------------ graph builders
def lut(fn, k):
    """Truth table over k ordered inputs (unused inputs ignored)."""
    return sum(1 << i for i in range(16) if fn(*[(i >> b) & 1 for b in range(k)]))


def ring_tiles(cols, ylo, yhi):
    """Closed loop of tiles: down column cols[1] from yhi to ylo, back up column cols[0]."""
    a, b = cols
    return [(b, y) for y in range(yhi, ylo - 1, -1)] + [(a, y) for y in range(ylo, yhi + 1)]


def johnson(prefix, slots):
    """Johnson ring over the given LC slots (consecutive slots must be adjacent).
    Node i = slots[i]; node 0 = NOT node m-1; node i = node i-1. Returns graph, pos."""
    m = len(slots)
    g, pos = {}, {}
    for i, p in enumerate(slots):
        n = f"{prefix}{i}"
        pos[n] = p
        if i == 0:
            g[n] = {"dff": True, "inputs": [f"{prefix}{m - 1}"], "lut": lut(lambda a: 1 - a, 1)}
        else:
            g[n] = {"dff": True, "inputs": [f"{prefix}{i - 1}"], "lut": lut(lambda a: a, 1)}
    return g, pos


def tile_slots(tiles, order_last_first=False):
    return [(x, y, lc) for (x, y) in tiles for lc in range(8)]


def build_ring(m_tiles_cols, ylo, yhi, prefix="r"):
    tiles = ring_tiles(m_tiles_cols, ylo, yhi)
    # rotate so that the LAST node of the ring is LC0 of (18,30): start at (18,30) LC1 ... end at (18,30) LC0
    slots = tile_slots(tiles)
    k = slots.index((18, 30, 0))
    slots = slots[k + 1:] + slots[:k + 1]
    return johnson(prefix, slots), f"{prefix}{len(slots) - 1}"


def build_lfsr():
    """8-bit XNOR LFSR (taps 8,6,5,4) stepped once per period of an 8-node Johnson ring."""
    g, pos = johnson("r", [(17, 30, lc) for lc in range(8)])          # ring in tile (17,30)
    pos["en"] = (17, 29, 0)
    g["en"] = {"dff": False, "inputs": ["r6", "r7"], "lut": lut(lambda a, b: a & (1 - b), 2)}
    pos["fb"] = (18, 29, 0)
    g["fb"] = {"dff": False, "inputs": ["l7", "l5", "l4", "l3"],
               "lut": lut(lambda a, b, c, d: 1 - (a ^ b ^ c ^ d), 4)}
    # l7 must be LC0 of (18,30) (the output); l0..l6 in LC1..7
    lpos = {f"l{i}": (18, 30, (i + 1) % 8) for i in range(8)}
    pos.update(lpos)
    for i in range(8):
        src = "fb" if i == 0 else f"l{i - 1}"
        g[f"l{i}"] = {"dff": True, "inputs": ["en", src, f"l{i}"],
                      "lut": lut(lambda e, s, cur: s if e else cur, 3)}
    return (g, pos), "l7"


def build_moved_ring():
    """T1-shaped ring at tiles (10,20),(11,20), relayed by a register chain to (18,30) LC0."""
    g, pos = johnson("r", [(10, 20, lc) for lc in range(8)] + [(11, 20, lc) for lc in range(8)])
    path = [(12, 21), (13, 22), (14, 23), (15, 24), (16, 25), (17, 26), (18, 27), (18, 28), (18, 29), (18, 30)]
    prev = "r15"
    for i, t in enumerate(path):
        n = f"relay{i}"
        pos[n] = (t[0], t[1], 0)
        g[n] = {"dff": True, "inputs": [prev], "lut": lut(lambda a: a, 1)}
        prev = n
    return (g, pos), prev


# ------------------------------------------------------------------ predictions
def lfsr_edges_per_period():
    s, seen, states = 0, set(), []
    while s not in seen:
        seen.add(s)
        states.append(s)
        b = lambda i: (s >> i) & 1  # noqa: E731
        fb = 1 - (b(7) ^ b(5) ^ b(4) ^ b(3))
        s = ((s << 1) & 0xFF) | fb
    period = len(states)
    out = [(st >> 7) & 1 for st in states]
    edges = sum(1 for i in range(period) if out[i] == 1 and out[i - 1] == 0)
    return period, edges


# ------------------------------------------------------------------ checks
def pin_sim(asc, cycles, tag):
    pcf = os.path.join(OUT, "pins.pcf")
    open(pcf, "w").write("set_io clk 35\nset_io q 27\n")
    v = os.path.join(OUT, f"{tag}_chip.v")
    open(v, "w").write(G.run(f"icebox_vlog -p {pcf} {asc}"))
    vcd = os.path.join(OUT, f"{tag}.vcd")
    G.run(f"yosys -q -p 'read_verilog {v}; proc; sim -clock clk -n {cycles} -vcd {vcd}'")
    tr = G.vcd_traces(vcd)
    q = [s.get("q") for s in tr]
    rises = [i for i in range(1, len(q)) if q[i] == "1" and q[i - 1] == "0"]
    return rises, len(q)


def verify(name, graph, pos, out_node, predicted_rate, sim_cycles, period_cycles):
    template = make_template()
    routes = {}
    ic, phys = G.compile_graph(graph, template, pos, routes_out=routes)
    track = attach_output(ic, pos[out_node][2])
    tiles = sorted({p[:2] for p in pos.values()})
    asc0 = os.path.join(OUT, f"{name}_nocolbuf.asc")
    ic.write_file(asc0)
    asc1 = os.path.join(OUT, f"{name}_colbuf.asc")
    G.run(f"icebox_colbuf -f {asc0} {asc1}")
    asc = os.path.join(OUT, f"{name}.asc")
    lines = open(asc1).read().splitlines()
    open(asc, "w").write("\n".join([lines[0], ".comment"] + lines[1:]) + "\n")
    binf = os.path.join(OUT, f"{name}.bin")
    G.run(f"icepack {asc} {binf}")
    data = open(binf, "rb").read()
    ref = open(REF_BIN, "rb").read()
    hdr_ok = data[:4] == b"\xff\x00\x00\xff" and data[4:24] == ref[4:24]
    # unpack and check
    G.run(f"iceunpack {binf} {OUT}/{name}_rt.asc")
    rt = icebox.iceconfig()
    rt.read_file(f"{OUT}/{name}_rt.asc")
    dec_ok = G.canon(G.decompile(rt, tiles)) == G.canon(phys)
    X._wire_cache.clear()
    cont = X.contention(rt, list(rt.logic_tiles) + [OUT_TILE, CLK_TILE])
    spans = [(t, e[2], e[3]) for t in rt.logic_tiles for e in X.active_entries(rt, *t)
             if e[1] == "routing" or re.search(r"sp(4|12)_", e[2] + " " + e[3])]
    # output path really reaches pin 27 from the intended LC
    io_seg = [s for s in rt.expand_net((18, 31, "logic_op_bot_%d" % pos[out_node][2])) if "lutff" in s[2]]
    # graph-level reference vs chip netlist (all nodes)
    mism, tog, _ = G.simulate_compare(graph, pos, f"{OUT}/{name}_rt.asc", f"{name}_nodes", cycles=min(sim_cycles, 200))
    # pin-level: measured rising edges on pin 27
    rises, nsamp = pin_sim(f"{OUT}/{name}_rt.asc", sim_cycles, name)
    cyc = [r / 2 for r in rises]                       # 2 samples per clock cycle
    gaps = [cyc[i + 1] - cyc[i] for i in range(len(cyc) - 1)]
    if len(cyc) >= 3:
        # steady-state rate from whole periods between first and last edge
        span_cycles = cyc[-1] - cyc[0]
        n_edges = len(cyc) - 1
        sim_rate = n_edges / span_cycles * CLK_HZ if period_cycles is None else None
    sim_rate = None
    if period_cycles:
        # count edges inside an integer number of output periods after start-up
        start = cyc[0]
        whole = int((cyc[-1] - start) // period_cycles) * period_cycles
        e = sum(1 for c in cyc if start <= c < start + whole)
        sim_rate = e / whole * CLK_HZ if whole else None
    ok = (len(data) == SIZE and hdr_ok and dec_ok and not cont and not spans and mism == 0
          and sim_rate is not None and abs(sim_rate - predicted_rate) / predicted_rate < 1e-9)
    res = {"name": name, "bin": binf, "bytes": len(data), "header_ok": hdr_ok, "decompile_ok": dec_ok,
           "contention": len(cont), "spans_on": len(spans), "node_sim_mismatch": mism,
           "output_lc": list(pos[out_node]), "io_track": track, "io_reads": [list(s) for s in io_seg],
           "nodes": len(graph), "tiles": len(tiles), "sim_cycles": sim_cycles,
           "first_edge_cycle": cyc[0] if cyc else None, "edge_gaps": sorted(set(gaps))[:5],
           "predicted_pulses_per_s": predicted_rate, "simulated_pulses_per_s": sim_rate, "pass": ok}
    say(f"| {name} | {len(graph)} | {len(tiles)} | {len(data)} | {hdr_ok} | {dec_ok} | {len(cont)} | {len(spans)} | "
        f"{mism} | {sorted(set(gaps))[:3]} | {predicted_rate:,.2f} | {sim_rate:,.2f} | {'PASS' if ok else 'FAIL'} |")
    return res


if __name__ == "__main__":
    say("# Pulse-count bitstreams: offline verification")
    say()
    say("Pin-level simulation of the icebox_vlog netlist of each unpacked bitstream: rising edges on pin 27, "
        "converted to pulses/s at 48 MHz, versus the analytic prediction.")
    say()
    say("| test | nodes | tiles | bytes | header = iCEFARM ref | decompile | contention | spans | node-sim mismatches | "
        "edge spacing (cycles) | predicted pulses/s | simulated pulses/s | result |")
    say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    results = []
    # T1-T3 rings
    for name, cols, ylo in [("ring16", (17, 18), 30), ("ring240", (17, 18), 16), ("ring480", (17, 18), 1)]:
        (g, pos), out = build_ring(cols, ylo, 30)
        m = len(g)
        results.append(verify(name, g, pos, out, CLK_HZ / (2 * m), sim_cycles=2 * m * 3 + 20, period_cycles=2 * m))
    # T4 LFSR
    period, edges = lfsr_edges_per_period()
    (g, pos), out = build_lfsr()
    step = 16                                  # ring8 period: one LFSR step per 16 clocks
    results.append(verify("lfsr8", g, pos, out, CLK_HZ / step * edges / period,
                          sim_cycles=period * step * 2 + 40, period_cycles=period * step))
    say()
    say(f"LFSR: XNOR taps (8,6,5,4), period {period} steps, {edges} rising edges of l7 per period; "
        f"one step per 16 clocks.")
    # T5 moved ring
    (g, pos), out = build_moved_ring()
    results.append(verify("ring16_moved", g, pos, out, CLK_HZ / 32, sim_cycles=32 * 3 + 40, period_cycles=32))
    json.dump(results, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    say()
    say(f"All pass: {all(r['pass'] for r in results)}")
    open(os.path.join(HERE, "PULSE_OFFLINE.md"), "w").write("\n".join(MD) + "\n")
