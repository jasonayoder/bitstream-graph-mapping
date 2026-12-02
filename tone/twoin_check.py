#!/usr/bin/env python3
"""Offline checks for the two-input full-fabric template (docs/15). Report: TWOIN_CHECK.md.

    .venv312/bin/python tone/twoin_check.py
1. template: contention 0, no stray span/routing switches (only crossing paths + IO routes), colbuf OK
2. per-(A,B) table: all 16 combinations routable for all 660 nodes (done while building)
3. net tracer (follows ACTIVE switches through spans): every node input pin is driven by the intended
   source LC (neighbour, crossing source, or the input buffer) for random genomes
4. pin-level simulation (icebox_vlog + yosys) == node model for loop-free genomes (W/S and E/N families,
   with and without registers) and both serpentine path genomes (which together use the crossings)
5. interlock S3 + S4 and size on every bitstream; crossing coverage of the two serpentines
"""
import json
import os
import pickle
import random
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import twoin as T2            # noqa: E402
import interlock as IL        # noqa: E402
from tone_client import client_check_tone  # noqa: E402
G, S, D = T2.G, T2.S, T2.D
X = S.X
MD = []


def say(s=""):
    print(s, flush=True)
    MD.append(s)


# ------------------------------------------------------------------ net tracer through active switches
class Tracer:
    def __init__(self, ic):
        self.ic = ic
        self.act = {}
        self.netcache = {}

    def active(self, x, y):
        if (x, y) not in self.act:
            self.act[(x, y)] = [e for e in X.active_entries(self.ic, x, y) if e[1] in ("buffer", "routing")]
        return self.act[(x, y)]

    def net(self, seg):
        if seg not in self.netcache:
            segs = frozenset(self.ic.expand_net(seg))
            for s_ in segs:
                self.netcache[s_] = segs
            self.netcache.setdefault(seg, segs)
        return self.netcache[seg]

    def driver(self, x, y, wire, limit=60):
        """LC (x,y,lc) or 'io:(x,y,z)' that drives `wire` in tile (x,y), following active switches."""
        start = self.net((x, y, wire))
        seen, frontier = {start}, [start]
        for _ in range(limit):
            nxt = []
            for net in frontier:
                for (sx, sy, nm) in net:
                    m = re.match(r"lutff_(\d)/out$", nm)
                    if m:
                        return (sx, sy, int(m.group(1)))
                    m = re.match(r"io_(\d)/D_IN_0$", nm)
                    if m:
                        return f"io:{(sx, sy, int(m.group(1)))}"
                tiles = {(sx, sy) for (sx, sy, _) in net}
                names = {(sx, sy, nm) for (sx, sy, nm) in net}
                for (tx, ty) in tiles:
                    if (tx, ty) not in self.ic.logic_tiles and (tx, ty) not in self.ic.ramb_tiles and \
                            (tx, ty) not in self.ic.ramt_tiles and (tx, ty) not in self.ic.io_tiles:
                        continue
                    for e in self.active(tx, ty):
                        if (tx, ty, e[3]) in names:
                            cand = (tx, ty, e[2])
                        elif e[1] == "routing" and (tx, ty, e[2]) in names:
                            cand = (tx, ty, e[3])
                        else:
                            continue
                        n2 = self.net(cand)
                        if n2 not in seen:
                            seen.add(n2)
                            nxt.append(n2)
            if not nxt:
                return None
            frontier = nxt
        return None


def build_and_check(cfg, tmpl, genome, clocked, tag, trace=True):
    ic, phys = T2.apply_genome(tmpl, cfg, genome, clocked)
    binf = T2.write_bin(ic, os.path.join(T2.OUT_DIR, tag))
    G.run(f"iceunpack {binf} {T2.OUT_DIR}/{tag}_rt.asc")
    os.remove(os.path.join(T2.OUT_DIR, f"{tag}.asc"))
    bad = []
    if trace:
        rt = G.icebox.iceconfig()
        rt.read_file(f"{T2.OUT_DIR}/{tag}_rt.asc")
        tr = Tracer(rt)
        nodes = T2.effective_nodes(cfg, genome)
        for (u, v), n in nodes.items():
            x, y = cfg.tile(u, v)
            t = rt.logic_tiles[(x, y)]
            lc = cfg.node_lc
            lut = int("".join(reversed(G.icebox.get_lutff_lut_bits(t, lc))), 2)
            want = phys[(x, y, lc)]
            if lut != want["lut"] or (G.icebox.get_lutff_seq_bits(t, lc)[1] == "1") != want["dff"]:
                bad.append(((u, v), "lut/dff"))
            faces = T2.face_sources(cfg, u, v)
            sol = tmpl["combos"][(u, v)][(n["A"], n["B"])]
            for d, (p, track, sig) in sol.items():
                got = tr.driver(x, y, f"lutff_{lc}/in_{p}")
                s_ = faces[d]
                if s_[0] == "input":
                    exp = (x, y, cfg.buf_lc)
                else:
                    nx, ny = cfg.tile(*s_[1])
                    exp = (nx, ny, cfg.node_lc)
                if got != exp:
                    bad.append(((u, v), d, got, exp))
        # input buffer must be driven by pin 26's IO cell
        bx, by = cfg.tile(*cfg.in_node)
        got = tr.driver(bx, by, f"lutff_{cfg.buf_lc}/in_{tmpl['in_k']}")
        if got != f"io:{D.IN_LOC}":
            bad.append(("input buffer", got))
    s4 = client_check_tone(binf)
    s3 = IL.firmware_check(open(binf, "rb").read(), json.load(open(IL.JSON)))
    return binf, bad, s3, s4


