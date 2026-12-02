#!/usr/bin/env python3
"""Hardware run of batch 3 (multi-output graphs) via the pulsecount_v2 iCEFARM state, ONE board.

    ICEFARM_SERIAL=C47D0549D1C3DCA2 REPEATS=2 .venv312/bin/python batch3_run.py [design ...]

Each design in build/batch3/manifest.json is evaluated REPEATS times with the default 1 s window;
every one of the 10 channels is checked against its graph-model prediction:
    |measured - pred| <= 1e-4 * pred + slack_counts      (slack = 3 + edges per output period)
Results are appended to build/pulse/hardware_results.jsonl as b3_<design>_g<gpio>.
Hard time cap; the reservation is always ended.
"""
import atexit, json, logging, os, signal, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "firmware"))
from icefarm_v2_client import PulseCountV2Client      # noqa: E402

SERIAL = os.environ["ICEFARM_SERIAL"]                 # required: never pick a board automatically
REPEATS = int(os.environ.get("REPEATS", "2"))
REL = 1e-4
manifest = json.load(open(os.path.join(HERE, "build/batch3/manifest.json")))
wanted = set(sys.argv[1:])
designs = [d for d in manifest if not wanted or d["name"] in wanted]
assert designs, "no matching designs"
for d in designs:
    assert d["pass"], f"{d['name']} did not pass offline verification"
    assert os.path.getsize(d["bin"]) == 104090, d["name"]
    assert len(d["pins"]) == 10

def _cap(signum, frame):
    raise TimeoutError("batch 3 time cap reached")
signal.signal(signal.SIGALRM, _cap)
signal.alarm(60 + 15 * REPEATS * len(designs))

logger = logging.getLogger("batch3"); logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler(sys.stdout))
client = PulseCountV2Client("http://localhost:8080", f"bitstream-mapping-claude-b3-{os.getpid()}", logger)
atexit.register(client.stop)
print("Reserving", SERIAL, "as pulsecount_v2 ...")
got = client.reserveSpecific([SERIAL])
print("Reserved:", got)
assert list(got) == [SERIAL], "did not get exactly our board"

by_bin = {d["bin"]: d for d in designs}
paths = [d["bin"] for d in designs for _ in range(REPEATS)]
out = open(os.path.join(HERE, "build/pulse/hardware_results.jsonl"), "a")
summary = {d["name"]: [0, 0] for d in designs}
for r in client.evaluateBitstreams(paths):
    d = by_bin[r.evaluation.filepath]
    v = r.value
    print(f"\n{d['name']}  window_us {v.get('window_us') if isinstance(v, dict) else '?'}")
    if not isinstance(v, dict) or "ch" not in v:
        print("  FAIL: no channel dict:", v); summary[d["name"]][1] += 10; continue
    for p in d["pins"]:
        meas = v["ch"].get(str(p["gpio"]))
        pred = p["predicted_pulses_per_s"]
        ok = meas is not None and abs(meas - pred) <= REL * pred + p["slack_counts"]
        summary[d["name"]][0 if ok else 1] += 1
        print(f"  FPGA {p['pin']:>2} / GPIO {p['gpio']:2d}  {p['label']:<22} {meas:>10} predicted {pred:>14,.2f}  "
              f"{'PASS' if ok else 'FAIL'}")
        out.write(json.dumps({"time": time.time(), "serial": r.serial, "test": f"{d['name']}_g{p['gpio']}",
                              "measured": meas, "predicted": pred, "window_us": v.get("window_us"),
                              "pass": ok}) + "\n")
    out.flush()
print()
for name, (ok, bad) in summary.items():
    print(f"{name:16s} {ok}/{ok + bad} channel reads pass")
print("ALL PASS" if all(b == 0 for _, b in summary.values()) else "NOT ALL PASS")
