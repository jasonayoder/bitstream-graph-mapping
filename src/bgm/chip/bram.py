"""Block RAM (BRAM) inside a UP5K bitstream, the bitstream's own checksum, and *patches* (WORKLOG item 15).

Why this exists: sending a whole 104,090-byte bitstream to a board costs 175 ms of USB transfer per evaluation. If
the board keeps a *base* bitstream in its RAM, the PC can send only the bytes that differ (a *patch*), and the board
— or the board's RP2350 on its own — can change block-RAM contents and reprogram the FPGA in about 24 ms. This module
is the PC side of that, and the reference the firmware (`firmware/clocked-digital-stream`, version 4) must agree
with byte for byte (`host_test.c patch` is compared with it by the tests).

Three facts, measured with IceStorm and stored in ``src/bgm/data/bram_layout.json`` (``derive_layout``):

1. **Where BRAM sits.** icepack writes all 30 block RAMs of the UP5K (4 banks) after the logic and routing, as 8
   contiguous runs of data bytes, bytes 88,646–104,081. The command bytes around them are the same in every design.
2. **The checksum.** Bytes 104,085–104,086 are a CRC-16-CCITT (start value 0xFFFF) over bytes 12–104,084 (from the
   "reset CRC" command on). Any edit must recompute it, or the FPGA refuses the whole configuration.
3. **A patch** is a list of records: offset (3 bytes, big-endian), length (2 bytes, big-endian), then the new bytes.
   The PC always computes the complete new bitstream, checks it (S3 firmware interlock and safety mask or S4, as for
   a full upload) and sends ``P n=<patch bytes> base=<crc32 of the board's base> crc=<crc32 of the result>`` + the
   patch. The board applies it to a copy of its base, refuses it if either CRC-32 differs, and runs its interlock on
   the result before loading. So a patched bitstream is exactly the bytes the PC verified.

Safety (docs/guide/safety-checks.md): BRAM contents are data the fabric reads; they are not configuration of any IO
cell. ``bram_data_mask()`` lists exactly the BRAM data bits, for the safety mask (``bgm.chip.safety_mask``)."""

from __future__ import annotations

import functools
import json
import os
import random
import subprocess
import tempfile
import zlib

import numpy as np

LAYOUT_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "bram_layout.json")
REC_HDR = 5  # bytes per patch record header: offset (3) + length (2)
MAX_REC = 0xFFFF  # longest record a 2-byte length can describe


@functools.lru_cache(maxsize=1)
def layout() -> dict:
    """The stored UP5K BRAM layout (``bram_layout.json``): size, checksum position, BRAM data runs and the command
    bytes around them."""
    with open(LAYOUT_PATH) as f:
        return json.load(f)


# ---------------------------------------------------------------- the bitstream's checksum (CRC-16-CCITT)
@functools.lru_cache(maxsize=1)
def _crc16_table() -> list[int]:
    """The 256-entry table of CRC-16-CCITT (polynomial 0x1021, most significant bit first), as icepack computes it."""
    t = []
    for b in range(256):
        c = b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) if c & 0x8000 else (c << 1)
        t.append(c & 0xFFFF)
    return t


def crc16(data: bytes, crc: int = 0xFFFF) -> int:
    """CRC-16-CCITT of ``data`` (start 0xFFFF): the checksum icepack writes at the end of every bitstream."""
    t = _crc16_table()
    for b in data:
        crc = ((crc << 8) & 0xFFFF) ^ t[((crc >> 8) ^ b) & 0xFF]
    return crc


def crc_ok(bs: bytes) -> bool:
    """Whether the bitstream's stored checksum matches its content (the FPGA rejects the configuration if not)."""
    lo = layout()
    a, b = lo["crc_bytes"]
    return crc16(bs[lo["crc_start"] : a]) == int.from_bytes(bs[a : b + 1], "big")


def fix_crc(bs: bytearray) -> None:
    """Recompute and store the checksum after an edit (in place)."""
    lo = layout()
    a, b = lo["crc_bytes"]
    bs[a : b + 1] = crc16(bytes(bs[lo["crc_start"] : a])).to_bytes(2, "big")


# ---------------------------------------------------------------- where BRAM is
def bram_runs() -> list[tuple[int, int]]:
    """The BRAM data runs as (first byte, number of bytes): 15,360 bytes in all on the UP5K."""
    return [tuple(r) for r in layout()["bram_runs"]]


def structure_ok(bs: bytes) -> bool:
    """Whether ``bs`` has the expected BRAM section: its size and the command bytes before, between and after the BRAM
    data runs. The firmware checks the same before it changes BRAM bytes on its own (route a′)."""
    lo = layout()
    if len(bs) != lo["size"]:
        return False
    return all(bs[s : s + len(bytes.fromhex(h))] == bytes.fromhex(h) for s, h in lo["bram_commands"])


def bram_data_mask() -> np.ndarray:
    """A byte array the size of a bitstream with 0xFF on every BRAM data byte and 0 elsewhere: the bits a change of
    BRAM contents can touch (for the safety mask)."""
    m = np.zeros(layout()["size"], dtype=np.uint8)
    for s, n in bram_runs():
        m[s : s + n] = 0xFF
    return m


