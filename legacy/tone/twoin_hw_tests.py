#!/usr/bin/env python3
"""Staged hardware tests for the two-input full-fabric template (docs/15 section "Hardware test plan").

    .venv312/bin/python tone/twoin_hw_tests.py --stage all --dry-run          # offline: build + verify only
    ICEFARM_SERIAL=<board> .venv312/bin/python tone/twoin_hw_tests.py --stage H1   # one stage on hardware
Stages (run one at a time, health check after each, stop at the first unexpected result):
  H1 controls     : const0 (pin low), const1 (pin high), short wire input -> 3 nodes -> output (copy),
                    short wire inverted, registered short wire (clock on)
  H2 serpentines  : phase 0 / phase 1 / phase 0 inverted: a copy through ~620-660 nodes and 56-60 RAM-column
                    crossings each; edge counts must equal the short wire's (no glitches / no broken link)
  H3 random       : 6 random genomes (loops) clock on and off: status ok only (no expectation on output)
Every bitstream passes the client verifier (S4) before sending; the firmware interlock (S3) checks again.
Results -> build/twoin/hw_tests.jsonl.
"""
import argparse
import atexit
import json
import logging
import os
import pickle
import random
import signal
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import twoin as T2                       # noqa: E402
import fitness as F                      # noqa: E402
import sequence as SQ                    # noqa: E402
from tone_client import client_check_tone  # noqa: E402

FA, FB = 1000, 10000


