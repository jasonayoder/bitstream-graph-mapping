#!/usr/bin/env python3
"""
Hardware run (NOT run automatically): send the offline-verified pulse bitstreams to ONE
pico2-ice through the local iCEFARM server and compare measured pulses with predictions.

Requires the Python 3.12 venv with icefarm==0.1.16 (matches the running server):
    .venv312/bin/python pulse_run.py            # all tests in build/pulse/manifest.json
    .venv312/bin/python pulse_run.py ring16     # selected tests
    .venv312/bin/python pulse_run.py build/route/manifest_pin27.json   # span-routed demos

Reserves exactly 1 device (kind "pulsecount"), never touches /dev/ttyACM* directly, and
ends the reservation on exit (Ctrl-C is safe; avoid SIGTERM/kill, see iCEFARM README).
Results are appended to build/pulse/hardware_results.jsonl.
"""
import atexit
import json
import logging
import os
import sys
import time

from icefarm.client.lib.pulsecount import PulseCountBaseClient

HERE = os.path.dirname(os.path.abspath(__file__))
CONTROL_SERVER = "http://localhost:8080"
CLIENT_NAME = f"bitstream-mapping-claude-{os.getpid()}"
# Pass band (Option A): the firmware's window is 999-1000 ms (to_ms_since_boot()+1000), so a
# correct circuit reads between -0.1 % and 0 % of the prediction. Allow a few counts of slack
# for the start-up edge.
LOW, HIGH = -1e-3, 0.0
SLACK_COUNTS = 3
REPEATS = int(os.environ.get("REPEATS", "3"))   # each bitstream is evaluated this many times

args = sys.argv[1:]
manifest_path = os.path.join(HERE, "build", "pulse", "manifest.json")
if args and args[0].endswith(".json"):          # e.g. build/route/manifest_pin27.json
    manifest_path = os.path.join(HERE, args.pop(0))
manifest = json.load(open(manifest_path))
wanted = set(args)
tests = [t for t in manifest if not wanted or t["name"] in wanted]
assert tests, "no matching tests"
for t in tests:
    assert t["pass"], f"{t['name']} did not pass offline verification"
    data = open(t["bin"], "rb").read()
    header = data[:data.index(b"\n") + 1] if data[:1] in (b"W", b"H", b"T") else b""
    if data[:1] == b"H":
        assert t.get("expect_failure"), "recovery-test file must be marked expect_failure"
    else:
        assert len(data) - len(header) == 104090, f"{t['name']}: bitstream part is not 104090 bytes"

logger = logging.getLogger("pulse_run")
logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler(sys.stdout))

client = PulseCountBaseClient(CONTROL_SERVER, CLIENT_NAME, logger)
atexit.register(client.stop)

SERIAL = os.environ.get("ICEFARM_SERIAL")      # optional: always use the same board
print("Reserving exactly 1 device (may take up to 30 s)...")
serials = client.reserveSpecific([SERIAL]) if SERIAL else client.reserve(1, wait_for_available=False)
print("Reserved:", serials)

by_path = {t["bin"]: t for t in tests}
paths = [t["bin"] for t in tests for _ in range(REPEATS)]
out = open(os.path.join(HERE, "build", "pulse", "hardware_results.jsonl"), "a")
start = time.time()
rows = []
# The recovery test never returns a result, and iCEFARM's re-flash events keep the client's
# result timeout from firing, so cap it ourselves (default 45 s), then end the reservation.
if all(t.get("expect_failure") for t in tests):
    import signal

    def _cap(signum, frame):
        raise TimeoutError("recovery-test time cap reached")
    signal.signal(signal.SIGALRM, _cap)
    signal.alarm(int(os.environ.get("RECOVERY_SECONDS", "45")))


def results():
    try:
        yield from client.evaluateBitstreams(paths)
    except Exception as exc:                      # e.g. timeout while a board recovers
        print(f"client stopped with {type(exc).__name__}: {exc}")
        if not all(t.get("expect_failure") for t in tests):
            raise


for result in results():
    path = result.evaluation.filepath
    t = by_path[path]
    try:
        measured = int(result.value)
    except (TypeError, ValueError):
        measured = None
    pred = t["predicted_pulses_per_s"] * t.get("window_s", 1.0)
    err = None if (measured is None or not pred) else (measured - pred) / pred
    slack = t.get("slack_counts", SLACK_COUNTS)      # per-test slack (edges per output period + 3)
    lo, hi = t.get("band", (LOW, HIGH))
    if t.get("expect_failure"):
        ok = measured is None                       # recovery test: no result expected
    else:
        ok = measured is not None and pred * (1 + lo) - slack <= measured <= pred * (1 + hi) + slack
    rows.append((t["name"], measured, pred, err, ok))
    rec = {"time": time.time(), "serial": result.serial, "test": t["name"], "measured": measured,
           "predicted": pred, "rel_error": err, "pass": ok}
    out.write(json.dumps(rec) + "\n")
    out.flush()
    print(f"{t['name']:14s} serial {result.serial}  measured {measured}  predicted {pred:,.2f}  "
          f"error {'n/a' if err is None else f'{100 * err:+.4f}%'}  {'PASS' if ok else 'FAIL'}")
if not rows and all(t.get("expect_failure") for t in tests):
    print("no results returned, as expected for the recovery test")
print(f"{sum(r[4] for r in rows)}/{len(rows)} evaluations passed their band "
      f"({time.time() - start:.1f} s)")