def random_bram(bs: bytes, rnd: random.Random, fraction: float = 1.0) -> bytes:
    """``bs`` with random BRAM contents (all BRAM bytes, or a random ``fraction`` of them) and a fixed checksum: the
    PC-side twin of the firmware's on-board generator."""
    out = bytearray(bs)
    for s, n in bram_runs():
        for k in range(s, s + n):
            if fraction >= 1.0 or rnd.random() < fraction:
                out[k] = rnd.randrange(256)
    fix_crc(out)
    return bytes(out)


# ---------------------------------------------------------------- patches
def crc32(data: bytes) -> int:
    """The standard CRC-32 (zlib): how the board checks that it holds the right base and built the right result."""
    return zlib.crc32(data) & 0xFFFFFFFF


def make_patch(base: bytes, new: bytes, merge_gap: int = REC_HDR) -> bytes:
    """The records that turn ``base`` into ``new``: every run of differing bytes, with runs closer than ``merge_gap``
    equal bytes merged (a record header costs 5 bytes)."""
    if len(base) != len(new):
        raise ValueError("patch: base and new differ in length")
    diff = np.flatnonzero(np.frombuffer(base, np.uint8) != np.frombuffer(new, np.uint8))
    out = bytearray()
    i = 0
    while i < len(diff):
        s = e = int(diff[i])
        i += 1
        while i < len(diff) and diff[i] - e <= merge_gap and diff[i] - s < MAX_REC:
            e = int(diff[i])
            i += 1
        out += s.to_bytes(3, "big") + (e - s + 1).to_bytes(2, "big") + new[s : e + 1]
    return bytes(out)


def apply_patch(base: bytes, patch: bytes) -> bytes:
    """Apply ``patch`` to a copy of ``base`` (the firmware does exactly this). Raises ValueError on a malformed patch
    (a record running past the end of the patch or the bitstream)."""
    out, k = bytearray(base), 0
    while k < len(patch):
        if k + REC_HDR > len(patch):
            raise ValueError("patch: truncated record header")
        off, n = int.from_bytes(patch[k : k + 3], "big"), int.from_bytes(patch[k + 3 : k + 5], "big")
        k += REC_HDR
        if n == 0 or k + n > len(patch) or off + n > len(out):
            raise ValueError("patch: record out of range")
        out[off : off + n] = patch[k : k + n]
        k += n
    return bytes(out)


def patch_line(base: bytes, new: bytes, patch: bytes) -> str:
    """The header line in front of a patch: its length and the CRC-32 of the base it applies to and of the result."""
    return f"P n={len(patch)} base={crc32(base):08x} crc={crc32(new):08x}\n"


# ---------------------------------------------------------------- deriving the layout (IceStorm; tools only)
def _fill_ram(asc_text: str, hexdigit: str) -> str:
    """The ``.asc`` text with every BRAM word set to ``hexdigit`` repeated (only ``.ram_data`` lines change)."""
    lines, out, i = asc_text.split("\n"), [], 0
    while i < len(lines):
        out.append(lines[i])
        if lines[i].startswith(".ram_data"):
            out.extend([hexdigit * 64] * 16)  # 16 lines of 64 hex digits = 256 words of 16 bits
            i += 17
            continue
        i += 1
    return "\n".join(out)


def derive_layout(bin_path: str) -> dict:
    """Find the BRAM layout with IceStorm from any UP5K bitstream: pack it once with every BRAM bit 0 and once with
    every bit 1; the bytes that differ (except the checksum) are the BRAM data runs. Also records the command bytes
    before, between and after the runs, which ``structure_ok`` and the firmware check."""
    with tempfile.TemporaryDirectory() as td:
        asc = os.path.join(td, "a.asc")
        subprocess.run(["iceunpack", bin_path, asc], check=True, capture_output=True)
        text, packed = open(asc).read(), {}
        for d in "0f":
            open(os.path.join(td, f"{d}.asc"), "w").write(_fill_ram(text, d))
            subprocess.run(["icepack", os.path.join(td, f"{d}.asc"), os.path.join(td, f"{d}.bin")], check=True)
            packed[d] = open(os.path.join(td, f"{d}.bin"), "rb").read()
    a, b = packed["0"], packed["f"]
    size = len(a)
    crc_bytes = [size - 5, size - 4]  # icepack: ... 0x22 <crc hi> <crc lo> 0x01 0x06 0x00
    diff = [k for k in range(size) if a[k] != b[k] and k not in crc_bytes]
    runs: list[list[int]] = []
    for k in diff:
        if runs and k == runs[-1][0] + runs[-1][1]:
            runs[-1][1] += 1
        else:
            runs.append([k, 1])
    if not all(b[k] == 0xFF and a[k] == 0 for k in diff):
        raise RuntimeError("BRAM layout: a changed byte is not pure BRAM data")
    cmds = [[runs[0][0] - 14, a[runs[0][0] - 14 : runs[0][0]].hex()]]  # bank height, bank, offset, width, write
    for (s0, n0), (s1, _) in zip(runs, runs[1:]):
        cmds.append([s0 + n0, a[s0 + n0 : s1].hex()])
    end = runs[-1][0] + runs[-1][1]
    cmds.append([end, a[end : crc_bytes[0]].hex()])
    return {
        "device": "UP5K",
        "size": size,
        "crc_start": 12,
        "crc_bytes": crc_bytes,
        "bram_runs": runs,
        "bram_bytes": sum(n for _, n in runs),
        "bram_commands": cmds,
        "derived_from": bin_path,
    }
