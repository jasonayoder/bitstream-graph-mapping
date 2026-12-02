#!/usr/bin/env python3
"""
span_route.py - route single nets from any logic cell to an FPGA output pin over span wires.

Routing graph: every physical net of the UP5K (icebox all_group_segments) is a node; every
"buffer"/"routing" entry of every tile is a directed edge src-net -> dst-net, tagged with the
tile and the database entry (its bit pattern). For an output route we only allow edges whose
destination is a span wire (sp4/sp12/span4/span12), plus, in the pin's IO tile, the local track
and the io_z/D_OUT_0 input. Nets already driven in the base design are forbidden, so a route
never touches the graph or the I/O template.

After writing a route's bits, every touched tile is re-decoded with the generic database and
must contain exactly the previous switches plus the route's switches (no collateral switches
from shared multi-bit patterns). If not, the offending edge is banned and the search repeats.

Run `python3 span_route.py` for:
  1. coverage: route length from all 5,280 LCs to each RP2350-shared output pin
  2. pin-27 demos (testable with the current pulsecount firmware): a 16-node ring placed in
     each logic island and in the centre, output routed to pin 27 over spans
  3. a multi-pin "discovery" design: rings of different lengths routed simultaneously to all
     candidate pins (needs the multi-channel firmware to measure)
Writes build/route/*, ROUTING.md.
"""
import collections
import copy
import json
import os
import pickle
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import graph_asc as G           # noqa: E402
import experiment_lib as X      # noqa: E402
import icebox                   # noqa: E402
import pulse_test as P          # noqa: E402

OUT = os.path.join(HERE, "build", "route")
os.makedirs(OUT, exist_ok=True)
SPAN = re.compile(r"^(sp4|sp12|span4|span12)_")
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


# ------------------------------------------------------------------ routing graph
def routing_graph():
    cache = os.path.join(OUT, "routing_graph.pkl")
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    ic = icebox.iceconfig()
    ic.setup_empty_5k()
    seg2net = {}
    for i, net in enumerate(ic.all_group_segments()):
        for s in net:
            seg2net[s] = i
    edges = collections.defaultdict(list)          # src net -> [(dst net, x, y, entry)]
    for x in range(ic.max_x + 1):
        for y in range(ic.max_y + 1):
            try:
                db = ic.tile_db(x, y)
            except AssertionError:
                continue
            for e in db:
                if e[1] not in ("buffer", "routing") or len(e) < 4:
                    continue
                s, d = (x, y, e[2]), (x, y, e[3])
                if s in seg2net and d in seg2net:
                    edges[seg2net[s]].append((seg2net[d], x, y, e))
    data = (seg2net, dict(edges))
    pickle.dump(data, open(cache, "wb"))
    return data


SEG2NET, EDGES = routing_graph()


def edge_allowed(x, y, e, sink_tile, z):
    d = e[3]
    if (x, y) == sink_tile and (d.startswith("local_g") or d == f"io_{z}/D_OUT_0"):
        return True
    return bool(SPAN.match(d))


def driven_nets(ic):
    """Nets that already have a driver (or are merged by a routing switch) in ic."""
    used = set()
    for t in list(ic.logic_tiles) + list(ic.io_tiles) + list(ic.ramb_tiles) + list(ic.ramt_tiles):
        for e in X.active_entries(ic, *t):
            used.add(SEG2NET.get((t[0], t[1], e[3])))
            if e[1] == "routing":
                used.add(SEG2NET.get((t[0], t[1], e[2])))
    used.discard(None)
    return used


def bfs(src_net, sink_net, sink_tile, z, forbidden, banned):
    prev = {src_net: None}
    q = collections.deque([src_net])
    while q:
        n = q.popleft()
        if n == sink_net:
            break
        for (d, x, y, e) in EDGES.get(n, ()):
            if d in prev or (d in forbidden and d != sink_net):
                continue
            if (x, y, tuple(e[0]), e[2], e[3]) in banned or not edge_allowed(x, y, e, sink_tile, z):
                continue
            prev[d] = (n, x, y, e)
            q.append(d)
    if sink_net not in prev:
        return None
    path, n = [], sink_net
    while prev[n] is not None:
        p, x, y, e = prev[n]
        path.append((x, y, e))
        n = p
    return path[::-1]


