#!/usr/bin/env python3
"""
Create the test sets for the staged firmware trial (build/fwtest/*.json), reusing bitstreams that
already passed on hardware with the deployed firmware.

  stage0.json    ring16, mod50, fn_xor, lfsr8      band [-0.1 %, 0]  (must behave exactly like today)
  recovery.json  "H\\n" file -> firmware hangs on purpose -> watchdog -> USB bootloader;
                 expect NO result (iCEFARM times out, ends the reservation, re-flashes default)
  recovered.json ring16 with band [-0.1 %, 0] - run with the ORIGINAL firmware afterwards on the
                 same board (ICEFARM_SERIAL) to prove it came back
  stage1.json    same as stage0 but band +/-0.002 % (exact hardware-timed 1 s window)
  stage3.json    the same bitstreams prefixed with "W100000\\n" and "W10000\\n" (100 ms, 10 ms windows),
                 predictions scaled by the window, band +/-0.02 %
(Stage 2's extra per-channel counts are not returned by the existing pulsecount parser; they need
route B. Through route A, stage 2 only shows the GPIO 20 count, which must match stage 1.)
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "build", "fwtest")
os.makedirs(OUT, exist_ok=True)

pulse = {t["name"]: t for t in json.load(open(os.path.join(ROOT, "build", "pulse", "manifest.json")))}
b2 = {t["name"]: t for t in json.load(open(os.path.join(ROOT, "build", "batch2", "manifest.json")))}
base = [pulse["ring16"], b2["mod50"], b2["fn_xor"], pulse["lfsr8"]]


def entry(t, **kw):
    e = {"name": t["name"], "bin": t["bin"], "predicted_pulses_per_s": t["predicted_pulses_per_s"],
         "slack_counts": t.get("slack_counts", 3 + 64), "pass": True}
    if t["name"] == "lfsr8":
        e["slack_counts"] = 3 + 64
    e.update(kw)
    return e


def write(name, entries):
    json.dump(entries, open(os.path.join(OUT, name), "w"), indent=1)
    print(f"{name}: {[e['name'] for e in entries]}")


write("stage0.json", [entry(t) for t in base])
write("stage1.json", [entry(t, band=[-2e-5, 2e-5]) for t in base])
write("stage2_gpio20.json", [entry(t, band=[-2e-5, 2e-5]) for t in base])

hfile = os.path.join(OUT, "recovery_H.bin")
open(hfile, "wb").write(b"H\n")
write("recovery.json", [{"name": "recovery_H", "bin": hfile, "predicted_pulses_per_s": 0,
                         "expect_failure": True, "pass": True}])
write("recovered.json", [entry(pulse["ring16"])])

st3 = []
for t in base[:2]:
    for us in (100_000, 10_000):
        f = os.path.join(OUT, f"{t['name']}_W{us}.bin")
        open(f, "wb").write(f"W{us}\n".encode() + open(t["bin"], "rb").read())
        st3.append(entry(t, name=f"{t['name']}_W{us}", bin=f, window_s=us / 1e6, band=[-2e-4, 2e-4]))
write("stage3.json", st3)
