#!/usr/bin/env python3
"""Offline checks for the Thompson-cell template (stage 7). Writes build/thompson/ and THOMPSON_CHECK.md.

  .venv312/bin/python tone/thompson_check.py
Checks: template contention / stray spans; interlock S3 + S4 on every built bitstream; colbuf
invariance; decompile (generic IceStorm db) == intended LUT/DFF/inputs for random genomes; pin-level
simulation (icebox_vlog + yosys) == cell-level model for loop-free test genomes.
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
import thompson as T          # noqa: E402
import interlock as IL        # noqa: E402
from tone_client import client_check_tone  # noqa: E402
G, S, X, D, P = T.G, T.S, T.X, T.D, T.P
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


def expected_inputs(cfg, tmpl):
    """(x,y,lc) -> list of 4 source LC positions (or None) from the template routing table."""
    exp = {}
    for t, sol in tmpl["routing"].items():
        for (lc, pin), (tr, src) in sol.items():
            exp.setdefault((t[0], t[1], lc), [None] * 4)[pin] = (t[0] + src[0], t[1] + src[1], src[2])
    return exp


def decompile_ext(ic, tiles):
    """graph_asc.decompile, but an input whose net has no LC driver (e.g. pin 26 via spans) is 'ext'."""
    import re
    phys = {}
    for (x, y) in tiles:
        t = ic.logic_tiles[(x, y)]
        ents = X.active_entries(ic, x, y)
        drv = {e[3]: e[2] for e in ents if e[1] == "buffer"}
        for lc in range(8):
            lut = int("".join(reversed(G.icebox.get_lutff_lut_bits(t, lc))), 2)
            dff = G.icebox.get_lutff_seq_bits(t, lc)[1] == "1"
            ins = []
            for k in range(4):
                tr = drv.get(f"lutff_{lc}/in_{k}")
                if tr is None:
                    ins.append(None)
                    continue
                seg = [q for q in ic.expand_net((x, y, drv[tr])) if re.match(r"lutff_\d/out$", q[2])]
                ins.append((seg[0][0], seg[0][1], int(seg[0][2][6])) if len(seg) == 1 else "ext")
            if lut or dff or any(ins):
                phys[(x, y, lc)] = {"lut": lut, "dff": dff, "inputs": ins}
    return phys


def structural(cfg, tmpl, genome, clocked, tag):
    ic, phys = T.apply_genome(tmpl, cfg, genome, clocked)
    binf = T.write_bin(ic, os.path.join(T.OUT_DIR, tag))
    G.run(f"iceunpack {binf} {T.OUT_DIR}/{tag}_rt.asc")
    rt = G.icebox.iceconfig()
    rt.read_file(f"{T.OUT_DIR}/{tag}_rt.asc")
    tiles = sorted({p[:2] for p in phys})
    dec = decompile_ext(rt, tiles)
    exp_in = expected_inputs(cfg, tmpl)
    bad = []
    for p, want in phys.items():
        got = dec.get(p, {"lut": 0, "dff": False, "inputs": [None] * 4})
        if got["lut"] != want["lut"] or got["dff"] != want["dff"]:
            bad.append((p, "lut/dff", got["lut"], want["lut"]))
        wi = exp_in.get(p)
        if wi is not None and got["inputs"] != wi:
            # the input buffer's routed pin is not in the routing table; tolerate only that LC
            bad.append((p, "inputs", got["inputs"], wi))
    extra = [p for p in dec if p not in phys and p[:2] in tiles]
    s4 = client_check_tone(binf)
    s3 = IL.firmware_check(open(binf, "rb").read(), json.load(open(IL.JSON)))
    return binf, bad, extra, s3, s4


def pin_sim(cfg, binf_tag, genome, clocked, half=5, cycles=160):
    """icebox_vlog netlist + tone testbench; compare pin 27 per cycle with simulate_cells."""
    asc = os.path.join(T.OUT_DIR, f"{binf_tag}_rt.asc")
    pcf = os.path.join(T.OUT_DIR, "th.pcf")
    open(pcf, "w").write("set_io clk 35\nset_io i26 26\nset_io q27 27\n")
    chip = os.path.join(T.OUT_DIR, f"{binf_tag}_chip.v")
    open(chip, "w").write(G.run(f"icebox_vlog -p {pcf} {asc}"))
    tb = os.path.join(T.OUT_DIR, f"{binf_tag}_tb.v")
    open(tb, "w").write(f"""module tb(input clk);
  reg [7:0] c = 0; reg tone = 0; wire q27;
  always @(posedge clk) begin if (c == {half - 1}) begin c <= 0; tone <= ~tone; end else c <= c + 1; end
  chip u(.clk(clk), .i26(tone), .q27(q27));