def tile_rows(ic, x, y):
    return X.tile_dict(ic, x, y)[(x, y)]


def route_to_pin(ic, src, pin_loc, extra_forbidden=frozenset(), max_tries=50):
    """Route LC output src=(x,y,lc) to the IO cell pin_loc=(x,y,z). Writes bits into ic.
    Returns the list of switches used, or raises."""
    sx, sy, slc = src
    src_net = SEG2NET[(sx, sy, f"lutff_{slc}/out")]
    px, py, z = pin_loc
    sink_net = SEG2NET[(px, py, f"io_{z}/D_OUT_0")]
    forbidden = (driven_nets(ic) | set(extra_forbidden)) - {src_net}
    banned = set()
    for _ in range(max_tries):
        path = bfs(src_net, sink_net, (px, py), z, forbidden, banned)
        if path is None:
            raise RuntimeError(f"no route from {src} to {pin_loc}")
        trial = copy.deepcopy(ic)
        touched = collections.defaultdict(list)
        for (x, y, e) in path:
            d = X.tile_dict(trial, x, y)
            d[(x, y)] = P.setbits(d[(x, y)], e[0])
            touched[(x, y)].append(e)
        bad = None
        for t, es in touched.items():
            before = {(e[1], e[2], e[3]) for e in X.active_entries(ic, *t)}
            after = {(e[1], e[2], e[3]) for e in X.active_entries(trial, *t)}
            want = before | {(e[1], e[2], e[3]) for e in es}
            # identical-pattern aliases (same bits, two names) are the same switch
            alias_ok = {(a[1], a[2], a[3]) for a in trial.tile_db(*t) if a[1] in ("buffer", "routing")
                        and any(sorted(a[0]) == sorted(e[0]) for e in es)}
            extra = after - want - alias_ok
            if extra or not want <= after:
                bad = (t, es, extra)
                break
        if bad is None:
            # commit
            for t in touched:
                X.tile_dict(ic, *t)[t] = X.tile_dict(trial, *t)[t]
            return path
        for e in bad[1]:
            banned.add((bad[0][0], bad[0][1], tuple(e[0]), e[2], e[3]))
    raise RuntimeError("could not find a collateral-free route")


# ------------------------------------------------------------------ IO cell configuration
PIN_LOC = {p[0]: tuple(p[1:]) for p in G._empty.pinloc_db("sg48")}
CANDIDATE_PINS = ["27", "18", "19", "20", "21", "23", "25", "26", "9", "11"]


def learn_output_io_bits(pins):
    """Use arachne-pnr to produce a design with outputs on `pins` and read each pin's IOB/IoCtrl
    settings (the nextpnr reference bitstream confirms the pattern for pin 27)."""
    d = os.path.join(OUT, "io_learn")
    os.makedirs(d, exist_ok=True)
    ports = ", ".join(f"output o{p}" for p in pins)
    body = "\n".join(f"  assign o{p} = cnt[{i % 16}];" for i, p in enumerate(pins))
    open(f"{d}/top.v", "w").write(f"module top(input clk, {ports});\n  reg [15:0] cnt = 0;\n"
                                  f"  always @(posedge clk) cnt <= cnt + 1;\n{body}\nendmodule\n")
    open(f"{d}/top.pcf", "w").write("set_io clk 35\n" + "".join(f"set_io o{p} {p}\n" for p in pins))
    G.run(f"yosys -q -p 'synth_ice40 -top top -blif {d}/top.blif' {d}/top.v")
    G.run(f"arachne-pnr -q -d 5k -P sg48 -p {d}/top.pcf {d}/top.blif -o {d}/top.asc")
    a = icebox.iceconfig()
    a.read_file(f"{d}/top.asc")
    er = {(e[0], e[1], e[2]): (e[3], e[4], e[5]) for e in a.ieren_db()}
    out = {}
    for p in pins:
        x, y, z = PIN_LOC[p]
        ents = []
        for e in a.tile_db(x, y):
            if len(e) > 2 and e[1] == f"IOB_{z}" and e[2].startswith("PINTYPE") and icebox.tileconfig(a.io_tiles[(x, y)]).match(e[0]):
                ents.append(((x, y), e[0], f"IOB_{z} {e[2]}"))
        ex, ey, ez = er[(x, y, z)]
        for e in a.tile_db(ex, ey):
            if len(e) > 2 and e[1] == "IoCtrl" and e[2] in (f"REN_{ez}", f"IE_{ez}") and icebox.tileconfig(a.io_tiles[(ex, ey)]).match(e[0]):
                ents.append(((ex, ey), e[0], f"IoCtrl {e[2]}"))
        cf = "cf_bit_39" if z == 1 else "cf_bit_35"        # from iCEFARM's nextpnr reference (io_1) / LED pins (io_0)
        for e in a.tile_db(x, y):
            if len(e) > 2 and e[1] == "IoCtrl" and e[2] == cf:
                ents.append(((x, y), e[0], f"IoCtrl {cf}"))
        out[p] = ents
    return out