def stages(cfg):
    iu, top = cfg.in_node[0], cfg.H - 1
    short = [(u, top) for u in range(iu, cfg.out_node[0] + 1)]
    const = {(u, v): {"A": 0, "B": 0, "f": 0, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    c1 = {k: dict(v) for k, v in const.items()}
    c1[cfg.out_node]["f"] = 0b1111
    reg_short = T2.decode(T2.path_genome(cfg, short), cfg)
    reg_short[short[1]]["reg"] = 1
    rnd = random.Random(2027)
    return {
        "H1": [("const0", T2.encode(cfg, const), 1, "low"), ("const1", T2.encode(cfg, c1), 1, "high"),
               ("short_wire", T2.path_genome(cfg, short), 1, "copy"),
               ("short_wire_clk0", T2.path_genome(cfg, short), 0, "copy"),
               ("short_inv", T2.path_genome(cfg, short, f_first=T2.INV), 1, "copy"),
               ("short_reg", T2.encode(cfg, reg_short), 1, "copy")],
        "H2": [("serp0", T2.path_genome(cfg, T2.serpentine(cfg, 0)), 0, "copy_exact"),
               ("serp1", T2.path_genome(cfg, T2.serpentine(cfg, 1)), 0, "copy_exact"),
               ("serp0_inv", T2.path_genome(cfg, T2.serpentine(cfg, 0), f_first=T2.INV), 0, "copy_exact"),
               ("serp0_clk1", T2.path_genome(cfg, T2.serpentine(cfg, 0)), 1, "copy_exact")],
        "H3": [(f"random{i}_clk{clk}", T2.random_genome(cfg, random.Random(100 + i)), clk, "any")
               for i in range(6) for clk in (1, 0)],
    }


def judge(kind, segs, ref_edges):
    hA = sum(s["high_us"] for s in segs if s["tone"] == "A") / sum(s["dur_us"] for s in segs if s["tone"] == "A")
    hB = sum(s["high_us"] for s in segs if s["tone"] == "B") / sum(s["dur_us"] for s in segs if s["tone"] == "B")
    eA = sum(s["edges"] for s in segs if s["tone"] == "A")
    eB = sum(s["edges"] for s in segs if s["tone"] == "B")
    fit = F.fitness_thompson(segs)
    if kind == "low":
        ok = hA < 0.001 and hB < 0.001 and eA == eB == 0
    elif kind == "high":
        ok = hA > 0.999 and hB > 0.999 and eA == eB == 0
    elif kind == "copy":
        ok = 0.45 < hA < 0.55 and 0.45 < hB < 0.55 and fit < 0.01
    elif kind == "copy_exact":
        ok = 0.45 < hA < 0.55 and 0.45 < hB < 0.55 and fit < 0.01 and ref_edges is not None and \
            abs(eA - ref_edges[0]) <= 3 and abs(eB - ref_edges[1]) <= 3
    else:
        ok = True
    return ok, f"fitness {fit:.5f} | high A {hA:.4f} B {hB:.4f} | edges A {eA} B {eB}", (eA, eB)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["H1", "H2", "H3", "all"])
    ap.add_argument("--dry-run", action="store_true", help="build and verify only, no hardware")
    a = ap.parse_args()
    d = pickle.load(open(os.path.join(T2.OUT_DIR, "template.pkl"), "rb"))
    cfg, tmpl = T2.Config(), d["tmpl"]
    st = stages(cfg)
    names = ["H1", "H2", "H3"] if a.stage == "all" else [a.stage]
    if not a.dry_run and a.stage == "all":
        raise SystemExit("on hardware run one stage at a time (health check in between)")
    cases = []
    for sname in names:
        for name, g, clk, kind in st[sname]:
            ic, _ = T2.apply_genome(tmpl, cfg, g, clocked=bool(clk))
            p = T2.write_bin(ic, os.path.join(T2.OUT_DIR, f"hw_{name}"))
            os.remove(os.path.join(T2.OUT_DIR, f"hw_{name}.asc"))
            ok, why = client_check_tone(p)
            if not ok:
                raise SystemExit(f"client verifier refused {p}: {why}")
            cases.append((sname, name, p, clk, kind))
    print(f"{len(cases)} bitstreams built and verified (S4 ok) for stage(s) {names}")
    if a.dry_run:
        return
    serial = os.environ["ICEFARM_SERIAL"]
    from tone_client import ToneClient
    signal.signal(signal.SIGALRM, lambda *x: (_ for _ in ()).throw(TimeoutError("hw test cap")))
    signal.alarm(900)
    logger = logging.getLogger("t2hw"); logger.setLevel(logging.WARNING); logger.addHandler(logging.StreamHandler(sys.stdout))
    client = ToneClient("http://localhost:8080", f"bitstream-mapping-claude-t2hw-{os.getpid()}", logger)
    atexit.register(client.stop)
    signal.signal(signal.SIGTERM, lambda *x: sys.exit(143))
    got = None
    for _ in range(20):
        got = client.reserveSpecific([serial])
        if got and list(got) == [serial]:
            break
        time.sleep(10)
    assert got and list(got) == [serial], got
    seq = SQ.policy_c(seed=4242, fa=FA, fb=FB)
    items = [(p, SQ.header(seq, FA, FB, clk=clk, report="high")) for _, _, p, clk, _ in cases]
    res = {}
    for r in client.evaluate(items, verify=False, result_timeout=120):      # verified above
        k = next(j for j, (p, h) in enumerate(items) if p == r.evaluation.filepath and h == r.evaluation.header)
        res[k] = r.value
    out = open(os.path.join(T2.OUT_DIR, "hw_tests.jsonl"), "a")
    fails, ref = [], None
    for k, (sname, name, p, clk, kind) in enumerate(cases):
        v = res.get(k)
        out.write(json.dumps({"time": time.time(), "serial": serial, "stage": sname, "case": name, "value": v}) + "\n")
        if not isinstance(v, dict) or v.get("status") != "ok":
            print(f"{name:18s} status {v}"); fails.append(name); continue
        if kind == "copy_exact" and ref is None:
            ref = json.load(open(os.path.join(T2.OUT_DIR, "hw_ref_edges.json")))["edges"] \
                if os.path.exists(os.path.join(T2.OUT_DIR, "hw_ref_edges.json")) else None
        ok, txt, edges = judge(kind, v["segments"], ref)
        if name == "short_wire" and ok:
            json.dump({"edges": edges, "seed": 4242}, open(os.path.join(T2.OUT_DIR, "hw_ref_edges.json"), "w"))
        fails += [] if ok else [name]
        print(f"{name:18s} {txt} | {'PASS' if ok else 'FAIL'}", flush=True)
    print("STAGE", a.stage, "PASS" if not fails else f"FAIL: {fails}")


if __name__ == "__main__":
    main()
