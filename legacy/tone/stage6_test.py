#!/usr/bin/env python3
"""Stage 6 (docs/09): hand-built detector (positive control) + negative controls via the `tone` state.

    ICEFARM_SERIAL=C47D0549D1C3DCA2 .venv312/bin/python tone/stage6_test.py
All circuits get the same Thompson policy-C sequence (5 + 5 x 500 ms, 1 kHz = A, 10 kHz = B).
"""
import atexit, json, logging, os, signal, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import fitness as F         # noqa: E402
import sequence as S        # noqa: E402
from tone_client import ToneClient  # noqa: E402

SERIAL = os.environ["ICEFARM_SERIAL"]
FA, FB = 1000, 10000
seq = S.policy_c(seed=6, fa=FA, fb=FB)
B = lambda n: os.path.join(ROOT, "build/tone", f"{n}.bin")
cases = [("detector clk on", B("det_k10"), 1, "> 0.99"),
         ("detector clk OFF", B("det_k10"), 0, "< 0.01"),
         ("const1", B("tone_const1"), 1, "< 0.01"),
         ("const0", B("tone_const0"), 1, "< 0.01"),
         ("passthrough", B("tone_pass"), 1, "< 0.01"),
         ("inverter", B("tone_inv"), 1, "< 0.01")]

signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError("stage 6 cap")))
signal.alarm(400)
logger = logging.getLogger("s6"); logger.setLevel(logging.INFO); logger.addHandler(logging.StreamHandler(sys.stdout))
client = ToneClient("http://localhost:8080", f"bitstream-mapping-claude-s6-{os.getpid()}", logger)
atexit.register(client.stop)
got = client.reserveSpecific([SERIAL])
print("Reserved:", got, "| sequence:", "".join(t for t, _ in seq))
assert list(got) == [SERIAL]
items = [(p, S.header(seq, FA, FB, clk=clk, report="high")) for _, p, clk, _ in cases]
out = open(os.path.join(ROOT, "build/pulse/tone_results.jsonl"), "a")
res = {}
for r in client.evaluate(items, result_timeout=90):
    idx = next(i for i, (p, h) in enumerate(items) if p == r.evaluation.filepath and h == r.evaluation.header)
    res[idx] = r.value
    out.write(json.dumps({"time": time.time(), "serial": r.serial, "case": cases[idx][0], "value": r.value}) + "\n")
fails = []
for i, (name, _, clk, want) in enumerate(cases):
    v = res.get(i)
    if not isinstance(v, dict) or v.get("status") != "ok":
        print(f"{name:18s} status {v}"); fails.append(name); continue
    segs = v["segments"]
    fit = F.fitness_thompson(segs)
    hA = [round(s["high_us"] / s["dur_us"], 4) for s in segs if s["tone"] == "A"]
    hB = [round(s["high_us"] / s["dur_us"], 4) for s in segs if s["tone"] == "B"]
    ok = fit > 0.99 if want.startswith(">") else fit < 0.01
    fails += [] if ok else [name]
    print(f"{name:18s} Thompson fitness {fit:.5f} ({want}) {'PASS' if ok else 'FAIL'} | high 1 kHz {hA} | high 10 kHz {hB}"
          f" | adc_overrun {v.get('adc_overrun')}")
print("\nSTAGE 6", "PASS" if not fails else f"FAIL: {fails}")
