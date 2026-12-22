#!/usr/bin/env python3
"""Build the pulse-ring bitstreams and check them (no board needed).

    .venv312/bin/python pulse_decay/build.py [variant ...]      # default: every variant of design.py

Per variant (``build/pulse_decay/<variant>.*``): the generated Verilog → Yosys (``synth_ice40``) → nextpnr (fixed
seed; the ring and the calibration chain are combinational loops, allowed for timing analysis only with
``--ignore-loops``) → icepack → icetime. Then three checks, each of which stops the build with an error:

1. **The loop survived:** in nextpnr's placed-and-routed netlist every ring stage, delay stage, pulse gate and the
   counter-clock gate is a lookup table at exactly its fixed logic cell with exactly its truth table (the tools may
   neither remove, merge nor move them — WORKLOG item 21's "preserve the loop").
2. **Firmware interlock rules (S3):** the bitstream does not drive FPGA pins 26 or 35.
3. **Full pin check (S4):** decoded from the bitstream, the only output is pin 27.

Writes ``build/pulse_decay/manifest.json`` (per variant: file, size, SHA-256, cells checked, the routed delay of every
ring connection from nextpnr's report where available). Why it matters: only bitstreams listed here, built from the
HDL by the toolchain and passed by the checks, are ever sent to a board (``trial.py``)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
import design  # noqa: E402

OUT = os.path.join(ROOT, "build", "pulse_decay")
NEXTPNR = os.environ.get("NEXTPNR", os.path.join(ROOT, "ctrnn", "build", "tools", "nextpnr-ice40"))
SEED = 1


def expected_cells(variant: str) -> dict:
    """{cell name: (logic cell, truth table)} of everything that must survive place-and-route unchanged."""
    n, placement = design.VARIANTS[variant]
    rb, cb = design.ring_bels(n, placement), design.chain_bels()
    cells = {"r0": (rb[0], 0xF20E), "d0": (cb[0], 0x003A), "cclk_lut": ("X10/Y10/lc0", 0x00CA),
             "por_lo": ("X15/Y11/lc0", 0xFFFE), "por_hi": ("X15/Y11/lc1", 0xFFFE),
             "por": ("X15/Y11/lc2", 0xEEEE)}  # fmt: skip
    cells.update({f"r{i}": (rb[i], 0xAAAA) for i in range(1, n)})
    cells.update({f"d{i}": (cb[i], 0xAAAA) for i in range(1, design.CHAIN + 1)})
    cells.update({f"pg{k}": (f"X15/Y10/lc{k}", 0x0020) for k in range(len(design.TAPS))})
    return cells


def check_cells(variant: str, routed_json: str) -> int:
    """Check 1: every expected lookup table is in the routed netlist (nextpnr names it ``<name>_LC``) at its cell with
    its truth table, and the ring is closed: every stage's input is the previous stage's output."""
    cells = json.load(open(routed_json))["modules"]["top"]["cells"]
    for name, (bel, init) in expected_cells(variant).items():
        c = cells.get(name + "_LC")
        got = c and (c["attributes"].get("NEXTPNR_BEL"), int(c["parameters"]["LUT_INIT"], 2))
        if got != (bel, init):
            raise SystemExit(f"{variant}: cell {name} is not at {bel} with table {init:#06x} after routing: {got}")
    n = design.VARIANTS[variant][0]
    for i in range(n):
        src, dst = cells[f"r{(i - 1) % n}_LC"]["connections"]["O"], cells[f"r{i}_LC"]["connections"]["I0"]
        if src != dst:
            raise SystemExit(f"{variant}: ring stage {i} does not read stage {(i - 1) % n} after routing")
    return len(expected_cells(variant))


def build(variant: str) -> dict:
    """Build and check one variant; returns its manifest entry."""
    from bgm.chip.interlock import firmware_check, verify_file

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, variant)
    open(p + ".v", "w").write(design.verilog(variant))
    subprocess.run(["yosys", "-q", "-l", p + ".yosys.log", "-p",
                    f"read_verilog {p}.v; synth_ice40 -top pulse_ring -json {p}.json"], check=True,
                   capture_output=True)  # fmt: skip
    r = subprocess.run([NEXTPNR, "--up5k", "--package", "sg48", "--json", p + ".json", "--pcf",
                        os.path.join(HERE, "pulse_ring.pcf"), "--asc", p + ".asc", "--write", p + ".routed.json",
                        "--freq", "12", "--seed", str(SEED), "--ignore-loops", "--timing-allow-fail",
                        "--report", p + ".report.json", "-q", "-l", p + ".nextpnr.log"],
                       capture_output=True, text=True)  # fmt: skip
    if r.returncode != 0:
        raise SystemExit(f"{variant}: nextpnr failed, see {p}.nextpnr.log\n{r.stderr[-800:]}")
    subprocess.run(["icepack", p + ".asc", p + ".bin"], check=True)
    with open(p + ".icetime.txt", "w") as f:
        subprocess.run(["icetime", "-d", "up5k", "-P", "sg48", "-t", p + ".asc"], stdout=f, stderr=subprocess.STDOUT)
    n_cells = check_cells(variant, p + ".routed.json")
    data = open(p + ".bin", "rb").read()
    s3, s4 = firmware_check(data), verify_file(p + ".bin")
    if not (s3[0] and s4[0]):
        raise SystemExit(f"{variant}: REFUSED by the safety checks: S3 {s3}, S4 {s4}")
    n, placement = design.VARIANTS[variant]
    print(f"{variant:5s} {n:2d} stages {placement:8s} {len(data)} bytes, {n_cells} fixed cells in place, S3 ok, S4 ok")
    return {"variant": variant, "ring_len": n, "placement": placement, "bin": os.path.relpath(p + ".bin", ROOT),
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "fixed_cells_checked": n_cells,
            "seed": SEED, "s3": True, "s4": True}  # fmt: skip


def main() -> int:
    """Build the named variants (default: all) and write the manifest."""
    names = sys.argv[1:] or list(design.VARIANTS)
    entries = [build(v) for v in names]
    mf = os.path.join(OUT, "manifest.json")
    old = {e["variant"]: e for e in json.load(open(mf))} if os.path.exists(mf) else {}
    old.update({e["variant"]: e for e in entries})
    json.dump(list(old.values()), open(mf, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
