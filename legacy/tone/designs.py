#!/usr/bin/env python3
"""
Stage 0d (plan docs/09): FPGA input path for the tone task, fully offline.

- learn_input_io_bits(): IO-cell settings for an INPUT on FPGA pin 26 (IO cell (18,31,0)), read from
  an arachne-pnr design (same method as span_route.learn_output_io_bits).
- tone_template(): pulse template (clock in on 35, output on 27) + pin 26 configured as input.
- A graph node {"ext": "tone", "lut": <1-input LUT>} is an INPUT BUFFER: it is compiled as a normal
  LC with no graph inputs; afterwards route_from_pin() connects pin 26's D_IN net to one of its LUT
  inputs (collateral-free, like span_route.route_to_pin) and its LUT is rewritten for that physical
  input. Pin 26's D_IN reaches tiles (17,30), (18,30), (19,30) directly (neigh_op_* -> local_g).
- Exact model with an external tone waveform + pin-level simulation (icebox_vlog netlist + a
  synthesizable yosys testbench that generates the tone from the clock) -> must agree.
- Every design is checked by tone/interlock.py (S3 firmware check + S4 client check).

Designs (stage 4 of the test plan):  pass, inv, reg, const1, const0.
Writes build/tone/<name>.bin and build/tone/manifest.json, report TONE_0D.md.
"""
import collections
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.chdir(ROOT)
import graph_asc as G        # noqa: E402
import pulse_test as P       # noqa: E402
import span_route as S       # noqa: E402
import interlock as IL       # noqa: E402

icebox = G.icebox
X = S.X
OUT = os.path.join(ROOT, "build", "tone")
os.makedirs(OUT, exist_ok=True)
S.OUT = OUT
TONE_PIN, OUT_PIN = "26", "27"
IN_LOC = S.PIN_LOC[TONE_PIN]                 # (18, 31, 0)
lut = P.lut
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


# ------------------------------------------------------------------ IO settings for the input pin
def learn_input_io_bits():
    d = os.path.join(OUT, "io_learn_in")
    os.makedirs(d, exist_ok=True)
    open(f"{d}/top.v", "w").write("module top(input clk, input i26, output o27);\n  reg r = 0;\n"
                                  "  always @(posedge clk) r <= i26;\n  assign o27 = r;\nendmodule\n")
    open(f"{d}/top.pcf", "w").write("set_io clk 35\nset_io i26 26\nset_io o27 27\n")
    G.run(f"yosys -q -p 'synth_ice40 -top top -blif {d}/top.blif' {d}/top.v")
    G.run(f"arachne-pnr -q -d 5k -P sg48 -p {d}/top.pcf {d}/top.blif -o {d}/top.asc")
    a = icebox.iceconfig()
    a.read_file(f"{d}/top.asc")
    er = {(e[0], e[1], e[2]): (e[3], e[4], e[5]) for e in a.ieren_db()}
    x, y, z = IN_LOC
    ents = []
    for e in a.tile_db(x, y):
        if len(e) > 2 and e[1] == f"IOB_{z}" and e[2].startswith("PINTYPE") and \
                icebox.tileconfig(a.io_tiles[(x, y)]).match(e[0]):
            ents.append(((x, y), e[0], f"IOB_{z} {e[2]}"))
    ex, ey, ez = er[(x, y, z)]
    for e in a.tile_db(ex, ey):
        if len(e) > 2 and e[1] == "IoCtrl" and e[2] in (f"REN_{ez}", f"IE_{ez}") and \
                icebox.tileconfig(a.io_tiles[(ex, ey)]).match(e[0]):
            ents.append(((ex, ey), e[0], f"IoCtrl {e[2]}"))
    return ents


def tone_template(in_bits):
    t = P.make_template()
    for (tile, pattern, label) in in_bits:
        t.io_tiles[tile] = P.setbits(t.io_tiles[tile], pattern)
    return t