def pin_sim(cfg, tag, genome, clocked, half=5, cycles=120):
    asc = os.path.join(T2.OUT_DIR, f"{tag}_rt.asc")
    pcf = os.path.join(T2.OUT_DIR, "pins.pcf")
    open(pcf, "w").write("set_io clk 35\nset_io i26 26\nset_io q27 27\n")
    chip = os.path.join(T2.OUT_DIR, f"{tag}_chip.v")
    open(chip, "w").write(G.run(f"icebox_vlog -p {pcf} {asc}"))
    tb = os.path.join(T2.OUT_DIR, f"{tag}_tb.v")
    open(tb, "w").write(f"""module tb(input clk);
  reg [7:0] c = 0; reg tone = 0; wire q27;
  always @(posedge clk) begin if (c == {half - 1}) begin c <= 0; tone <= ~tone; end else c <= c + 1; end
  chip u(.clk(clk), .i26(tone), .q27(q27));
endmodule
""")
    vcd = os.path.join(T2.OUT_DIR, f"{tag}.vcd")
    G.run(f"yosys -q -p 'read_verilog {chip} {tb}; hierarchy -top tb; proc; flatten; sim -clock clk -n {cycles} -vcd {vcd}'")
    trs = G.vcd_traces(vcd)
    keys = set().union(*[set(s_) for s_ in trs])
    kq = next(k for k in keys if k.endswith("q27"))
    kt = next(k for k in keys if k.split(".")[-1] == "tone")
    q, t, lq, lt = [], [], None, None
    for i, s_ in enumerate(trs):
        lq = s_.get(kq, lq); lt = s_.get(kt, lt)
        if i % 2 == 1:
            q.append(lq); t.append(lt)
    tone = [1 if v == "1" else 0 for v in t]
    hw = [1 if v == "1" else 0 if v == "0" else None for v in q]
    model, conv = T2.simulate_nodes(cfg, genome, tone, clocked)
    warm = 4
    n = min(len(hw), len(model)) - warm
    for f in (chip, tb, vcd):
        os.remove(f)
    return conv and n > 80 and hw[warm:warm + n] == model[warm:warm + n], sum(model[warm:]), \
        sum(1 for a, b in zip(model[warm:], model[warm + 1:]) if a != b)


