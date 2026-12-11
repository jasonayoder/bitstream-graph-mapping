#!/usr/bin/env python3
"""Thompson calibration (eqn. 1 k1/k2) from a measured input-copy circuit, then a held-out test.

    ICEFARM_SERIAL=C47D0549D1C3DCA2 .venv312/bin/python tone/calibrate_wire.py
Phase 1: the Thompson-cell wire genome (input -> output copy), 6 policy-C sequences, clock on and off.
         k1, k2 = fitness.calibrate(pooled segments) so that the copy scores 0 (Thompson's procedure).
Phase 2: fresh sequences (3 per clock mode): wire, inverted wire, const0, const1 scored raw and calibrated.
Writes tone/calibration_<serial>.json (used by evolve.py --calibrated) and build/thompson/calibration.jsonl.
"""
import atexit
import json
import logging
import os
import pickle
import signal
import statistics as st
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import thompson as T                     # noqa: E402
import twoin as T2                       # noqa: E402
import fitness as F                      # noqa: E402
import sequence as SQ                    # noqa: E402
from tone_client import ToneClient       # noqa: E402

SERIAL = os.environ["ICEFARM_SERIAL"]
FA, FB = 1000, 10000
GRID = sys.argv[1] if len(sys.argv) > 1 else "thompson"      # thompson | twoin
if GRID == "thompson":
    M = T
    cfg = T.Config()
    gen = {"wire": T.wire_genome(cfg), "wire_inv": T.wire_genome(cfg, invert_func=True),
           "const0": T.const_genome(cfg, 0), "const1": T.const_genome(cfg, 1)}
else:
    M = T2
    cfg = T2.Config()
    short = [(u, cfg.H - 1) for u in range(cfg.in_node[0], cfg.out_node[0] + 1)]
    z = {(u, v): {"A": 0, "B": 0, "f": 0, "reg": 0} for u in range(cfg.W) for v in range(cfg.H)}
    one = {k: dict(v) for k, v in z.items()}; one[cfg.out_node]["f"] = 0b1111
    gen = {"wire": T2.path_genome(cfg, short), "wire_inv": T2.path_genome(cfg, short, f_first=T2.INV),
           "const0": T2.encode(cfg, z), "const1": T2.encode(cfg, one)}
tmpl = pickle.load(open(os.path.join(M.OUT_DIR, "template.pkl"), "rb"))["tmpl"]
bins = {}
for name, g in gen.items():
    for clk in (1, 0):
        ic, _ = M.apply_genome(tmpl, cfg, g, clocked=bool(clk))
        bins[(name, clk)] = M.write_bin(ic, os.path.join(M.OUT_DIR, f"cal_{name}_clk{clk}"))

signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError("calibration cap")))
signal.alarm(1200)
logger = logging.getLogger("cal"); logger.setLevel(logging.WARNING); logger.addHandler(logging.StreamHandler(sys.stdout))
client = ToneClient("http://localhost:8080", f"bitstream-mapping-claude-cal-{os.getpid()}", logger)
atexit.register(client.stop)
signal.signal(signal.SIGTERM, lambda *x: sys.exit(143))
got = None
for _ in range(20):
    got = client.reserveSpecific([SERIAL])
    if got and list(got) == [SERIAL]:
        break
    time.sleep(10)
assert got and list(got) == [SERIAL], got
log = open(os.path.join(M.OUT_DIR, "calibration.jsonl"), "a")


def run(items_meta):
    items = [(bins[(n, clk)], SQ.header(seq, FA, FB, clk=clk, report="high")) for n, clk, seq, _ in items_meta]
    res = {}
    for r in client.evaluate(items, result_timeout=120):
        k = next(j for j, (p, h) in enumerate(items) if p == r.evaluation.filepath and h == r.evaluation.header)
        res[k] = r.value
    out = []
    for k, (n, clk, seq, tag) in enumerate(items_meta):
        v = res.get(k)
        log.write(json.dumps({"time": time.time(), "phase": tag, "case": n, "clk": clk, "value": v}) + "\n")
        assert isinstance(v, dict) and v.get("status") == "ok", (n, clk, v)
        out.append((n, clk, v["segments"]))
    return out


# phase 1: calibration measurements
p1 = [("wire", clk, SQ.policy_c(seed=500 + i, fa=FA, fb=FB), "cal") for clk in (1, 0) for i in range(6)]
r1 = run(p1)
cal = {}
for clk in (1, 0):
    segs = [s for n, c, ss in r1 if c == clk for s in ss]
    k1, k2 = F.calibrate(segs)
    raw_each = [F.fitness_thompson(ss) for n, c, ss in r1 if c == clk]
    cal[f"clk{clk}"] = {"k1": k1, "k2": k2, "n_evals": 6, "raw_wire_mean": st.mean(raw_each)}
    print(f"clk={clk}: k1 = {k1:.8f}, k2 = {k2:.8f} (k1/k2 - 1 = {k1 / k2 - 1:+.2e}); raw wire fitness "
          f"{st.mean(raw_each):.2e} +- {st.pstdev(raw_each):.1e}")
json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "serial": SERIAL, "circuit": f"{GRID} wire genome",
           "template": cfg.name(), "fa": FA, "fb": FB, "readout": "high_us/dur_us, tonesrc=gpout", **cal},
          open(os.path.join(HERE, f"calibration_{SERIAL}.json" if GRID == "thompson"
                            else f"calibration_{SERIAL}_{GRID}.json"), "w"), indent=1)

# phase 2: held-out test with fresh sequences
p2 = [(n, clk, SQ.policy_c(seed=700 + i, fa=FA, fb=FB), "test") for clk in (1, 0) for i in range(3)
      for n in ("wire", "wire_inv", "const0", "const1")]
r2 = run(p2)
print(f"\n{'case':10s} clk   raw fitness (3 fresh sequences)              calibrated fitness")
for n in ("wire", "wire_inv", "const0", "const1"):
    for clk in (1, 0):
        c = cal[f"clk{clk}"]
        ss = [x for nn, cc, x in r2 if nn == n and cc == clk]
        raw = [F.fitness_thompson(s) for s in ss]
        calf = [F.fitness_thompson(s, c["k1"], c["k2"]) for s in ss]
        print(f"{n:10s} {clk}    " + " ".join(f"{x:.2e}" for x in raw) + "        " + " ".join(f"{x:.2e}" for x in calf))