# ------------------------------------------------------------------ reverse router: pin -> LC input
def _allowed(x, y, e, sink_tile):
    d = e[3]
    if (x, y) == sink_tile and (d.startswith("local_g") or re.match(r"lutff_\d/in_\d", d)):
        return True
    return bool(S.SPAN.match(d))


def _bfs(src, sink, sink_tile, forbidden, banned):
    prev = {src: None}
    q = collections.deque([src])
    while q:
        n = q.popleft()
        if n == sink:
            break
        for (d, x, y, e) in S.EDGES.get(n, ()):
            if d in prev or (d in forbidden and d != sink):
                continue
            if (x, y, tuple(e[0]), e[2], e[3]) in banned or not _allowed(x, y, e, sink_tile):
                continue
            prev[d] = (n, x, y, e)
            q.append(d)
    if sink not in prev:
        return None
    path, n = [], sink
    while prev[n] is not None:
        p, x, y, e = prev[n]
        path.append((x, y, e))
        n = p
    return path[::-1]


def route_from_pin(ic, pin_loc, lc_pos, max_tries=50):
    """Connect pin_loc's D_IN_0 to one LUT input of the LC at lc_pos=(x,y,lc). Returns (k, path)."""
    px, py, z = pin_loc
    src = S.SEG2NET[(px, py, f"io_{z}/D_IN_0")]
    x, y, lc = lc_pos
    forbidden = S.driven_nets(ic) - {src}
    for k in range(4):
        sink = S.SEG2NET[(x, y, f"lutff_{lc}/in_{k}")]
        banned = set()
        for _ in range(max_tries):
            path = _bfs(src, sink, (x, y), forbidden, banned)
            if path is None:
                break
            trial = copy.deepcopy(ic)
            touched = collections.defaultdict(list)
            for (tx, ty, e) in path:
                dct = X.tile_dict(trial, tx, ty)
                dct[(tx, ty)] = P.setbits(dct[(tx, ty)], e[0])
                touched[(tx, ty)].append(e)
            bad = None
            for t, es in touched.items():
                before = {(e[1], e[2], e[3]) for e in X.active_entries(ic, *t)}
                after = {(e[1], e[2], e[3]) for e in X.active_entries(trial, *t)}
                want = before | {(e[1], e[2], e[3]) for e in es}
                alias_ok = {(a[1], a[2], a[3]) for a in trial.tile_db(*t) if a[1] in ("buffer", "routing")
                            and any(sorted(a[0]) == sorted(e[0]) for e in es)}
                if (after - want - alias_ok) or not want <= after:
                    bad = (t, es)
                    break
            if bad is None:
                for t in touched:
                    X.tile_dict(ic, *t)[t] = X.tile_dict(trial, *t)[t]
                return k, path
            for e in bad[1]:
                banned.add((bad[0][0], bad[0][1], tuple(e[0]), e[2], e[3]))
    raise RuntimeError(f"no collateral-free route from pin {pin_loc} to LC {lc_pos}")


def set_lc_lut(ic, lc_pos, table16):
    x, y, lc = lc_pos
    rows = [list(r) for r in ic.logic_tiles[(x, y)]]
    for k in range(16):
        r, c = G.lut_pos(lc, k)
        rows[r][c] = "1" if (table16 >> k) & 1 else "0"
    ic.logic_tiles[(x, y)] = ["".join(r) for r in rows]


