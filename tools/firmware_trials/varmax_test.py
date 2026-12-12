#!/usr/bin/env python3
"""Does iCEFARM's `variance` (VarMax) state see the FPGA output on an unmodified pico2-ice?
(docs/04, docs/09 section 11.4). Reads only: the variance firmware drives no GPIO besides the LEDs.

    ICEFARM_SERIAL=C47D0549D1C3DCA2 python tools/firmware_trials/varmax_test.py

Designs (all drive only FPGA pin 27): pin 27 constant low, constant high, toggling at 1.5 MHz (ring16).
If the ADC read pin 27: const0 ~ 0 counts, const1 ~ 4095, ring16 large sample-to-sample jumps.
If it reads an unconnected pad: all three look the same.
"""
import atexit, json, logging, os, signal, statistics, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
from icefarm.client.lib.varmax import VarMaxBaseClient  # noqa: E402

SERIAL = os.environ["ICEFARM_SERIAL"]
designs = {"const0 (pin 27 low)": os.path.join(ROOT, "build/tone/tone_const0.bin"),
           "const1 (pin 27 high)": os.path.join(ROOT, "build/tone/tone_const1.bin"),
           "ring16 (1.5 MHz)": json.load(open(os.path.join(ROOT, "build/fwtest/recovered.json")))[0]["bin"]}
for f in designs.values():
    assert os.path.getsize(f) == 104090, f

signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError("cap")))
signal.alarm(150)
logger = logging.getLogger("varmax"); logger.setLevel(logging.INFO); logger.addHandler(logging.StreamHandler(sys.stdout))
client = VarMaxBaseClient("http://localhost:8080", f"bitstream-mapping-claude-vm-{os.getpid()}", logger)
atexit.register(client.stop)
got = client.reserveSpecific([SERIAL], send_waveform=True)
print("Reserved:", got)
assert list(got) == [SERIAL]
by_path = {v: k for k, v in designs.items()}
paths = [p for p in designs.values() for _ in range(2)]
out = open(os.path.join(ROOT, "build/pulse/varmax_results.jsonl"), "a")
for r in client.evaluateBitstreams(paths):
    v = r.value
    name = by_path[r.evaluation.filepath]
    if isinstance(v, (list, tuple)) and len(v) == 2:
        fit, samples = v
        print(f"{name:22s} fitness {fit:8.2f}   samples: n {len(samples)}, mean {statistics.mean(samples):7.1f}, "
              f"min {min(samples)}, max {max(samples)}, first {samples[:8]}")
        out.write(json.dumps({"time": time.time(), "design": name, "fitness": fit, "mean": statistics.mean(samples),
                              "min": min(samples), "max": max(samples)}) + "\n")
    else:
        print(f"{name:22s} unexpected result: {v}")
