#!/usr/bin/env python3
"""Offline checks for the digital-task fabric (docs/17 P1v). Report: FABRIC_CHECK.md.

    .venv312/bin/python tone/fabric_check.py
Template: contention, stray switches, colbuf; tracer (every node input driven by its intended source;
tile (0,0) by pin 26); interlock; stream pin simulation (icebox_vlog + yosys, one input bit per clock,
output sampled after each edge) == Step() model, bit for bit, for reference delay lines, constants and
random loop-free genomes with registers; balanced accuracy of the reference circuits.
"""
import json
import os
import pickle
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import fabric as FB            # noqa: E402
FB.use_out_dir()
import twoin as T2             # noqa: E402
import twoin_check as TC       # noqa: E402
G, S, D, X = T2.G, T2.S, T2.D, T2.S.X
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


def stream_sim(cfg, tag, bits):
    """Pin-level simulation of the unpacked bitstream with a per-cycle input stream. Returns the output
    sampled once per cycle (value just before the next input change = after the rising edge)."""
    asc = os.path.join(FB.OUT_DIR, f"{tag}_rt.asc")
    pcf = os.path.join(FB.OUT_DIR, "pins.pcf")
    open(pcf, "w").write("set_io clk 35\nset_io i26 26\nset_io q27 27\n")
    chip = os.path.join(FB.OUT_DIR, f"{tag}_chip.v")
    open(chip, "w").write(G.run(f"icebox_vlog -p {pcf} {asc}"))
    nb = len(bits)
    lit = "".join(str(b) for b in reversed(bits))
    tb = os.path.join(FB.OUT_DIR, f"{tag}_tb.v")
    open(tb, "w").write(f"""module tb(input clk);
  reg [{nb - 1}:0] bits = {nb}'b{lit};
  reg [15:0] c = 0; reg x = 0; reg [15:0] t = 0; reg q = 0;
  wire q27;
  chip u(.clk(clk), .i26(x), .q27(q27));
  always @(negedge clk) begin q <= q27; t <= c; x <= bits[c]; c <= c + 1; end
endmodule
""")
    vcd = os.path.join(FB.OUT_DIR, f"{tag}.vcd")
    G.run(f"yosys -q -p 'read_verilog {chip} {tb}; hierarchy -top tb; proc; flatten; sim -clock clk -n {nb + 4} -vcd {vcd}'")
    trs = G.vcd_traces(vcd)
    keys = set().union(*[set(s_) for s_ in trs])
    kq = next(k for k in keys if k.split(".")[-1] == "q")
    kt = next(k for k in keys if k.split(".")[-1] == "t")
    samples, lq, lt = {}, None, None
    for s_ in trs:
        lq = s_.get(kq, lq); lt = s_.get(kt, lt)
        if lt is not None and lq is not None:
            samples[int(lt, 2) if set(lt) <= {"0", "1"} else lt] = lq
    for f in (chip, tb, vcd):
        os.remove(f)
    # tb: at negedge k it stores q <= q27 (output after posedge k-1, i.e. for input bits[k-1]) and t <= k
    return [int(samples[k + 1]) if (k + 1) in samples and samples[k + 1] in ("0", "1") else None
            for k in range(nb - 1)]


