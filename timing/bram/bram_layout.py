#!/usr/bin/env python3
"""Where the block-RAM contents sit inside a pico2-ice bitstream (WORKLOG item 15).

    .venv312/bin/python timing/bram/bram_layout.py [design.bin] [--write]

Why it matters: to change "selected parts of the BRAM" without the PC, the RP2350 keeps the bitstream in its RAM,
overwrites only the bytes that hold the block-RAM contents, fixes the checksum and reprograms the FPGA. That works only
because those bytes are a fixed, contiguous part of every UP5K ``.bin``. This script finds them with IceStorm only (no
hardware; ``bgm.chip.bram.derive_layout``): it packs the design once with every BRAM bit 0 and once with every bit 1
and lists the byte runs that differ. ``--write`` stores the result as ``src/bgm/data/bram_layout.json``, which bgm and
the firmware (``bram_layout.h``, generated from it) use.

Result on the UP5K (2026-12-14): all 30 block RAMs (30 x 256 x 16 bit = 15,360 bytes) are the bytes 88,646-104,081
of the 104,090-byte bitstream, in 8 runs separated by a few command bytes that are the same in every design; bytes
104,085-104,086 are the checksum. Everything before is logic, routing and IO configuration."""

from __future__ import annotations

import json
import os
import sys

from bgm.chip import bram

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT = "build/pulse/ring16.bin"


def main() -> int:
    """Derive the layout from a bitstream, print it, and with ``--write`` store it for bgm and the firmware."""
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src = args[0] if args else DEFAULT
    lo = bram.derive_layout(os.path.join(ROOT, src) if not os.path.isabs(src) else src)
    print(f"{src}: {lo['size']:,} bytes, {lo['bram_bytes']:,} BRAM data bytes, checksum at {lo['crc_bytes']}")
    for s, n in lo["bram_runs"]:
        print(f"  bytes {s:,}-{s + n - 1:,} ({n:,})")
    if "--write" in sys.argv:
        with open(bram.LAYOUT_PATH, "w") as f:
            json.dump(lo, f, indent=1)
            f.write("\n")
        print("wrote", os.path.relpath(bram.LAYOUT_PATH, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
