#!/usr/bin/env python3
"""Where the block-RAM contents sit inside a pico2-ice bitstream (WORKLOG item 15).

    .venv312/bin/python timing/bram/bram_layout.py [path/to/design.bin]

Why it matters: to change "selected parts of the BRAM" without the PC, the RP2350 could keep the bitstream in its RAM,
overwrite only the bytes that hold the block-RAM contents and reprogram the FPGA. That only works if those bytes are
a fixed, contiguous part of the ``.bin``. This script finds them empirically, with IceStorm only (no hardware): it
unpacks a bitstream to ``.asc`` text, sets every bit of every block RAM (``.ram_data`` sections) to 1, packs it again
and lists the byte ranges of the ``.bin`` that changed (the BRAM bytes, plus the 2-byte checksum).

Result on the UP5K (2026-12-14): all 30 block RAMs (30 x 256 x 16 bit = 15,360 bytes) are the bytes 88,646-104,081
of the 104,090-byte bitstream, in 8 contiguous runs separated by a few command bytes; bytes 104,085-104,086 are the
checksum. Everything before byte 88,646 is the logic, routing and IO configuration."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORDS_PER_BLOCK_LINES = 16  # an .asc ``.ram_data`` section: 16 lines of 64 hex digits = 256 x 16 bit


def fill_ram(asc_text: str, hexdigit: str = "f") -> tuple[str, int]:
    """Return the ``.asc`` text with every block RAM's contents set to ``hexdigit`` everywhere, and the number of
    blocks found. Only the data lines after each ``.ram_data`` header change."""
    lines, out, i, blocks = asc_text.split("\n"), [], 0, 0
    while i < len(lines):
        out.append(lines[i])
        if lines[i].startswith(".ram_data"):
            blocks += 1
            out.extend([hexdigit * 64] * WORDS_PER_BLOCK_LINES)
            i += 1 + WORDS_PER_BLOCK_LINES
            continue
        i += 1
    return "\n".join(out), blocks


def ranges(idx: list[int]) -> list[tuple[int, int]]:
    """Group sorted byte offsets into contiguous (first, last) runs."""
    out: list[tuple[int, int]] = []
    for k in idx:
        if out and k == out[-1][1] + 1:
            out[-1] = (out[-1][0], k)
        else:
            out.append((k, k))
    return out


def main() -> int:
    """Unpack, fill every BRAM, repack, and print which byte ranges of the ``.bin`` hold BRAM contents."""
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "pulse", "ring16.bin")
    with tempfile.TemporaryDirectory() as td:
        asc = os.path.join(td, "a.asc")
        subprocess.run(["iceunpack", src, asc], check=True)
        filled, blocks = fill_ram(open(asc).read())
        open(os.path.join(td, "f.asc"), "w").write(filled)
        subprocess.run(["icepack", asc, os.path.join(td, "a.bin")], check=True)  # repacked as-is, for a fair diff
        subprocess.run(["icepack", os.path.join(td, "f.asc"), os.path.join(td, "f.bin")], check=True)
        a, b = (open(os.path.join(td, n), "rb").read() for n in ("a.bin", "f.bin"))
    diff = [k for k in range(len(a)) if a[k] != b[k]]
    print(f"{src}: {len(a):,} bytes, {blocks} block RAMs, {len(diff):,} bytes change when every BRAM bit is set")
    for first, last in ranges(diff):
        print(f"  bytes {first:,}-{last:,} ({last - first + 1:,})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
