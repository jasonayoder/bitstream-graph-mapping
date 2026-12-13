"""Bitstream safety checks: no design may drive FPGA pins 26 or 35.

The board's RP2350 microcontroller drives FPGA pin 26 (the circuit's input) and pin 35 (its clock). If a bitstream
made the FPGA drive one of these pins as well, two outputs would fight over one wire, which can damage the
hardware. Evolution can produce any bit pattern, so every bitstream is checked before it is sent
(docs/guide/operations.md):

- ``firmware_check(data)`` — rule **S3**, the *firmware interlock*: exactly the check the RP2350 firmware performs
  before loading (file size, header, and the output-enable bits of pins 26 and 35, from ``data/interlock.json``).
  Running it on the PC too means a bitstream the board would refuse is caught before it is sent.
- ``client_check(path)`` — rule **S4**, the *client verifier*: decodes the whole bitstream with IceStorm
  (``iceunpack`` + ``icebox_vlog``) and allows only the expected IO ports (clock and input as inputs, pin 27 as the
  output, or an explicitly allowed list of output pins). This also catches IO configurations the firmware check does
  not look at.
- ``verify_file(path)`` — both; what the hardware backends call for every bitstream (one refusal stops the run).

(The rule codes S3/S4 come from the eight safety rules S1–S8 of the tone-task safety design, journal 09; all
eight are listed by name in docs/guide/operations.md.)"""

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
    """The interlock rule data shipped with the package (``data/interlock.json``): expected size, header bytes, and
    the byte/bit positions of the output-enable bits of pins 26 and 35. The firmware's ``interlock.h`` is
    generated from the same file."""
    return json.loads(resources.files("bgm.data").joinpath("interlock.json").read_text())


def firmware_check(data: bytes, cfg: dict | None = None) -> tuple[bool, str]:
    """Rule S3, the firmware interlock, exactly as the firmware does it: the bitstream has the expected size and header,
    and none of the output-enable bits for pins 26/35 is set. Returns (passed, reason)."""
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
    """Rule S4, the client verifier: decode the bitstream completely and check its IO ports — only ``inputs`` may be
    inputs, only ``outputs`` may be outputs, and no pin may be bidirectional. Returns (passed, reason); a bitstream
    that cannot be decoded fails."""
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
    """Firmware interlock (S3) and client verifier (S4) together: what every bitstream must pass before it is sent."""
    ok, why = firmware_check(open(path, "rb").read())
    if not ok:
        return False, f"firmware interlock (S3): {why}"
    ok, why = client_check(path, **kw)
    return (ok, "ok") if ok else (False, f"client verifier (S4): {why}")


STREAM2_OUTPUT_PINS = ("27", "18", "19", "20", "21", "23", "25", "9", "11")  # stream2 firmware outs= (never 26/35)
# (the FPGA pins the clocked-digital-stream firmware can sample in multi-output mode, formerly the stream2 firmware)


def output_cells(pins) -> frozenset:
    """icebox_vlog port names (io_x_y_z) of FPGA output pins allowed by the stream2 firmware."""
    from bgm.chip.env import pin_locations

    bad = [p for p in map(str, pins) if p not in STREAM2_OUTPUT_PINS]
    if bad:
        raise ValueError(f"pins {bad} cannot be outputs (allowed: {STREAM2_OUTPUT_PINS})")
    loc = pin_locations()
    return frozenset("io_{}_{}_{}".format(*loc[str(p)]) for p in pins)
