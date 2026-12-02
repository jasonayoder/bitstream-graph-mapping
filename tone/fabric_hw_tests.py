#!/usr/bin/env python3
"""Staged hardware tests for the digital-task fabric + `stream` firmware (docs/17 P4).

    .venv312/bin/python tone/fabric_hw_tests.py --stage all --dry-run      # offline: build, verify, model
    ICEFARM_SERIAL=<board> .venv312/bin/python tone/fabric_hw_tests.py --stage S0   # one stage on hardware
Stream: 16 Markov episodes x 128 cycles (2,048 bits) at 1 MHz, zero start. "exact" = hardware output
bits == Step() model bits, every cycle.
  S0 plumbing  : combinational copy input -> output (exact, output = input bit of the same cycle)
  S1 constants : all-0 / all-1 output (exact)
  S2 zero start: toggle flip-flop at the output (exact: 1,0,1,0,... only if no clock edge preceded cycle 0)
  S3 references: delay line d = 8 (exact, balanced accuracy 1.0), d = 3, d = 0 (exact)
  S4 loop-free : 4 random W/S genomes with registers (exact)
  S5 loops     : 6 random genomes (status ok; agreement with the model logged as the reality gap)
Results -> build/fabric/hw_tests.jsonl. Health check after every stage; stop at the first unexpected result.
"""
import argparse
import atexit
import json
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
import fabric as FB                        # noqa: E402
FB.use_out_dir()
import twoin as T2                         # noqa: E402
import stream_client as SC                 # noqa: E402
from tone_client import client_check_tone  # noqa: E402


def genomes(cfg):
    path = FB.path_row0_lastcol(cfg)
    comb = {(u, v): {"A": 0, "B": 0, "f": 0, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    for i in range(1, len(path)):
        prev, p = path[i - 1], path[i]
        face = {v: k for k, v in T2.DV.items()}[(prev[0] - p[0], prev[1] - p[1])]
        comb[p] = {"A": T2.DIRS.index(face), "B": T2.DIRS.index(face), "f": T2.BUF, "reg": 0}
    tog = {(u, v): {"A": 0, "B": 0, "f": 0, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    o = cfg.out_node
    q = (o[0], o[1] - 1)
    tog[o] = {"A": T2.DIRS.index("S"), "B": T2.DIRS.index("S"), "f": T2.INV, "reg": 1}   # P <= not Q
    tog[q] = {"A": T2.DIRS.index("N"), "B": T2.DIRS.index("N"), "f": T2.BUF, "reg": 0}   # Q = P
    st = {"S0": [("copy_comb", T2.encode(cfg, comb), "exact")],
          "S1": [("const0", FB.constant_genome(cfg, 0), "exact"), ("const1", FB.constant_genome(cfg, 1), "exact")],
          "S2": [("toggle_ff", T2.encode(cfg, tog), "exact")],
          "S3": [("delay8", FB.delay_reference(cfg, 8), "exact_ba1"), ("delay3", FB.delay_reference(cfg, 3), "exact"),
                 ("delay0", FB.delay_reference(cfg, 0), "exact")],
          "S4": [(f"dagWS_reg{k}", T2.dag_genome(cfg, random.Random(40 + k), "WS", reg_prob=0.4), "exact") for k in range(4)],
          "S5": [(f"random{k}", T2.random_genome(cfg, random.Random(70 + k)), "any") for k in range(6)]}
    return st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["S0", "S1", "S2", "S3", "S4", "S5", "all"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    d = pickle.load(open(os.path.join(FB.OUT_DIR, "template.pkl"), "rb"))
    cfg, tmpl = FB.config(), d["tmpl"]
    eps = FB.delay_line_corpus(2026120101, 16, cycles=128)
    bits = [b for e in eps for b in e]
    st = genomes(cfg)
    names = list(st) if a.stage == "all" else [a.stage]
    if not a.dry_run and a.stage == "all":
        raise SystemExit("on hardware run one stage at a time (health check in between)")
    cases = []
    for sname in names:
        for name, g, kind in st[sname]:
            ic, _ = T2.apply_genome(tmpl, cfg, g, clocked=True)
            p = T2.write_bin(ic, os.path.join(FB.OUT_DIR, f"hw_{name}"))
            os.remove(os.path.join(FB.OUT_DIR, f"hw_{name}.asc"))
            ok, why = client_check_tone(p)
            if not ok:
                raise SystemExit(f"client verifier refused {p}: {why}")
            model, conv = FB.simulate_stream(cfg, g, bits)
            cases.append((sname, name, p, kind, model, conv))
    print(f"{len(cases)} bitstreams built and verified (S4 ok); model: " +
          ", ".join(f"{c[1]} BA {FB.score_delay(eps, c[4], 8):.3f}{'' if c[5] else ' (no settle)'}" for c in cases))
    if a.dry_run:
        return
    serial = os.environ["ICEFARM_SERIAL"]
    signal.signal(signal.SIGALRM, lambda *x: (_ for _ in ()).throw(TimeoutError("hw test cap")))
    signal.alarm(900)
    import logging
    logger = logging.getLogger("fhw"); logger.setLevel(logging.WARNING); logger.addHandler(logging.StreamHandler(sys.stdout))
    client = SC.StreamClient("http://localhost:8080", f"bitstream-mapping-claude-fhw-{os.getpid()}", logger)
    atexit.register(client.stop)
    signal.signal(signal.SIGTERM, lambda *x: sys.exit(143))
    got = None
    for _ in range(20):
        got = client.reserveSpecific([serial])
        if got and list(got) == [serial]:
            break
        time.sleep(10)
    assert got and list(got) == [serial], got
    hdr = SC.header(bits, 1000000)
    items = [(c[2], hdr) for c in cases]
    res = {}
    for r in client.evaluate(items, verify=False, result_timeout=120):        # verified above
        k = next(j for j, (p, h) in enumerate(items) if p == r.evaluation.filepath)
        res[k] = r.value
    out = open(os.path.join(FB.OUT_DIR, "hw_tests.jsonl"), "a")
    fails = []
    for k, (sname, name, p, kind, model, conv) in enumerate(cases):
        v = res.get(k)
        out.write(json.dumps({"time": time.time(), "serial": serial, "stage": sname, "case": name, "value": v}) + "\n")
        if not isinstance(v, dict) or v.get("status") != "ok" or "out" not in v:
            print(f"{name:14s} status {v}"); fails.append(name); continue
        hw = SC.decode(v["out"], len(bits))
        agree = sum(1 for x, y in zip(hw, model) if x == y) / len(bits)
        ba = FB.score_delay(eps, hw, 8)
        first = next((i for i in range(len(bits)) if hw[i] != model[i]), None)
        if kind.startswith("exact"):
            ok = hw == model and (kind != "exact_ba1" or ba == 1.0)
        else:
            ok = True
        fails += [] if ok else [name]
        print(f"{name:14s} agree with model {agree:.4f} | BA(delay 8) {ba:.4f} | ones {sum(hw)} | "
              f"first diff {first} | {'PASS' if ok else 'FAIL'}", flush=True)
    print("STAGE", a.stage, "PASS" if not fails else f"FAIL: {fails}")


if __name__ == "__main__":
    main()
