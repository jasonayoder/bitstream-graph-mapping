#!/usr/bin/env python3
"""Stand-alone safety check of a bitstream before it may go to a pico2-ice board.

Why: on the board the RP2350 drives FPGA pins 35 (clock) and 26 (data in). A design that also drives one of them
would short two outputs. The board firmware refuses such files; this script applies the same test on the PC, plus a
full decode, without needing the bgm package (this folder is meant to be movable to its own repository).

  check 1 (what the firmware does): size 104,090 bytes; the first 64 bytes equal the reference header; the four
          output-enable bits of pins 26 and 35 are 0.  Constants copied from firmware interlock.h (bgm).
  check 2 (decode): icebox_vlog must decode the file, and its ports must be inputs only on pins 35 and 26 and
          outputs only on the pins the stream firmware samples (27, 18, 19, 20, 21, 23, 25, 9, 11).

    check_bitstream.py FILE.bin      exit code 0 = both checks pass
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile

SIZE = 104090
HEADER = bytes.fromhex("ff0000ff7eaa997e510001059200206202b382000072015011000101") + bytes(36)
OE_BITS = {
    "pin26_PINTYPE_4": (74410, 4),
    "pin26_PINTYPE_5": (74410, 5),
    "pin35_PINTYPE_4": (29181, 7),
    "pin35_PINTYPE_5": (29181, 6),
}
INPUTS = {"io_12_31_1", "io_18_31_0"}  # pin 35, pin 26
OUTPUTS = {
    "io_18_31_1",
    "io_22_0_1",
    "io_21_0_1",
    "io_19_0_1",
    "io_18_0_1",
    "io_19_31_0",
    "io_19_31_1",
    "io_15_0_0",
    "io_17_0_0",
}


def firmware_check(data: bytes) -> str:
    """'' if the file passes the firmware's test, else the reason."""
    if len(data) != SIZE:
        return f"size {len(data)}"
    if data[:64] != HEADER:
        return "header differs from the reference"
    for name, (byte, bit) in OE_BITS.items():
        if data[byte] >> bit & 1:
            return f"{name} set: the design drives a pin the RP2350 drives"
    return ""


def decode_check(path: str) -> str:
    """'' if icebox_vlog decodes the file and only allowed pins are used, else the reason."""
    with tempfile.TemporaryDirectory() as d:
        try:
            subprocess.run(["iceunpack", path, f"{d}/x.asc"], check=True, capture_output=True)
            v = subprocess.run(
                ["icebox_vlog", "-d", "sg48", f"{d}/x.asc"], check=True, capture_output=True, text=True
            ).stdout
        except (subprocess.CalledProcessError, FileNotFoundError) as ex:
            return f"decode failed: {ex}"
    m = re.search(r"^module chip \((.*?)\);", v, re.M)
    ports = re.findall(r"(input|output|inout) (\w+)", m.group(1)) if m else []
    bad = [
        f"{k} {n}"
        for k, n in ports
        if k == "inout" or (k == "input" and n not in INPUTS) or (k == "output" and n not in OUTPUTS)
    ]
    return f"ports not allowed: {bad}" if bad else ""


_DECODED: dict[bytes, str] = {}


def decode_check_cached(path: str, data: bytes) -> str:
    """decode_check, remembered per file content: the decode takes seconds, and a session sends one file often."""
    import hashlib

    key = hashlib.sha256(data).digest()
    if key not in _DECODED:
        _DECODED[key] = decode_check(path)
    return _DECODED[key]


def main() -> int:
    path = sys.argv[1]
    r1 = firmware_check(open(path, "rb").read())
    r2 = decode_check(path)
    print(f"firmware check: {r1 or 'ok'}; decode check: {r2 or 'ok'}")
    return 1 if (r1 or r2) else 0


if __name__ == "__main__":
    sys.exit(main())
