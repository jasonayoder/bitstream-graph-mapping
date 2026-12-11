#!/usr/bin/env python3
"""Stage 7 hardware controls for the Thompson-cell template (one board, `tone` state).

    ICEFARM_SERIAL=C47D0549D1C3DCA2 .venv312/bin/python tone/thompson_hw_controls.py
Genomes: wire (input -> output through 4 inverting output stages = copy), wire_inv, const0, const1,
two random genomes; each with the clock on and off. Expectations: wire/inv/const fitness < 0.01;
wire high fraction ~0.5 for both tones; const0 output always high (inverting output stage), const1
always low; every evaluation status ok. Results -> build/thompson/hw_controls.jsonl.
"""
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
import thompson as T                         # noqa: E402
import fitness as F                          # noqa: E402
import sequence as SQ                        # noqa: E402
from tone_client import ToneClient           # noqa: E402

SERIAL = os.environ["ICEFARM_SERIAL"]
FA, FB = 1000, 10000
d = pickle.load(open(os.path.join(T.OUT_DIR, "template.pkl"), "rb"))
cfg, tmpl = T.Config(), d["tmpl"]
rnd = random.Random(2026)
genomes = [("wire", T.wire_genome(cfg)), ("wire_inv", T.wire_genome(cfg, invert_func=True)),
           ("const0", T.const_genome(cfg, 0)), ("const1", T.const_genome(cfg, 1)),
           ("random1", T.random_genome(cfg, rnd)), ("random2", T.random_genome(cfg, rnd))]
cases = []
for name, g in genomes:
    for clk in (1, 0):
        tag = f"hwc_{name}_clk{clk}"
        ic, _ = T.apply_genome(tmpl, cfg, g, clocked=bool(clk))
        cases.append((tag, T.write_bin(ic, os.path.join(T.OUT_DIR, tag)), clk, name))
seq = SQ.policy_c(seed=77, fa=FA, fb=FB)

signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError("controls cap")))
signal.alarm(600)
logger = logging.getLogger("thc"); logger.setLevel(logging.INFO); logger.addHandler(logging.StreamHandler(sys.stdout))
client = ToneClient("http://localhost:8080", f"bitstream-mapping-claude-thc-{os.getpid()}", logger)
atexit.register(client.stop)
got = None
for _ in range(20):                      # the board may still be finishing a previous reservation
    got = client.reserveSpecific([SERIAL])
    if got and list(got) == [SERIAL]:
        break
    time.sleep(10)
print("Reserved:", got, "| sequence:", "".join(t for t, _ in seq), flush=True)
assert list(got) == [SERIAL]
items = [(p, SQ.header(seq, FA, FB, clk=clk, report="high")) for _, p, clk, _ in cases]
t0 = time.time()
res = {}
out = open(os.path.join(T.OUT_DIR, "hw_controls.jsonl"), "a")
for r in client.evaluate(items, result_timeout=90):
    idx = next(i for i, (p, h) in enumerate(items) if p == r.evaluation.filepath and h == r.evaluation.header)
    res[idx] = r.value
    out.write(json.dumps({"time": time.time(), "serial": r.serial, "case": cases[idx][0], "value": r.value}) + "\n")
dt = time.time() - t0
fails = []
for i, (tag, _, clk, name) in enumerate(cases):
    v = res.get(i)
    if not isinstance(v, dict) or v.get("status") != "ok":
        print(f"{tag:24s} status {v}"); fails.append(tag); continue
    segs = v["segments"]
    fit = F.fitness_thompson(segs)
    hA = round(sum(s["high_us"] for s in segs if s["tone"] == "A") / sum(s["dur_us"] for s in segs if s["tone"] == "A"), 4)
    hB = round(sum(s["high_us"] for s in segs if s["tone"] == "B") / sum(s["dur_us"] for s in segs if s["tone"] == "B"), 4)
    eA = sum(s["edges"] for s in segs if s["tone"] == "A"); eB = sum(s["edges"] for s in segs if s["tone"] == "B")
    ok = True
    if name in ("wire", "wire_inv"):
        ok = fit < 0.01 and 0.45 < hA < 0.55 and 0.45 < hB < 0.55
    elif name == "const0":
        ok = fit < 0.01 and hA > 0.99 and hB > 0.99
    elif name == "const1":
        ok = fit < 0.01 and hA < 0.01 and hB < 0.01
    fails += [] if ok else [tag]
    print(f"{tag:24s} fitness {fit:.5f} | high A {hA} B {hB} | edges A {eA} B {eB} | {'PASS' if ok else 'FAIL'}", flush=True)
print(f"\n{len(cases)} evaluations in {dt:.0f} s ({dt / len(cases):.1f} s each)")
print("CONTROLS", "PASS" if not fails else f"FAIL: {fails}")