def main():
    cfg = FB.config()
    say(f"# Digital-task fabric template check (8x8, input tile (0,0) at {cfg.tile(0, 0)}, output {cfg.tile(7, 7)})")
    say()
    tmpl = T2.build_template(cfg, log=say)
    ic0, _ = T2.apply_genome(tmpl, cfg, [0] * (cfg.W * cfg.H * T2.BITS_PER_NODE), False)
    S.OUT = FB.OUT_DIR
    binf, rt = S.finish("fabric_template", ic0)
    all_t = list(rt.logic_tiles) + list(rt.io_tiles) + list(rt.ramb_tiles) + list(rt.ramt_tiles)
    X._wire_cache.clear()
    cont = len(X.contention(rt, all_t))
    allowed = {(x, y, frozenset(e[0])) for r in (tmpl["out_path"], tmpl["in_path"]) for (x, y, e) in r}
    stray = {(t[0], t[1], e[2], e[3]) for t in all_t for e in X.active_entries(rt, *t)
             if (S.SPAN.match(e[3]) or e[1] == "routing") and t != D.P.CLK_TILE
             and (t[0], t[1], frozenset(e[0])) not in allowed}
    say(f"- contention {cont}; stray switches {len(stray)}")
    tmpl["ic"] = G.icebox.iceconfig()
    tmpl["ic"].read_file(os.path.join(FB.OUT_DIR, "fabric_template.asc"))
    ic1, _ = T2.apply_genome(tmpl, cfg, T2.random_genome(cfg, random.Random(1)), True)
    ic1.write_file(os.path.join(FB.OUT_DIR, "cb.asc"))
    cb = "No errors found" in G.run(f"icebox_colbuf -c {FB.OUT_DIR}/cb.asc 2>&1 || true")
    say(f"- colbuf invariance: {'OK' if cb else 'CHANGED'}")
    pickle.dump({"cfg": cfg.__dict__, "tmpl": tmpl}, open(os.path.join(FB.OUT_DIR, "template.pkl"), "wb"))
    TC.T2.OUT_DIR = FB.OUT_DIR
    nbad = 0
    for i in range(4):
        _, bad, s3, s4 = TC.build_and_check(cfg, tmpl, T2.random_genome(cfg, random.Random(10 + i)), i % 2 == 0, f"rand{i}")
        nbad += bool(bad) or not (s3[0] and s4[0])
        if bad or not (s3[0] and s4[0]):
            say(f"  rand{i}: {bad[:3]} {s3} {s4}")
    say(f"- tracer + interlock, 4 random genomes: {'OK' if nbad == 0 else f'{nbad} FAIL'}")
    eps = FB.delay_line_corpus(3, 4, cycles=64)
    bits = [b for e in eps for b in e]
    comb_copy = {(u, v): {"A": 0, "B": 0, "f": 0, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    path = FB.path_row0_lastcol(cfg)
    for i in range(1, len(path)):
        prev, p = path[i - 1], path[i]
        face = {v: k for k, v in T2.DV.items()}[(prev[0] - p[0], prev[1] - p[1])]
        comb_copy[p] = {"A": T2.DIRS.index(face), "B": T2.DIRS.index(face), "f": T2.BUF, "reg": 0}
    tests = [("copy_comb", T2.encode(cfg, comb_copy)), ("delay8", FB.delay_reference(cfg, 8)),
             ("delay3", FB.delay_reference(cfg, 3)), ("const0", FB.constant_genome(cfg, 0)),
             ("const1", FB.constant_genome(cfg, 1))]
    for k in range(3):
        r = random.Random(40 + k)
        g = T2.dag_genome(cfg, r, "WS", reg_prob=0.4)
        tests.append((f"dagWS_reg{k}", g))
    say()
    say("| genome | tracer/interlock | pin sim == Step model (bits) | balanced accuracy (delay 8) | ones in output |")
    say("|---|---|---|---|---|")
    allok = True
    for name, g in tests:
        _, bad, s3, s4 = TC.build_and_check(cfg, tmpl, g, True, name)
        hw = stream_sim(cfg, name, bits)
        # yosys' clock starts low: the netlist sees one extra rising edge with input 0 before bits[0]
        # (a testbench artifact; the stream firmware gives no such edge) -> model the same leading cycle
        model, conv = FB.simulate_stream(cfg, g, [0] + bits)
        model = model[1:]
        n = len(hw)
        ok = conv and hw == model[:n]
        allok &= ok and not bad and s3[0] and s4[0]
        ba = FB.score_delay(eps, model, 8)
        say(f"| {name} | {'OK' if not bad and s3[0] and s4[0] else 'FAIL'} | {'match' if ok else 'MISMATCH'} ({n}) | "
            f"{ba:.4f} | {sum(model)} |")
        if not ok:
            diff = [i for i in range(n) if hw[i] != model[i]][:8]
            say(f"  first differences at cycles {diff}: hw {[hw[i] for i in diff]} model {[model[i] for i in diff]}")
    say()
    final = cont == 0 and not stray and cb and nbad == 0 and allok
    say(f"ALL OFFLINE CHECKS: {'PASS' if final else 'FAIL'}")
    open(os.path.join(ROOT, "FABRIC_CHECK.md"), "w").write("\n".join(MD) + "\n")


if __name__ == "__main__":
    main()