# ------------------------------------------------------------------ build one design
def build(name, graph, pos, out_node, template):
    """graph may contain one node with "ext": "tone" (input buffer). Returns a manifest record."""
    ext = [n for n in graph if graph[n].get("ext")]
    assert len(ext) <= 1
    cg = {n: ({"dff": v["dff"], "inputs": [], "lut": 0} if v.get("ext") else v) for n, v in graph.items()}
    ic, phys = G.compile_graph(cg, template, pos)
    k = path = None
    if ext:
        t = ext[0]
        k, path = route_from_pin(ic, IN_LOC, pos[t])
        set_lc_lut(ic, pos[t], G.physical_lut(graph[t]["lut"], [k]))
    out_route = S.route_to_pin(ic, pos[out_node], S.PIN_LOC[OUT_PIN])
    binf, rt = S.finish(name, ic)
    # checks: no contention, no stray spans outside the two routes, interlock S3 + S4
    all_t = list(rt.logic_tiles) + list(rt.io_tiles) + list(rt.ramb_tiles) + list(rt.ramt_tiles)
    X._wire_cache.clear()
    cont = len(X.contention(rt, all_t))
    route_bits = {(x, y, frozenset(e[0])) for r in (out_route, path or []) for (x, y, e) in r}
    stray = {(t[0], t[1], e[3]) for t in all_t for e in X.active_entries(rt, *t)
             if (S.SPAN.match(e[3]) or e[1] == "routing") and t != P.CLK_TILE
             and (t[0], t[1], frozenset(e[0])) not in route_bits}
    cfg = json.load(open(IL.JSON))
    s3 = IL.firmware_check(open(binf, "rb").read(), cfg)
    s4 = client_check_tone(binf)
    sim_ok, offset, n = sim_compare(name, graph, pos, out_node)
    ok = cont == 0 and not stray and s3[0] and s4[0] and sim_ok and os.path.getsize(binf) == P.SIZE
    say(f"| {name} | {len(graph)} | {'in_' + str(k) + ', ' + str(len(path)) + ' sw' if ext else '-'} | "
        f"{len(out_route)} | {cont} | {len(stray)} | {s3[1]} | {s4[1]} | {'match' if sim_ok else 'MISMATCH'}"
        f"{'' if offset is None else f' (lag {offset})'} | {'PASS' if ok else 'FAIL'} |")
    return {"name": name, "bin": binf, "pass": ok, "graph": {n: {kk: vv for kk, vv in v.items()} for n, v in graph.items()},
            "out": out_node, "input_lut_pin": k}


def client_check_tone(path):
    """S4 for tone designs: inputs only clock (35) and tone (26); output only pin 27."""
    saved = IL.ALLOWED_INPUTS
    IL.ALLOWED_INPUTS = {"io_12_31_1", "io_18_31_0"}
    try:
        return IL.client_check(path)
    finally:
        IL.ALLOWED_INPUTS = saved


# ------------------------------------------------------------------ model + pin-level simulation
def model_trace(graph, out, tone):
    """Cycle model. tone[c] = input value during cycle c. Registers start at 0."""
    comb = [n for n in graph if not graph[n]["dff"]]
    order, done = [], {n for n in graph if graph[n]["dff"]}
    while len(order) < len(comb):
        for n in comb:
            if n not in done and all(s in done for s in graph[n].get("inputs", [])):
                order.append(n); done.add(n)
    regs = {n: 0 for n in graph if graph[n]["dff"]}
    trace = []
    for c in range(len(tone)):
        val = dict(regs)
        def ev(n):
            if graph[n].get("ext"):
                ins = [tone[c]]
            else:
                ins = [val[s] for s in graph[n]["inputs"]]
            return (graph[n]["lut"] >> sum(b << i for i, b in enumerate(ins))) & 1
        for n in order:
            val[n] = ev(n)
        trace.append(val[out] if not graph[out]["dff"] else regs[out])
        for n in regs:
            regs[n] = ev(n)
    return trace


