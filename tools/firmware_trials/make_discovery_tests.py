#!/usr/bin/env python3
"""Manifests for reading the 10-pin discovery design one channel at a time via route A.
Channel k of the s2c layout is reported by firmware variant s2c (k=0) or s2cr<k>.
Prediction = schematic-text GPIO->FPGA map (docs/03); a mismatch shows up as another ring's frequency."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAYOUT = sys.argv[1] if len(sys.argv) > 1 else "1"
if LAYOUT == "1":   # s2c table order (main.cpp, layout 1); prediction = schematic text (WRONG, see docs/03)
    CHANNELS = [20, 23, 25, 26, 28, 36, 37, 38, 22, 27]
    SCHEMATIC = {20: 27, 22: 20, 23: 19, 25: 26, 26: 23, 27: 21, 28: 18, 36: 9, 37: 11, 38: 25}
    PREFIX = "discovery_ch"
else:               # s2d table order (layout 2); prediction = measured map + pinout diagram for 24/29/30
    CHANNELS = [20, 23, 25, 26, 28, 24, 29, 30, 22, 27]
    SCHEMATIC = {20: 27, 22: 20, 23: 19, 25: 23, 26: 21, 27: 18, 28: 9, 24: 26, 29: 11, 30: 25}
    PREFIX = "discovery_l2_ch"
disc = json.load(open(os.path.join(ROOT, "build/route/manifest_discovery.json")))
assert disc["pass"]
freq = {int(p["pin"]): p["predicted_pulses_per_s"] for p in disc["pins"]}
for k, g in enumerate(CHANNELS):
    fpga = SCHEMATIC[g]
    t = {"name": f"disc{LAYOUT}_g{g}_ch{k}", "bin": disc["bin"], "pass": True,
         "predicted_pulses_per_s": freq[fpga], "band": [-1e-4, 1e-4], "slack_counts": 3,
         "gpio": g, "expected_fpga_pin": fpga}
    path = os.path.join(ROOT, "build/fwtest", f"{PREFIX}{k}.json")
    json.dump([t], open(path, "w"), indent=1)
    print(f"ch{k}: GPIO {g:2d} -> FPGA {fpga:2d} expect {freq[fpga]:>12,.1f}  {os.path.relpath(path, ROOT)}")
print("ring frequencies:", {p: round(f) for p, f in sorted(freq.items(), key=lambda x: -x[1])})
