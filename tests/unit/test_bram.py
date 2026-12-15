"""Patches and the bitstream checksum (``bgm.chip.bram``, WORKLOG item 15), without IceStorm: the CRC-16 icepack
writes, patch records that rebuild exactly the target, refusal of malformed patches, and a consistent stored BRAM
layout. Why it matters: a board running firmware version 4 loads a bitstream rebuilt from its base and a patch, so the
rebuild must give exactly the bytes the PC verified."""

from __future__ import annotations

import random
import zlib

import pytest

from bgm.chip import bram


def test_crc16_is_ccitt():
    """The checksum is CRC-16-CCITT with start value 0xFFFF (standard check value of "123456789": 0x29B1)."""
    assert bram.crc16(b"123456789") == 0x29B1


def _bitstream(seed=1) -> bytes:
    """A synthetic bitstream-sized byte string with a valid checksum (layout positions only, not a real design)."""
    rnd = random.Random(seed)
    b = bytearray(rnd.randrange(256) for _ in range(bram.layout()["size"]))
    bram.fix_crc(b)
    return bytes(b)


def test_fix_crc_and_check():
    """``fix_crc`` makes ``crc_ok`` true; changing any byte inside the checksummed range makes it false."""
    b = bytearray(_bitstream())
    assert bram.crc_ok(bytes(b))
    b[bram.bram_runs()[0][0]] ^= 1
    assert not bram.crc_ok(bytes(b))


def test_patch_roundtrip_and_size():
    """A patch rebuilds the target exactly; nearby changes are merged into one record; identical input = empty
    patch."""
    base = _bitstream(1)
    new = bytearray(base)
    for k in (100, 102, 50_000, 90_000):
        new[k] ^= 0xFF
    bram.fix_crc(new)
    p = bram.make_patch(base, bytes(new))
    assert bram.apply_patch(base, p) == bytes(new)
    n_records = 0
    k = 0
    while k < len(p):
        n_records += 1
        k += bram.REC_HDR + int.from_bytes(p[k + 3 : k + 5], "big")
    assert n_records == 4  # 100+102 merged; 50,000; 90,000; the checksum
    assert bram.make_patch(base, base) == b""


def test_random_bram_changes_only_bram_and_checksum():
    """The PC twin of the firmware's bench changes BRAM data bytes and the checksum, nothing else."""
    base = _bitstream(2)
    new = bram.random_bram(base, random.Random(3))
    m = bram.bram_data_mask()
    crc = set(bram.layout()["crc_bytes"])
    assert bram.crc_ok(new)
    assert all(m[k] or k in crc for k in range(len(base)) if base[k] != new[k])


@pytest.mark.parametrize(
    "patch",
    [b"\x00\x00\x10", b"\x00\x00\x10\x00\x05ab", b"\x01\x96\x99\x00\x04abcd", b"\x00\x00\x10\x00\x00"],
)
def test_malformed_patch_refused(patch):
    """Truncated records, records past the end of the patch or the bitstream, and empty records are refused."""
    with pytest.raises(ValueError):
        bram.apply_patch(_bitstream(), patch)


def test_patch_line_and_layout():
    """The P line carries the patch length and the CRC-32s; the stored layout is consistent (runs inside the
    bitstream, ordered, 15,360 BRAM bytes, checksum after the BRAM)."""
    base, new = _bitstream(4), _bitstream(5)
    p = bram.make_patch(base, new)
    assert bram.patch_line(base, new, p) == f"P n={len(p)} base={zlib.crc32(base):08x} crc={zlib.crc32(new):08x}\n"
    lo = bram.layout()
    runs = bram.bram_runs()
    assert sum(n for _, n in runs) == lo["bram_bytes"] == 30 * 256 * 2
    assert all(a + n <= b for (a, n), (b, _) in zip(runs, runs[1:]))
    assert runs[-1][0] + runs[-1][1] <= lo["crc_bytes"][0] < lo["size"]


def test_usb_payload_never_ends_on_a_full_packet():
    """An upload whose length is a multiple of 64 bytes gets one space before the header's newline (the boards would
    otherwise wait for its last bytes); other lengths and header-less uploads are unchanged."""
    from bgm.backends.icefarm import usb_payload

    for n in range(1, 2100):
        h = "S hz=1000000 n=4 bits=5\n"
        d = usb_payload(h, b"x" * n)
        assert len(d) % 64 != 0
        assert d.endswith(b"x" * n) and d.split(b"\n")[0].strip() == h.strip().encode()
    assert usb_payload("S a\n", b"y" * 10) == b"S a\n" + b"y" * 10
    assert usb_payload("", b"z" * 128) == b"z" * 128
