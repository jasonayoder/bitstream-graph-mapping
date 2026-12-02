#!/usr/bin/env python3
"""Locked (tonesrc=pwm) vs dithered (tonesrc=gpout) through the iCEFARM `tone` state (docs/12), ONE board.

    ICEFARM_SERIAL=C47D0549D1C3DCA2 .venv312/bin/python tone/dither_state_test.py
Edge-pulse circuits ep_L2, ep_L6, ep_L12; segments A 500 ms (1 kHz) + B 500 ms (10 kHz); per segment the
pulse width = high_us / output edges (one pulse per tone edge). Route-A reference (2026-11-28, dithered):
L2 3.6-3.7 ns, L6 9.95 ns, L12 21.0-21.7 ns.
"""
import atexit, json, logging, os, signal, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sequence as S        # noqa: E402
from tone_client import ToneClient  # noqa: E402

SERIAL = os.environ["ICEFARM_SERIAL"]
two = [("A", 500_000), ("B", 500_000)]
cases = [(L, src) for L in (2, 6, 12) for src in ("pwm", "gpout")]
signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError("cap")))
signal.alarm(240)
logger = logging.getLogger("dith"); logger.setLevel(logging.INFO); logger.addHandler(logging.StreamHandler(sys.stdout))
client = ToneClient("http://localhost:8080", f"bitstream-mapping-claude-dith-{os.getpid()}", logger)
atexit.register(client.stop)
got = client.reserveSpecific([SERIAL]); print("Reserved:", got); assert list(got) == [SERIAL]
items = [(os.path.join(ROOT, "build/tone", f"ep_L{L}.bin"), S.header(two, 1000, 10000, report="high", tonesrc=src)) for L, src in cases]
out = open(os.path.join(ROOT, "build/pulse/tone_results.jsonl"), "a")
res = {}
for r in client.evaluate(items, result_timeout=60):
    i = next(k for k, (p, h) in enumerate(items) if p == r.evaluation.filepath and h == r.evaluation.header)
    res[i] = r.value
    out.write(json.dumps({"time": time.time(), "serial": r.serial, "case": f"dither_state_L{cases[i][0]}_{cases[i][1]}", "value": r.value}) + "\n")
ok = True
for i, (L, src) in enumerate(cases):
    v = res.get(i)
    if not isinstance(v, dict) or v.get("status") != "ok":
        print(f"L{L} {src}: {v}"); ok = False; continue
    w = [(s.get("high_ns", s["high_us"] * 1000)) / s["edges"] if s["edges"] else 0 for s in v["segments"]]
    print(f"L{L:2d} {src:5s} tonesrc={v.get('tonesrc')} fa={v.get('fa')} fb={v.get('fb')} | "
          + " | ".join(f"{s['tone']}: {s['edges']} pulses, {s['high_us']} us high -> {wi:.2f} ns" for s, wi in zip(v["segments"], w)))
    ok &= v.get("tonesrc") == (1 if src == "gpout" else 0)
print("DITHER-STATE TEST", "DONE" if ok else "PROBLEM")
