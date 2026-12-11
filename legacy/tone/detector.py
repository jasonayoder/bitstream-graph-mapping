#!/usr/bin/env python3
"""
Stage 6a (docs/09): a HAND-BUILT clocked tone detector, to show on hardware that the task is solvable
and that the fitness works before any evolution.

Graph (LUT4 + FF nodes only, fan-in <= 3 except where noted):
  tin  (ext, comb)      the tone from FPGA pin 26
  s1, s2 (FF)           synchroniser; e = s1 XOR s2 (comb) = 1-clock pulse per tone edge
  divider chain         t0..t{k-1}, p1..pk (FF): pk = 1-clock tick every 2^k clocks
  inc = pk AND NOT c2   (comb)
  c0, c1, c2 (FF)       saturating tick counter (0..4), cleared by e
  kk = inc AND c0 AND c1 (comb)
  out (FF)              out <= e ? c2 : out   -> high iff the last half-period lasted >= 4 ticks
Real design: k = 10 (tick = 1024 clocks = 21.3 us; threshold 4 ticks ~ 85 us): 10 kHz half-period
(2,400 clocks) gives <= 3 ticks -> out 0; 1 kHz half-period (24,000 clocks) gives ~23 -> out 1.
Scaled copy for exact pin-level simulation: k = 3 (tick = 8 clocks), tone half-periods 9 and 90 clocks.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import designs as D          # noqa: E402  (sets cwd/OUT, imports compiler)
import graph_asc as G        # noqa: E402
import pulse_test as P       # noqa: E402

lut = P.lut
OUT = D.OUT


def detector_graph(k):
    g = {"tin": {"ext": "tone", "dff": False, "lut": lut(lambda a: a, 1)},
         "s1": {"dff": True, "inputs": ["tin"], "lut": lut(lambda a: a, 1)},
         "s2": {"dff": True, "inputs": ["s1"], "lut": lut(lambda a: a, 1)},
         "e": {"dff": False, "inputs": ["s1", "s2"], "lut": lut(lambda a, b: a ^ b, 2)}}
    g["t0"] = {"dff": True, "inputs": ["t0"], "lut": lut(lambda q: 1 - q, 1)}
    for i in range(1, k + 1):
        if i == 1:
            g["p1"] = {"dff": True, "inputs": ["t0"], "lut": lut(lambda a: a, 1)}
        else:
            g[f"p{i}"] = {"dff": True, "inputs": [f"p{i - 1}", f"t{i - 1}"], "lut": lut(lambda p, t: p & t, 2)}
        if i < k:
            g[f"t{i}"] = {"dff": True, "inputs": [f"t{i}", f"p{i}"], "lut": lut(lambda q, p: q ^ p, 2)}
    tick = f"p{k}"
    g["inc"] = {"dff": False, "inputs": [tick, "c2"], "lut": lut(lambda t, c2: t & (1 - c2), 2)}
    g["c0"] = {"dff": True, "inputs": ["e", "c0", "inc"], "lut": lut(lambda e, c0, i: 0 if e else c0 ^ i, 3)}
    g["c1"] = {"dff": True, "inputs": ["e", "c1", "inc", "c0"],
               "lut": lut(lambda e, c1, i, c0: 0 if e else c1 ^ (i & c0), 4)}
    g["kk"] = {"dff": False, "inputs": ["inc", "c0", "c1"], "lut": lut(lambda i, c0, c1: i & c0 & c1, 3)}
    g["c2"] = {"dff": True, "inputs": ["e", "c2", "kk"], "lut": lut(lambda e, c2, kk: 0 if e else (c2 | kk), 3)}
    g["out"] = {"dff": True, "inputs": ["e", "c2", "out"], "lut": lut(lambda e, c2, o: c2 if e else o, 3)}
    return g, "out"


def tone_wave(segments):
    """segments: [(half_period_clocks, cycles)] -> per-cycle tone values (starts low, continuous)."""
    w, v, c = [], 0, 0
    for half, n in segments:
        for _ in range(n):
            w.append(v)
            c += 1
            if c >= half:
                c, v = 0, 1 - v
    return w


def sim_compare_seq(name, graph, out, wave_segments, cycles):
    """Pin-level yosys sim with a testbench tone switching between half-periods; compare with the model."""
    pcf = os.path.join(OUT, f"{name}.pcf")
    open(pcf, "w").write("set_io clk 35\nset_io i26 26\nset_io q27 27\n")
    chip = os.path.join(OUT, f"{name}_chip.v")
    open(chip, "w").write(G.run(f"icebox_vlog -p {pcf} {OUT}/{name}_rt.asc"))
    (h1, n1), (h2, _) = wave_segments
    tb = os.path.join(OUT, f"{name}_tb.v")
    open(tb, "w").write(f"""module tb(input clk);
  reg [15:0] c = 0; reg [19:0] n = 0; reg tone = 0; wire q27; wire [15:0] half = (n < {n1}) ? {h1} : {h2};
  always @(posedge clk) begin n <= n + 1; if (c >= half - 1) begin c <= 0; tone <= ~tone; end else c <= c + 1; end
  chip u(.clk(clk), .i26(tone), .q27(q27));