def sim_compare(name, graph, pos, out, half=7, cycles=120):
    """Pin-level sim with a tone of period 2*half clocks; compare pin 27 with the model."""
    pcf = os.path.join(OUT, f"{name}.pcf")
    open(pcf, "w").write("set_io clk 35\nset_io i26 26\nset_io q27 27\n")
    chip = os.path.join(OUT, f"{name}_chip.v")
    open(chip, "w").write(G.run(f"icebox_vlog -p {pcf} {OUT}/{name}_rt.asc"))
    tb = os.path.join(OUT, f"{name}_tb.v")
    open(tb, "w").write(f"""module tb(input clk);
  reg [7:0] c = 0; reg tone = 0; wire q27;
  always @(posedge clk) begin if (c == {half - 1}) begin c <= 0; tone <= ~tone; end else c <= c + 1; end
  chip u(.clk(clk), .i26(tone), .q27(q27));
endmodule
""")
    vcd = os.path.join(OUT, f"{name}.vcd")
    G.run(f"yosys -q -p 'read_verilog {chip} {tb}; hierarchy -top tb; proc; flatten; sim -clock clk -n {cycles} -vcd {vcd}'")
    tr = G.vcd_traces(vcd)
    keys = set().union(*[set(s) for s in tr]) if tr else set()
    kq = next((kk for kk in keys if kk.endswith("q27")), None)
    kt = next((kk for kk in keys if kk.split(".")[-1] == "tone" or kk.endswith("tone")), None)
    if kq is None or kt is None:
        return False, None, 0
    # one sample per clock cycle (vcd_traces gives two entries per cycle); carry values forward
    q, t, last_q, last_t = [], [], None, None
    for i, s in enumerate(tr):
        last_q = s.get(kq, last_q); last_t = s.get(kt, last_t)
        if i % 2 == 1:
            q.append(last_q); t.append(last_t)
    tone = [1 if v == "1" else 0 for v in t]
    qq = [1 if v == "1" else 0 if v == "0" else None for v in q]
    m = model_trace(graph, out, tone)
    warm = 4
    for off in (0,):                  # exact: a lag would hide an extra/missing register
        a = qq[warm + max(off, 0):]
        b = m[warm + max(-off, 0):]
        nn = min(len(a), len(b))
        if nn > 50 and a[:nn] == b[:nn] and len(set(b[:nn])) >= (1 if graph[out].get("const") else 1):
            return True, off, nn
    return False, None, len(qq)


# ------------------------------------------------------------------ main
if __name__ == "__main__":
    say("# Stage 0d: tone input path (offline)")
    say()
    in_bits = learn_input_io_bits()
    say("Pin 26 input settings learned from arachne-pnr: " + ", ".join(f"{lab} @{t}" for t, _, lab in in_bits))
    say()
    tmpl = tone_template(in_bits)
    say("| design | nodes | input route | output route sw | contention | stray | S3 firmware | S4 client | pin sim vs model | result |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    T = (18, 30)
    designs = [
        ("tone_pass",   {"tin": {"ext": "tone", "dff": False, "lut": lut(lambda a: a, 1)}}, {"tin": (*T, 0)}, "tin"),
        ("tone_inv",    {"tin": {"ext": "tone", "dff": False, "lut": lut(lambda a: 1 - a, 1)}}, {"tin": (*T, 0)}, "tin"),
        ("tone_reg",    {"tin": {"ext": "tone", "dff": False, "lut": lut(lambda a: a, 1)},
                         "r": {"dff": True, "inputs": ["tin"], "lut": lut(lambda a: a, 1)}},
                        {"tin": (*T, 0), "r": (*T, 1)}, "r"),
        ("tone_const1", {"k": {"dff": True, "inputs": ["k"], "lut": lut(lambda a: 1, 1), "const": 1}}, {"k": (*T, 2)}, "k"),
        ("tone_const0", {"k": {"dff": True, "inputs": ["k"], "lut": lut(lambda a: 0, 1), "const": 1}}, {"k": (*T, 2)}, "k"),
    ]
    man = [build(n, g, p, o, tmpl) for n, g, p, o in designs]
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    say()
    say(f"All pass offline: {all(r['pass'] for r in man)} ({sum(r['pass'] for r in man)}/{len(man)})")
    open(os.path.join(ROOT, "TONE_0D.md"), "w").write("\n".join(MD) + "\n")
