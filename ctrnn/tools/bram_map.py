#!/usr/bin/env python3
"""Where every block RAM bit lives in the 104,090-byte bitstream (plan test T0.5), measured with icepack.

Method: take any valid .asc, replace the contents of all 30 block RAMs by 18 patterns that spell each bit's global
index in binary (plus an all-ones pattern), pack each with icepack and read the index of every file bit back.
Then check the map: for random contents, patching a packed file through the map and recomputing the CRC must give
exactly the bytes icepack produces for those contents.

Logical index of a bit: RAM tile (x, y) in the order of the .asc file, word 0..255, bit 0..15 (256 x 16 mode;
.ram_data row r holds words 16r+15 .. 16r, most significant hex digit first, identical to INIT_r).

    .venv312/bin/python ctrnn/tools/bram_map.py BASE.asc [--out ctrnn/build/bram_map.json]

BASE.asc must list all 30 RAM tiles: use one written by iceunpack (nextpnr only writes .ram_data for used RAMs).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import tempfile

BLOCK = re.compile(r"^\.ram_data (\d+) (\d+)\n((?:[0-9a-f]{64}\n){16})", re.M)


def tiles(asc: str) -> list[tuple[int, int]]:
    return [(int(m.group(1)), int(m.group(2))) for m in BLOCK.finditer(asc)]


def with_contents(asc: str, words: dict[tuple[int, int], list[int]]) -> str:
    """The .asc text with the 256 sixteen-bit words of each RAM tile replaced."""

    def repl(m: re.Match) -> str:
        w = words[(int(m.group(1)), int(m.group(2)))]
        rows = ["".join(f"{w[16 * r + i]:04x}" for i in reversed(range(16))) for r in range(16)]
        return f".ram_data {m.group(1)} {m.group(2)}\n" + "\n".join(rows) + "\n"

    return BLOCK.sub(repl, asc)


def pack(asc: str) -> bytes:
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "x.asc"), os.path.join(d, "x.bin")
        open(a, "w").write(asc)
        subprocess.run(["icepack", a, b], check=True)
        return open(b, "rb").read()


def crc16(data: bytes) -> int:
    """CRC-16-CCITT as in icepack (initial value 0xFFFF, most significant bit first, no final XOR)."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc


def crc_span(b: bytes) -> tuple[int, int]:
    """(start, position of the two CRC bytes): the CRC covers b[start:pos], from after the reset-CRC command
    (01 05, right after the frequency command that follows the 7E AA 99 7E preamble) up to and including the 0x22
    command byte; the file ends with  22 hi lo 01 06 00."""
    sync = b.index(bytes.fromhex("7eaa997e"))
    start = b.index(b"\x01\x05", sync) + 2
    pos = len(b) - 5
    assert b[pos - 1] == 0x22 and b[-3:] == b"\x01\x06\x00"
    return start, pos


def fix_crc(b: bytearray) -> None:
    start, pos = crc_span(b)
    c = crc16(bytes(b[start:pos]))
    b[pos], b[pos + 1] = c >> 8, c & 0xFF


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("asc")
    ap.add_argument("--out")
    a = ap.parse_args()
    asc = open(a.asc).read()
    tl = tiles(asc)
    nbits = len(tl) * 4096
    nk = (nbits - 1).bit_length()
    zero = pack(with_contents(asc, {t: [0] * 256 for t in tl}))
    ones = pack(with_contents(asc, {t: [0xFFFF] * 256 for t in tl}))
    start, pos = crc_span(zero)
    assert crc16(zero[start:pos]) == zero[pos] << 8 | zero[pos + 1], "CRC rule does not reproduce icepack's CRC"

    # file bit positions (byte * 8 + bit, bit 7 = first on the wire) that belong to RAM contents
    member = [
        i * 8 + (7 - j)
        for i in range(len(zero))
        if i not in (pos, pos + 1)
        for j in range(8)
        if (zero[i] ^ ones[i]) >> (7 - j) & 1
    ]
    assert len(member) == nbits, (len(member), nbits)
    code = dict.fromkeys(member, 0)
    for k in range(nk):
        words = {
            t: [sum(((r * 4096 + w * 16 + bit) >> k & 1) << bit for bit in range(16)) for w in range(256)]
            for r, t in enumerate(tl)
        }
        b = pack(with_contents(asc, words))
        for p in member:
            code[p] |= (b[p >> 3] >> (p & 7) & 1) << k
    where = [0] * nbits  # logical index -> file bit position
    for p, g in code.items():
        where[g] = p
    assert sorted(code.values()) == list(range(nbits)), "map is not one-to-one"

    # validation: patch the all-zero image through the map and compare with icepack, several random images
    rnd = random.Random(1)
    for trial in range(3):
        words = {t: [rnd.getrandbits(16) for _ in range(256)] for t in tl}
        want = pack(with_contents(asc, words))
        got = bytearray(zero)
        for r, t in enumerate(tl):
            for w in range(256):
                for bit in range(16):
                    if words[t][w] >> bit & 1:
                        p = where[r * 4096 + w * 16 + bit]
                        got[p >> 3] |= 1 << (p & 7)
        fix_crc(got)
        assert bytes(got) == want, f"trial {trial}: patched image differs from icepack"
    lo, hi = min(member) >> 3, max(member) >> 3
    print(
        f"{len(tl)} RAM tiles, {nbits} bits; contents occupy file bytes {lo}..{hi}; CRC bytes at {pos},{pos + 1}; "
        f"CRC covers bytes {start}..{pos - 1}"
    )
    print("patch-through-map + CRC == icepack for 3 random images of all RAMs: PASS")
    # describe the layout: per RAM tile, the file byte range and the spacing of bits and words
    for t in sorted(tl):
        r = tl.index(t)
        ps = where[r * 4096 : (r + 1) * 4096]
        print(
            f"  tile {t}: bytes {min(ps) >> 3}..{max(ps) >> 3}; word 0 bit 0 at byte {ps[0] >> 3} bit {ps[0] & 7}; "
            f"bit 1 {ps[1] - ps[0]:+d}, word 1 {ps[16] - ps[0]:+d}, word 16 {ps[256] - ps[0]:+d} file bits"
        )
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump({"tiles": tl, "crc_start": start, "crc_pos": pos, "where": where}, open(a.out, "w"))
        print("map written to", a.out)


if __name__ == "__main__":
    main()