endmodule
""")
    vcd = os.path.join(OUT, f"{name}.vcd")
    G.run(f"yosys -q -p 'read_verilog {chip} {tb}; hierarchy -top tb; proc; flatten; sim -clock clk -n {cycles} -vcd {vcd}'")
    tr = G.vcd_traces(vcd)
    keys = set().union(*[set(s) for s in tr])
    kq = next(k for k in keys if k.endswith("q27"))
    kt = next(k for k in keys if k.split(".")[-1] == "tone" or k.endswith("tone"))
    q, t, lq, lt = [], [], None, None
    for i, s in enumerate(tr):
        lq = s.get(kq, lq); lt = s.get(kt, lt)
        if i % 2 == 1:
            q.append(1 if lq == "1" else 0); t.append(1 if lt == "1" else 0)
    m = D.model_trace(graph, out, t)
    warm = 4
    same = q[warm:] == m[warm:len(q)]
    return same, q, m, t


def build(name, k, region, seed=0):
    g, o = detector_graph(k)
    tmpl = D.tone_template(D.learn_input_io_bits())
    cg = {n: ({"dff": v["dff"], "inputs": [], "lut": 0} if v.get("ext") else v) for n, v in g.items()}
    for s in range(seed, seed + 30):
        pos = G.place(cg, region=region, seed=s, iters=200000)
        if pos is None:
            continue
        try:
            ic, phys = G.compile_graph(cg, tmpl, pos)
            kin, path = D.route_from_pin(ic, D.IN_LOC, pos["tin"])
            D.set_lc_lut(ic, pos["tin"], G.physical_lut(g["tin"]["lut"], [kin]))
            out_route = D.S.route_to_pin(ic, pos[o], D.S.PIN_LOC["27"])
        except (G.RouteError, RuntimeError) as ex:
            print(f"  {name}: seed {s}: {ex}")
            continue
        binf, rt = D.S.finish(name, ic)
        return g, o, pos, binf, rt, (path, out_route), s
    raise RuntimeError(f"{name}: no placement/route found")


if __name__ == "__main__":
    import interlock as IL
    region = [(x, y) for x in range(13, 18) for y in range(24, 30)]   # near pin 26/27, avoids RAM columns
    report = []
    # ---- scaled copy: exact pin-level check (tick every 8 clocks; tone half-periods 9 then 90 clocks)
    g, o, pos, binf, rt, routes, s = build("det_k3", 3, region)
    cfg = json.load(open(IL.JSON))
    s3 = IL.firmware_check(open(binf, "rb").read(), cfg)
    s4 = D.client_check_tone(binf)
    segs = [(9, 400), (90, 1400)]
    same, q, m, t = sim_compare_seq("det_k3", g, o, segs, 1800)
    hi_fast = sum(q[100:400]) / 300
    hi_slow = sum(q[700:1800]) / 1100
    print(f"det_k3: {len(g)} nodes, seed {s}, S3 {s3[1]}, S4 {s4[1]}, pin sim == model: {same}; "
          f"out high: fast tone {hi_fast:.3f}, slow tone {hi_slow:.3f}")
    report.append({"name": "det_k3", "bin": binf, "nodes": len(g), "sim_equals_model": same,
                   "high_fast": hi_fast, "high_slow": hi_slow, "s3": s3[1], "s4": s4[1]})
    # ---- real design
    g, o, pos, binf, rt, routes, s = build("det_k10", 10, region)
    s3 = IL.firmware_check(open(binf, "rb").read(), cfg)
    s4 = D.client_check_tone(binf)
    # model at real rates: 48 MHz clock, 10 kHz (half 2400) for 30k clocks, then 1 kHz (half 24000) for 150k
    wave = tone_wave([(2400, 30000), (24000, 150000)])
    mt = D.model_trace(g, o, wave)
    hi10 = sum(mt[5000:30000]) / 25000
    rise = next((i for i in range(30000, len(mt)) if mt[i]), None)
    hi1 = sum(mt[30000:]) / 150000
    print(f"det_k10: {len(g)} nodes, seed {s}, S3 {s3[1]}, S4 {s4[1]}; model at real rates: high during 10 kHz "
          f"{hi10:.4f}; after switch to 1 kHz output rises after {(rise - 30000) / 48:.0f} us; high during 1 kHz "
          f"{hi1:.4f}")
    report.append({"name": "det_k10", "bin": binf, "nodes": len(g), "s3": s3[1], "s4": s4[1],
                   "model_high_10k": hi10, "model_high_1k": hi1, "rise_us": (rise - 30000) / 48})
    json.dump(report, open(os.path.join(OUT, "detector.json"), "w"), indent=1)
