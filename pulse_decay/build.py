#!/usr/bin/env python3
"""Build the pulse-ring bitstreams and check them (no board needed).

    .venv312/bin/python pulse_decay/build.py [variant ...]      # default: every variant of design*.py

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
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
import design  # noqa: E402
import design2  # noqa: E402
import design3  # noqa: E402
import design4  # noqa: E402
import design5  # noqa: E402
import design6  # noqa: E402

LISTED = {
    **dict.fromkeys(design2.VARIANTS, design2),
    **dict.fromkeys(design3.VARIANTS, design3),
    **dict.fromkeys(design4.VARIANTS, design4),
    **dict.fromkeys(design5.VARIANTS, design5),
    **dict.fromkeys(design6.VARIANTS, design6),
}  # designs that list their fixed cells themselves (Phase 1, the reservoir probe, the reservoirs)
XOR = {
    **dict.fromkeys(design4.VARIANTS, design4),
    **dict.fromkeys(design5.VARIANTS, design5),
    **dict.fromkeys(design6.VARIANTS, design6),
}  # the reservoirs with a 48 MHz shell
TIMED = {**dict.fromkeys(design5.VARIANTS, design5), **dict.fromkeys(design6.VARIANTS, design6)}  # shell speed checked

OUT = os.path.join(ROOT, "build", "pulse_decay")
NEXTPNR = os.environ.get("NEXTPNR", os.path.join(ROOT, "ctrnn", "build", "tools", "nextpnr-ice40"))
SEED = int(os.environ.get("PULSE_SEED", "1"))  # nextpnr's placement seed (another seed = other wires)


def expected_cells(variant: str) -> dict:
    """{cell name: (logic cell, truth table)} of everything that must survive place-and-route unchanged."""
    if variant in LISTED:  # Phase 1, reservoir probe: the design lists its fixed cells itself
        return {name: (bel, init) for name, (bel, init, _, _) in LISTED[variant].cells(variant).items()}
    n, placement = design.VARIANTS[variant]
    rb, cb = design.ring_bels(n, placement), design.chain_bels()
    cells = {"r0": (rb[0], 0x724E), "d0": (cb[0], 0x003A), "cclk_lut": ("X10/Y10/lc0", 0xAACA),
             "por_lo": ("X15/Y11/lc0", 0xFFFE), "por_hi": ("X15/Y11/lc1", 0xFFFE),
             "por": ("X15/Y11/lc2", 0xFEEE)}  # fmt: skip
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
    if variant in LISTED:  # the ring must be closed through every detour as well
        want = LISTED[variant].links(variant)
    else:
        n = design.VARIANTS[variant][0]
        want = [(f"r{(i - 1) % n}", f"r{i}", "I0") for i in range(n)]
    for src, dst, port in want:
        if cells[src + "_LC"]["connections"]["O"] != cells[dst + "_LC"]["connections"][port]:
            raise SystemExit(f"{variant}: {dst} does not read {src} on {port} after routing")
    return len(expected_cells(variant))


def build(variant: str) -> dict:
    """Build and check one variant; returns its manifest entry."""
    from bgm.chip.interlock import firmware_check, verify_file

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, variant)
    phase1 = variant in LISTED
    open(p + ".v", "w").write(LISTED.get(variant, design).verilog(variant))
    subprocess.run(["yosys", "-q", "-l", p + ".yosys.log", "-p",
                    f"read_verilog {p}.v; synth_ice40 -top pulse_ring -json {p}.json"], check=True,
                   capture_output=True)  # fmt: skip
    seed = SEED  # a variant may name its own placement seed (design6); PULSE_SEED in the environment overrides it
    if "PULSE_SEED" not in os.environ and hasattr(XOR.get(variant), "seed"):
        seed = XOR[variant].seed(variant) or SEED
    r = subprocess.run([NEXTPNR, "--up5k", "--package", "sg48", "--json", p + ".json", "--pcf",
                        os.path.join(HERE, "pulse_ring.pcf"), "--asc", p + ".asc", "--write", p + ".routed.json",
                        "--freq", "48" if variant in XOR else "12", "--seed", str(seed),
                        "--ignore-loops", "--timing-allow-fail",
                        "--report", p + ".report.json", "-q", "-l", p + ".nextpnr.log"],
                       capture_output=True, text=True)  # fmt: skip
    if r.returncode != 0:
        raise SystemExit(f"{variant}: nextpnr failed, see {p}.nextpnr.log\n{r.stderr[-800:]}")
    if variant in TIMED:  # the clocked shell must meet its 48 MHz (these designs make the report meaningful)
        fmax = re.findall(r"Max frequency for clock\s+'clk48': ([0-9.]+) MHz", open(p + ".nextpnr.log").read())
        if not fmax or float(fmax[-1]) < 1.1 * 48:
            raise SystemExit(f"{variant}: the 48 MHz shell reaches only {fmax[-1:]} MHz (needs 10 % margin) — "
                             "try another PULSE_SEED")  # fmt: skip
    subprocess.run(["icepack", p + ".asc", p + ".bin"], check=True)
    with open(p + ".icetime.txt", "w") as f:
        subprocess.run(["icetime", "-d", "up5k", "-P", "sg48", "-t", p + ".asc"], stdout=f, stderr=subprocess.STDOUT)
    n_cells = check_cells(variant, p + ".routed.json")
    data = open(p + ".bin", "rb").read()
    s3, s4 = firmware_check(data), verify_file(p + ".bin")
    if not (s3[0] and s4[0]):
        raise SystemExit(f"{variant}: REFUSED by the safety checks: S3 {s3}, S4 {s4}")
    if variant in XOR:
        n, placement = len(XOR[variant].labels(variant)), "xor-delay"
    else:
        n, placement = (design2.RING, "detours") if phase1 else design.VARIANTS[variant]
    print(f"{variant:5s} {n:2d} stages {placement:8s} {len(data)} bytes, {n_cells} fixed cells in place, S3 ok, S4 ok")
    return {"variant": variant, "ring_len": n, "placement": placement, "bin": os.path.relpath(p + ".bin", ROOT),
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "fixed_cells_checked": n_cells,
            "seed": seed, "s3": True, "s4": True}  # fmt: skip


def main() -> int:
    """Build the named variants (default: all) and write the manifest."""
    names = sys.argv[1:] or list(design.VARIANTS) + list(LISTED)
    entries = [build(v) for v in names]
    mf = os.path.join(OUT, "manifest.json")
    old = {e["variant"]: e for e in json.load(open(mf))} if os.path.exists(mf) else {}
    old.update({e["variant"]: e for e in entries})
    json.dump(list(old.values()), open(mf, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
