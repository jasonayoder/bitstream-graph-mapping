"""Bitstream safety checks (rules S3/S4, docs/history/09): no output on pins the RP2350 drives (26, 35).

- ``firmware_check(data)`` (S3): exactly what the RP2350 firmware does: size, header prefix, output-enable bits.
- ``client_check(path, inputs, outputs)`` (S4): full decode with icebox_vlog; only the allowed IO ports may exist.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from importlib import resources

from bgm.chip.env import BITSTREAM_SIZE, PACKAGE, run

TONE_STREAM_INPUTS = frozenset({"io_12_31_1", "io_18_31_0"})  # clock pin 35, input pin 26
TONE_STREAM_OUTPUTS = frozenset({"io_18_31_1"})  # pin 27


def interlock_config() -> dict:
    return json.loads(resources.files("bgm.data").joinpath("interlock.json").read_text())


def firmware_check(data: bytes, cfg: dict | None = None) -> tuple[bool, str]:
    cfg = cfg or interlock_config()
    if len(data) != cfg["size"]:
        return False, f"size {len(data)} != {cfg['size']}"
    if data[: cfg["header_len"]].hex() != cfg["header_hex"]:
        return False, "header differs from reference"
    for name, (byte, bit) in cfg["bits"].items():
        if data[byte] >> bit & 1:
            return False, f"{name} set (output enabled on a pin the RP2350 drives)"
    return True, "ok"


def client_check(
    path: str, inputs: frozenset = TONE_STREAM_INPUTS, outputs: frozenset = TONE_STREAM_OUTPUTS
) -> tuple[bool, str]:
    if os.path.getsize(path) != BITSTREAM_SIZE:
        return False, "size"
    with tempfile.TemporaryDirectory() as d:
        asc = os.path.join(d, "x.asc")
        try:
            run(["iceunpack", path, asc])
            v = run(["icebox_vlog", "-d", PACKAGE, asc])
        except (RuntimeError, subprocess.CalledProcessError) as ex:
            return False, f"decode failed: {ex}"
    m = re.search(r"^module chip \((.*?)\);", v, re.M)
    ports = re.findall(r"(input|output|inout) (\w+)", m.group(1)) if m else []
    ins = {n for k, n in ports if k == "input"}
    outs = {n for k, n in ports if k == "output"}
    ios = {n for k, n in ports if k == "inout"}
    if ios:
        return False, f"inout ports {sorted(ios)}"
    if not ins <= inputs:
        return False, f"unexpected inputs {sorted(ins - inputs)}"
    if not outs <= outputs:
        return False, f"unexpected outputs {sorted(outs - outputs)}"
    return True, "ok"


def verify_file(path: str, **kw) -> tuple[bool, str]:
    """S3 and S4 together (what every bitstream must pass before it is sent)."""
    ok, why = firmware_check(open(path, "rb").read())
    if not ok:
        return False, f"S3: {why}"
    ok, why = client_check(path, **kw)
    return (ok, "ok") if ok else (False, f"S4: {why}")


STREAM2_OUTPUT_PINS = ("27", "18", "19", "20", "21", "23", "25", "9", "11")  # stream2 firmware outs= (never 26/35)


def output_cells(pins) -> frozenset:
    """icebox_vlog port names (io_x_y_z) of FPGA output pins allowed by the stream2 firmware."""
    from bgm.chip.env import pin_locations

    bad = [p for p in map(str, pins) if p not in STREAM2_OUTPUT_PINS]
    if bad:
        raise ValueError(f"pins {bad} cannot be outputs (allowed: {STREAM2_OUTPUT_PINS})")
    loc = pin_locations()
    return frozenset("io_{}_{}_{}".format(*loc[str(p)]) for p in pins)