def configure_output(ic, pin, io_bits):
    for (t, pattern, label) in io_bits[pin]:
        ic.io_tiles[t] = P.setbits(ic.io_tiles[t], pattern)


# ------------------------------------------------------------------ build + verify
def build_design(name, parts, io_bits):
    """parts: list of (graph, pos, out_node, pin). Returns (ic, phys, routes, merged graph/pos)."""
    graph, pos = {}, {}
    for g, p, _, _ in parts:
        graph.update(g)
        pos.update(p)
    template = P.make_template()
    # the template already configures pin 27; other pins get their bits here
    ic, phys = G.compile_graph(graph, template, pos)
    routes = {}
    for g, p, out, pin in parts:
        if pin != "27":
            configure_output(ic, pin, io_bits)
        routes[pin] = route_to_pin(ic, pos[out], PIN_LOC[pin])
    return ic, phys, routes, graph, pos


def finish(name, ic):
    asc0 = os.path.join(OUT, f"{name}_nocolbuf.asc")
    ic.write_file(asc0)
    asc1 = os.path.join(OUT, f"{name}_colbuf.asc")
    G.run(f"icebox_colbuf -f {asc0} {asc1}")
    lines = open(asc1).read().splitlines()
    asc = os.path.join(OUT, f"{name}.asc")
    open(asc, "w").write("\n".join([lines[0], ".comment"] + lines[1:]) + "\n")
    binf = os.path.join(OUT, f"{name}.bin")
    G.run(f"icepack {asc} {binf}")
    G.run(f"iceunpack {binf} {OUT}/{name}_rt.asc")
    rt = icebox.iceconfig()
    rt.read_file(f"{OUT}/{name}_rt.asc")
    return binf, rt


def pin_rates(rt_asc, pins, cycles, tag):
    pcf = os.path.join(OUT, f"{tag}.pcf")
    open(pcf, "w").write("set_io clk 35\n" + "".join(f"set_io q{p} {p}\n" for p in pins))
    v = os.path.join(OUT, f"{tag}_chip.v")
    open(v, "w").write(G.run(f"icebox_vlog -p {pcf} {rt_asc}"))
    vcd = os.path.join(OUT, f"{tag}.vcd")
    G.run(f"yosys -q -p 'read_verilog {v}; proc; sim -clock clk -n {cycles} -vcd {vcd}'")
    tr = G.vcd_traces(vcd)
    res = {}
    for p in pins:
        q = [s.get(f"q{p}") for s in tr]
        rises = [i / 2 for i in range(1, len(q)) if q[i] == "1" and q[i - 1] == "0"]
        res[p] = rises
    return res


