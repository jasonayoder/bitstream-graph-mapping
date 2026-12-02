#!/usr/bin/env python3
"""Stage 5b (docs/09): tone designs through the iCEFARM `tone` state (PWM tone path, as originally tested), ONE board, full per-segment data.

    ICEFARM_SERIAL=C47D0549D1C3DCA2 .venv312/bin/python tone/stage5b_test.py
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
T = lambda n: os.path.join(ROOT, "build/tone", f"{n}.bin")
two = [("A", 500_000), ("B", 500_000)]
thompson = S.policy_c(seed=2026, fa=FA, fb=FB)
cases = [("pass_2seg", T("tone_pass"), S.header(two, FA, FB, report="high", tonesrc="pwm")),
         ("const1_2seg", T("tone_const1"), S.header(two, FA, FB, report="high", tonesrc="pwm")),
         ("const0_2seg", T("tone_const0"), S.header(two, FA, FB, report="high", tonesrc="pwm")),
         ("pass_thompson", T("tone_pass"), S.header(thompson, FA, FB, report="high", tonesrc="pwm"))]

signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError("stage 5b cap")))
signal.alarm(240)
logger = logging.getLogger("s5b"); logger.setLevel(logging.INFO); logger.addHandler(logging.StreamHandler(sys.stdout))
client = ToneClient("http://localhost:8080", f"bitstream-mapping-claude-tone-{os.getpid()}", logger)
atexit.register(client.stop)
got = client.reserveSpecific([SERIAL])
print("Reserved:", got)
assert list(got) == [SERIAL]
out = open(os.path.join(ROOT, "build/pulse/tone_results.jsonl"), "a")
fails = []


def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


by_name = {c[0]: c for c in cases}
results = {}
for r in client.evaluate([(p, h) for _, p, h in cases]):
    name = next(n for n, p, h in cases if p == r.evaluation.filepath and h == r.evaluation.header)
    results[name] = r.value
    out.write(json.dumps({"time": time.time(), "serial": r.serial, "case": name, "value": r.value}) + "\n")
for name, v in results.items():
    print(f"\n== {name}: status {v.get('status') if isinstance(v, dict) else v}")
    if not isinstance(v, dict) or v.get("status") != "ok":
        check(False, f"{name}: status ok"); continue
    for s in v["segments"]:
        print(f"   {s}")
    segs = v["segments"]
    check(v.get("adc_overrun") == 0, f"{name}: no ADC overrun")
    if name == "pass_2seg":
        a, b = segs
        check(abs(a["edges"] - 500) <= 2 and abs(b["edges"] - 5000) <= 2, "edges 500 / 5000 (±2)")
        check(abs(a["edges"] - a["tone_edges"]) <= 1 and abs(b["edges"] - b["tone_edges"]) <= 1, "output edges = tone edges")
        check(all(abs(s["high_us"] / s["dur_us"] - 0.5) < 0.002 for s in segs), "50 % high in both segments")
    if name == "const1_2seg":
        check(all(s["high_us"] / s["dur_us"] > 0.999 and s["edges"] == 0 for s in segs), "100 % high, 0 edges")
    if name == "const0_2seg":
        check(all(s["high_us"] == 0 and s["edges"] == 0 for s in segs), "0 % high, 0 edges")
    if name == "pass_thompson":
        check([s["tone"] for s in segs] == [t for t, _ in thompson], "segment order = policy C sequence")
        fit = F.fitness_thompson(segs)
        print(f"   Thompson fitness (k1 = k2 = 1): {fit:.5f}")
        check(fit < 0.002, "passthrough Thompson fitness ~ 0")
# interlock through the tone state (file deliberately unsafe; the client verifier is bypassed on purpose)
print("\n== interlock: discovery.bin (drives pin 26)")
for r in client.evaluate([(os.path.join(ROOT, "build/route/discovery.bin"), S.header(two, FA, FB, tonesrc="pwm"))], verify=False):
    print("  ", r.value)
    check(isinstance(r.value, dict) and r.value.get("status") == "rejected" and "pin26" in r.value.get("reason", ""),
          "discovery rejected by the firmware interlock")
print("\nSTAGE 5b", "PASS" if not fails else f"FAIL ({len(fails)})")
