#!/usr/bin/env python3
"""Route B hardware test: the pulsecount_v2 iCEFARM state (patch applied) on ONE board.

    ICEFARM_SERIAL=C47D0549D1C3DCA2 python tools/firmware_trials/route_b_test.py

Runs the 10-ring discovery design: 2 x default 1 s window, then 1 x client-set 100 ms window (W header).
Checks every channel of the `ch:` field against the measured GPIO <-> FPGA map (docs/03), the
reported `window_us`, and that `pulses` == channel GPIO 20. Results are appended to
build/pulse/hardware_results.jsonl as rb_*. Hard time cap; the reservation is always ended.
"""
import atexit, json, logging, os, signal, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from icefarm_v2_client import PulseCountV2Client      # noqa: E402

SERIAL = os.environ["ICEFARM_SERIAL"]                 # required: never pick a board automatically
GPIO_TO_FPGA = {20: 27, 27: 18, 23: 19, 22: 20, 26: 21, 25: 23, 30: 25, 24: 26, 28: 9, 29: 11}
disc = json.load(open(os.path.join(ROOT, "build/route/manifest_discovery.json")))
assert disc["pass"]
FREQ = {int(p["pin"]): p["predicted_pulses_per_s"] for p in disc["pins"]}
BIN = disc["bin"]
assert os.path.getsize(BIN) == 104090
REL, SLACK = 1e-4, 3                                  # route A layout-2 reads were within 1e-5

def _cap(signum, frame):
    raise TimeoutError("route B test time cap (180 s) reached")
signal.signal(signal.SIGALRM, _cap)
signal.alarm(180)

logger = logging.getLogger("route_b"); logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler(sys.stdout))
client = PulseCountV2Client("http://localhost:8080", f"bitstream-mapping-claude-rb-{os.getpid()}", logger)
atexit.register(client.stop)

print("Reserving", SERIAL, "as pulsecount_v2 ...")
for _ in range(20):  # the board may still be re-flashing after a previous reservation: retry for up to ~60 s
    got = client.reserveSpecific([SERIAL])  # list of serials, or False when the board could not be reserved
    if got:
        break
    time.sleep(3)
print("Reserved:", got)
got_list = got is True or (not isinstance(got, bool) and list(got) == [SERIAL])
assert got_list and list(client.getSerials()) == [SERIAL], "did not get exactly our board"

out = open(os.path.join(ROOT, "build/pulse/hardware_results.jsonl"), "a")
ok_all, n = True, 0
for window_us, repeats in ((None, 2), (100_000, 1)):
    w_s = (window_us or 1_000_000) / 1e6
    for r in client.evaluateBitstreams([BIN] * repeats, window_us=window_us):
        n += 1
        v = r.value
        print(f"\nresult (window {window_us or 'default'}): {v}")
        if not isinstance(v, dict) or "ch" not in v:
            print("  FAIL: no channel dict"); ok_all = False; continue
        wus = v.get("window_us")
        w_ok = wus is not None and abs(wus - w_s * 1e6) <= 50
        p_ok = v["pulses"] == v["ch"].get("20")
        print(f"  window_us {wus} {'ok' if w_ok else 'BAD'};  pulses == ch20: {p_ok}")
        ok_all &= w_ok and p_ok and len(v["ch"]) == 10
        for g, fpga in sorted(GPIO_TO_FPGA.items(), key=lambda x: x[1]):
            meas = v["ch"].get(str(g))
            pred = FREQ[fpga] * w_s
            ok = meas is not None and abs(meas - pred) <= pred * REL + SLACK
            ok_all &= ok
            print(f"  GPIO {g:2d} -> FPGA {fpga:2d}: {meas:>9} predicted {pred:>12,.1f}  {'PASS' if ok else 'FAIL'}")
            out.write(json.dumps({"time": time.time(), "serial": r.serial, "test": f"rb_g{g}_w{int(w_s*1e6)}",
                                  "measured": meas, "predicted": pred, "window_us": wus, "pass": ok}) + "\n")
        out.flush()
print(f"\n{n} evaluations, {'ALL PASS' if ok_all and n == 3 else 'NOT ALL PASS'}")