def main():
    cfg = T2.Config()
    say(f"# Two-input full-fabric template check ({cfg.name()})")
    say()
    tmpl = T2.build_template(cfg, log=say)
    ic0, _ = T2.apply_genome(tmpl, cfg, [0] * (cfg.W * cfg.H * T2.BITS_PER_NODE), False)
    S.OUT = T2.OUT_DIR
    binf, rt = S.finish("twoin_template", ic0)
    all_t = list(rt.logic_tiles) + list(rt.io_tiles) + list(rt.ramb_tiles) + list(rt.ramt_tiles)
    X._wire_cache.clear()
    cont = len(X.contention(rt, all_t))
    allowed = {(x, y, frozenset(e[0])) for (x, y, e) in tmpl["switches"]}
    allowed |= {(x, y, frozenset(e[0])) for r in (tmpl["out_path"], tmpl["in_path"]) for (x, y, e) in r}
    stray = {(t[0], t[1], e[2], e[3]) for t in all_t for e in X.active_entries(rt, *t)
             if (S.SPAN.match(e[3]) or e[1] == "routing") and t != D.P.CLK_TILE
             and (t[0], t[1], frozenset(e[0])) not in allowed}
    say(f"- contention: {cont}; stray span/routing switches outside crossings + IO routes: {len(stray)}"
        + (f" e.g. {sorted(stray)[:3]}" if stray else ""))
    tmpl["ic"] = G.icebox.iceconfig()
    tmpl["ic"].read_file(os.path.join(T2.OUT_DIR, "twoin_template.asc"))
    g = T2.random_genome(cfg, random.Random(1))
    ic1, _ = T2.apply_genome(tmpl, cfg, g, True)
    ic1.write_file(os.path.join(T2.OUT_DIR, "cb.asc"))
    msg = G.run(f"icebox_colbuf -c {T2.OUT_DIR}/cb.asc 2>&1 || true")
    cb = "No errors found" in msg
    say(f"- colbuf invariance (random genome, clocked): {'OK' if cb else 'CHANGED'}")
    pickle.dump({"cfg": cfg.__dict__, "tmpl": tmpl}, open(os.path.join(T2.OUT_DIR, "template.pkl"), "wb"))
    # crossing coverage of the serpentines
    cross = {(src, dst) for src, dst, _, _ in T2.crossings(cfg)}
    used = set()
    for ph in (0, 1):
        p = T2.serpentine(cfg, ph)
        for a, b in zip(p, p[1:]):
            ta, tb = cfg.tile(*a), cfg.tile(*b)
            if (ta, tb) in cross:
                used.add((ta, tb))
    say(f"- serpentines use {len(used)}/{len(cross)} crossings (both phases together); unused: "
        f"{sorted(cross - used)}")
    # structural trace on random genomes
    rnd = random.Random(7)
    nbad = 0
    for i in range(6):
        binf, bad, s3, s4 = build_and_check(cfg, tmpl, T2.random_genome(cfg, rnd), i % 2 == 0, f"rand{i}")
        ok = not bad and s3[0] and s4[0]
        nbad += not ok
        if not ok:
            say(f"  rand{i}: bad={bad[:4]} S3={s3} S4={s4}")
    say(f"- tracer: every node input driven by its intended source, 6 random genomes (3 clocked): "
        f"{'OK' if nbad == 0 else f'{nbad} FAIL'}; interlock S3+S4 + size OK on all")
    # pin-level simulation
    binf, bad, s3, s4 = build_and_check(cfg, tmpl, T2.crossing_genome(cfg), False, "all_crossings")
    nbad += bool(bad)
    say(f"- tracer, genome that reads every crossing (all {len(cross)} span paths): "
        f"{'OK' if not bad else 'FAIL ' + str(bad[:4])}")
    tests = [("dag_WN_x1", T2.wn_genome(cfg, random.Random(31)), False),
             ("dag_WN_x2", T2.wn_genome(cfg, random.Random(32)), False),
             ("dag_WN_xreg", T2.wn_genome(cfg, random.Random(33), 0.3, True), True),
             ("dag_WS", T2.dag_genome(cfg, random.Random(11), "WS"), False),
             ("dag_EN", T2.dag_genome(cfg, random.Random(12), "EN"), False),
             ("dag_WS_reg", T2.dag_genome(cfg, random.Random(13), "WS", reg_prob=0.3), True),
             ("dag_EN_reg", T2.dag_genome(cfg, random.Random(14), "EN", reg_prob=0.3), True),
             ("serp0", T2.path_genome(cfg, T2.serpentine(cfg, 0)), False),
             ("serp1", T2.path_genome(cfg, T2.serpentine(cfg, 1)), False),
             ("serp0_inv", T2.path_genome(cfg, T2.serpentine(cfg, 0), f_first=T2.INV), False)]
    say()
    say("| test genome | clocked | tracer | interlock | pin sim == node model | highs | toggles |")
    say("|---|---|---|---|---|---|---|")
    allok = True
    for name, gen, clocked in tests:
        binf, bad, s3, s4 = build_and_check(cfg, tmpl, gen, clocked, name)
        ok, highs, tog = pin_sim(cfg, name, gen, clocked)
        allok &= ok and not bad and s3[0] and s4[0]
        say(f"| {name} | {clocked} | {'OK' if not bad else 'FAIL ' + str(bad[:2])} | "
            f"{'OK' if s3[0] and s4[0] else 'FAIL'} | {'match' if ok else 'MISMATCH'} | {highs} | {tog} |")
    say()
    final = cont == 0 and not stray and cb and nbad == 0 and allok
    say(f"ALL OFFLINE CHECKS: {'PASS' if final else 'FAIL'}")
    open(os.path.join(ROOT, "TWOIN_CHECK.md"), "w").write("\n".join(MD) + "\n")


if __name__ == "__main__":
    main()