def rate_from_edges(cyc, period):
    if len(cyc) < 2:
        return None
    start = cyc[0]
    whole = int((cyc[-1] - start) // period) * period
    e = sum(1 for c in cyc if start <= c < start + whole)
    return e / whole * P.CLK_HZ if whole else None


def checks(name, rt, phys, pos, graph, routes):
    tiles = sorted({p[:2] for p in pos.values()})
    dec_ok = G.canon(G.decompile(rt, tiles)) == G.canon(phys)
    X._wire_cache.clear()
    all_t = list(rt.logic_tiles) + list(rt.io_tiles) + list(rt.ramb_tiles) + list(rt.ramt_tiles)
    cont = X.contention(rt, all_t)
    # a decoded switch belongs to a route if a route switch in the same tile has identical
    # configuration bits (the database lists some IO-tile switches under two names)
    route_bits = {(x, y, frozenset(e[0])) for r in routes.values() for (x, y, e) in r}
    stray_spans = {(t[0], t[1], e[2], e[3]) for t in all_t for e in X.active_entries(rt, *t)
                   if (SPAN.match(e[3]) or e[1] == "routing") and t != P.CLK_TILE
                   and (t[0], t[1], frozenset(e[0])) not in route_bits}
    mism, _, _ = G.simulate_compare(graph, pos, f"{OUT}/{name}_rt.asc", f"{name}_nodes", cycles=120)
    return dec_ok, len(cont), len(stray_spans), mism


if __name__ == "__main__":
    say("# Span routing to output pins")
    say()
    # ---------------------------------------------------------- 1. coverage
    say("## 1. Coverage: route length (switches) from every LC to each RP2350-shared pin")
    say()
    base = P.make_template()
    forb = driven_nets(base)
    lc_nets = {(x, y, lc): SEG2NET[(x, y, f"lutff_{lc}/out")] for (x, y) in base.logic_tiles for lc in range(8)}
    say("| FPGA pin | IO cell | LCs that can reach it | min | median | max switches |")
    say("|---|---|---|---|---|---|")
    coverage = {}
    for pin in CANDIDATE_PINS:
        px, py, z = PIN_LOC[pin]
        sink = SEG2NET[(px, py, f"io_{z}/D_OUT_0")]
        # reverse BFS over allowed edges
        rev = collections.defaultdict(list)
        for s, lst in EDGES.items():
            for (d, x, y, e) in lst:
                if edge_allowed(x, y, e, (px, py), z):
                    rev[d].append(s)
        dist = {sink: 0}
        q = collections.deque([sink])
        while q:
            n = q.popleft()
            for s in rev.get(n, ()):
                if s not in dist and (s not in forb or s in lc_nets.values()):
                    dist[s] = dist[n] + 1
                    q.append(s)
        ds = sorted(dist[n] for n in lc_nets.values() if n in dist)
        coverage[pin] = len(ds)
        say(f"| {pin} | {PIN_LOC[pin]} | {len(ds)} / {len(lc_nets)} | {ds[0]} | {ds[len(ds) // 2]} | {ds[-1]} |")

    # ---------------------------------------------------------- 2. pin-27 demos
    say()
    say("## 2. Pin-27 demos over spans (testable with the current pulsecount firmware)")
    say()
    say("| test | ring tiles | route switches | decompile | contention | stray spans | node-sim mismatches | "
        "predicted pulses/s | simulated pulses/s | result |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    manifest = []
    demos = [("span_ring_island1", [(2, 3), (3, 3)]), ("span_ring_island3", [(22, 5), (23, 5)]),
             ("span_ring_centre", [(11, 15), (12, 15)]), ("span_ring_corner", [(1, 30), (2, 30)])]
    for name, tiles in demos:
        slots = [(x, y, lc) for (x, y) in tiles for lc in range(8)]
        g, pos = P.johnson(f"{name}_r", slots)
        out = f"{name}_r15"
        ic, phys, routes, graph, pos = build_design(name, [(g, pos, out, "27")], {})
        binf, rt = finish(name, ic)
        dec, cont, stray, mism = checks(name, rt, phys, pos, graph, routes)
        edges = pin_rates(f"{OUT}/{name}_rt.asc", ["27"], 32 * 3 + 80, name)["27"]
        sim = rate_from_edges(edges, 32)
        pred = P.CLK_HZ / 32
        size_ok = os.path.getsize(binf) == P.SIZE
        ok = dec and cont == 0 and stray == 0 and mism == 0 and size_ok and sim is not None and abs(sim - pred) < 1e-6
        manifest.append({"name": name, "bin": binf, "predicted_pulses_per_s": pred, "pass": ok,
                         "route": [(x, y, e[2], e[3]) for (x, y, e) in routes["27"]]})
        say(f"| {name} | {tiles} | {len(routes['27'])} | {dec} | {cont} | {stray} | {mism} | {pred:,.0f} | "
            f"{sim:,.0f} | {'PASS' if ok else 'FAIL'} |")
    json.dump(manifest, open(os.path.join(OUT, "manifest_pin27.json"), "w"), indent=1)

    # ---------------------------------------------------------- 3. multi-pin discovery design
    say()
    say("## 3. Multi-pin discovery design (needs the multi-channel firmware to measure)")
    say()
    io_bits = learn_output_io_bits(CANDIDATE_PINS)
    say("Output IO-cell bits learned from an arachne design (pin: settings):")
    say()
    for p in CANDIDATE_PINS:
        say(f"- pin {p} {PIN_LOC[p]}: " + ", ".join(f"{lbl} @{t}" for t, _, lbl in io_bits[p]))
    say()
    parts = []
    places = [(4, 10), (8, 12), (10, 3), (14, 8), (16, 20), (21, 12), (23, 22), (9, 24), (3, 20), (13, 20)]
    for i, pin in enumerate(CANDIDATE_PINS):
        m = 8 * (i + 2)                               # 16, 24, ... distinct ring lengths
        tx, ty = places[i]
        tiles = [(tx, ty + k) for k in range(m // 8 // 2)] + [(tx + 1, ty + k) for k in reversed(range(m // 8 // 2))]
        if m // 8 % 2:
            tiles = [(tx, ty + k) for k in range((m // 8 + 1) // 2)] + [(tx + 1, ty + k) for k in reversed(range(m // 8 // 2))]
        slots = [(x, y, lc) for (x, y) in tiles for lc in range(8)]
        g, pos = P.johnson(f"p{pin}_r", slots)
        parts.append((g, pos, f"p{pin}_r{len(slots) - 1}", pin))
    name = "discovery"
    ic, phys, routes, graph, pos = build_design(name, parts, io_bits)
    binf, rt = finish(name, ic)
    dec, cont, stray, mism = checks(name, rt, phys, pos, graph, routes)
    longest = max(len([1 for n in g]) for g, _, _, _ in parts)
    edges = pin_rates(f"{OUT}/{name}_rt.asc", CANDIDATE_PINS, 2 * longest * 3 + 100, name)
    say("| FPGA pin | ring length | route switches | predicted pulses/s | simulated pulses/s |")
    say("|---|---|---|---|---|")
    disc = []
    allok = dec and cont == 0 and stray == 0 and mism == 0 and os.path.getsize(binf) == P.SIZE
    for (g, pos_, out, pin) in parts:
        m = len(g)
        pred = P.CLK_HZ / (2 * m)
        sim = rate_from_edges(edges[pin], 2 * m)
        allok = allok and sim is not None and abs(sim - pred) < 1e-6
        disc.append({"pin": pin, "ring": m, "predicted_pulses_per_s": pred, "simulated": sim})
        say(f"| {pin} | {m} | {len(routes[pin])} | {pred:,.2f} | {sim:,.2f} |")
    say()
    say(f"Discovery design: decompile {dec}, contention {cont}, stray spans {stray}, node-sim mismatches {mism}, "
        f"{os.path.getsize(binf)} bytes -> {'PASS' if allok else 'FAIL'}")
    json.dump({"bin": binf, "pins": disc, "pass": allok}, open(os.path.join(OUT, "manifest_discovery.json"), "w"), indent=1)
    open(os.path.join(HERE, "ROUTING.md"), "w").write("\n".join(MD) + "\n")