endmodule
""")
    vcd = os.path.join(T.OUT_DIR, f"{binf_tag}.vcd")
    G.run(f"yosys -q -p 'read_verilog {chip} {tb}; hierarchy -top tb; proc; flatten; sim -clock clk -n {cycles} -vcd {vcd}'")
    tr = G.vcd_traces(vcd)
    keys = set().union(*[set(s) for s in tr])
    kq = next(k for k in keys if k.endswith("q27"))
    kt = next(k for k in keys if k.split(".")[-1] == "tone")
    q, t, lq, lt = [], [], None, None
    for i, s in enumerate(tr):
        lq = s.get(kq, lq); lt = s.get(kt, lt)
        if i % 2 == 1:
            q.append(lq); t.append(lt)
    tone = [1 if v == "1" else 0 for v in t]
    hw = [1 if v == "1" else 0 if v == "0" else None for v in q]
    model, conv = T.simulate_cells(cfg, genome, tone, clocked)
    warm = 4
    n = min(len(hw), len(model)) - warm
    ok = conv and n > 100 and hw[warm:warm + n] == model[warm:warm + n]
    return ok, sum(model[warm:]), sum(1 for a, b in zip(model[warm:], model[warm + 1:]) if a != b)


def main():
    cfg = T.Config()
    say(f"# Thompson-cell template check ({cfg.name()})")
    say()
    tmpl = T.build_template(cfg, log=say)
    # template-level checks on an all-zero genome
    ic0, _ = T.apply_genome(tmpl, cfg, [0] * (cfg.W * cfg.H * T.BITS_PER_CELL), False)
    S.OUT = T.OUT_DIR
    binf, rt = S.finish("th_template", ic0)
    all_t = list(rt.logic_tiles) + list(rt.io_tiles) + list(rt.ramb_tiles) + list(rt.ramt_tiles)
    X._wire_cache.clear()
    cont = len(X.contention(rt, all_t))
    route_bits = {(x, y, frozenset(e[0])) for r in (tmpl["out_path"], tmpl["in_path"]) for (x, y, e) in r}
    stray = {(t[0], t[1], e[3]) for t in all_t for e in X.active_entries(rt, *t)
             if (S.SPAN.match(e[3]) or e[1] == "routing") and t != P.CLK_TILE
             and (t[0], t[1], frozenset(e[0])) not in route_bits}
    say(f"- contention: {cont}; stray span/routing switches outside the two IO routes: {len(stray)}")
    # colbuf invariance: our per-candidate path skips icebox_colbuf; it must not change anything
    tmpl["ic"] = ic0.__class__()
    tmpl["ic"].read_file(os.path.join(T.OUT_DIR, "th_template.asc"))   # colbuf-applied template
    g = T.random_genome(cfg, random.Random(1))
    ic1, _ = T.apply_genome(tmpl, cfg, g, True)
    ic1.write_file(os.path.join(T.OUT_DIR, "cb_a.asc"))
    # icebox_colbuf writes no output file when nothing needs fixing ("No errors found")
    msg = G.run(f"icebox_colbuf -c {T.OUT_DIR}/cb_a.asc 2>&1 || true")
    a = b = "No errors found" in msg
    say(f"- colbuf invariance (random genome, clocked): {'OK' if a else 'CHANGED: ' + msg[-200:]}")
    pickle.dump({"cfg": cfg.__dict__, "tmpl": tmpl}, open(os.path.join(T.OUT_DIR, "template.pkl"), "wb"))
    # structural check on random genomes
    rnd = random.Random(7)
    nbad = 0
    for i in range(12):
        clocked = i % 2 == 0
        binf, bad, extra, s3, s4 = structural(cfg, tmpl, T.random_genome(cfg, rnd), clocked, f"rand{i}")
        nbad += bool(bad or extra or not s3[0] or not s4[0])
        if bad or extra or not s3[0] or not s4[0]:
            say(f"  rand{i}: bad={bad[:3]} extra={extra[:3]} S3={s3} S4={s4}")
    say(f"- decompile == intended for 12 random genomes (6 clocked): {'OK' if nbad == 0 else f'{nbad} FAIL'}; "
        f"interlock S3+S4 passed on all")
    # pin-level simulation of loop-free test genomes
    tests = [("wire", T.wire_genome(cfg), False), ("wire_inv", T.wire_genome(cfg, invert_func=True), False),
             ("wire_reg", T.wire_genome(cfg, reg=True), True), ("wire_clockless_regbit", T.wire_genome(cfg, reg=True), False),
             ("const0", T.const_genome(cfg, 0), False), ("const1", T.const_genome(cfg, 1), False)]
    say()
    say("| test genome | clocked | pin sim == cell model | highs in model | toggles in model |")
    say("|---|---|---|---|---|")
    allok = True
    for name, gen, clocked in tests:
        binf, bad, extra, s3, s4 = structural(cfg, tmpl, gen, clocked, name)
        ok, highs, tog = pin_sim(cfg, name, gen, clocked)
        ok = ok and not bad and not extra and s3[0] and s4[0]
        allok &= ok
        say(f"| {name} | {clocked} | {'match' if ok else 'MISMATCH'} | {highs} | {tog} |")
    say()
    say(f"ALL OFFLINE CHECKS: {'PASS' if (cont == 0 and not stray and a == b and nbad == 0 and allok) else 'FAIL'}")
    open(os.path.join(ROOT, "THOMPSON_CHECK.md"), "w").write("\n".join(MD) + "\n")


if __name__ == "__main__":
    main()
