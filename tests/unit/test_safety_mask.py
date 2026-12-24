"""The fast safety check's pure logic (no IceStorm needed): the mask comparison, the list of bit kinds a genome may
change, and that any change to a safety rule renames — and so invalidates — every mask (docs/guide/safety-checks.md)."""

from __future__ import annotations

import numpy as np

from bgm.chip import safety_mask as S


def _mask(n=16):
    """A 16-byte base of zeros whose mask allows bit 0 of byte 3 and all of byte 10."""
    m = np.zeros(n, dtype=np.uint8)
    m[3], m[10] = 0x01, 0xFF
    return S.SafetyMask(bytes(n), m, {})


def test_inside_mask_accepted():
    """Changes only inside the mask pass the fast check."""
    d = bytearray(16)
    d[3], d[10] = 0x01, 0x5A
    assert _mask().check(bytes(d))
    assert _mask().check(bytes(16))  # the base itself


def test_outside_mask_needs_full_check():
    """A single bit outside the mask — even next to an allowed one — fails the fast check (it then gets S4)."""
    for byte, val in ((3, 0x02), (0, 0x80), (15, 0x01)):
        d = bytearray(16)
        d[byte] = val
        assert not _mask().check(bytes(d))


def test_length_mismatch_needs_full_check():
    """A bitstream of another length never passes the fast check."""
    assert not _mask().check(bytes(15))
    assert not _mask().check(bytes(17))


def test_forbidden_bit_kinds():
    """Logic-cell settings, buffers and routing may change; IO pin configuration, unnamed bits and other tile types
    may not; an IO-tile bit is forbidden if ANY of its names is not routing/buffer."""
    named = {
        ("logic", 10, 30, 0, 36): {"LC_0 ..."},
        ("logic", 10, 30, 2, 3): {"buffer sp4_h_r_0 local_g0_0"},
        ("io", 18, 31, 10, 12): {"buffer local_g0_1 io_1/D_OUT_0"},
        ("io", 18, 31, 1, 1): {"IOB_0 PINTYPE_0"},
        ("io", 18, 31, 2, 2): {"routing a b", "IoCtrl IE_0"},
        ("logic", 11, 30, 1, 1): set(),
        ("ramb", 6, 30, 0, 0): {"routing a b"},  # a span-wire switch in a RAM tile: allowed (mask version 3)
        ("ramb", 6, 30, 1, 7): {"RamConfig PowerUp"},  # the RAM's own configuration: forbidden
        ("ramt", 6, 29, 2, 2): {"buffer sp4_h_r_0 local_g0_0"},  # a buffer onto a local track: forbidden
        ("ramb", 19, 23, 0, 19): {"buffer sp12_v_b_3 sp4_v_b_13"},  # a buffer between two span wires: allowed (v4)
        ("ramb", 19, 23, 5, 5): {"buffer sp4_h_r_0 ram/WADDR_0"},  # a buffer into the RAM: forbidden
        ("logic", 10, 29, 9, 9): {"buffer sp12_v_b_3 sp4_v_b_13", "ColBufCtrl glb_netwk_0"},  # mixed: forbidden
        ("ramt", 6, 29, 3, 3): {"routing a b", "ColBufCtrl glb_netwk_0"},  # mixed with a forbidden function
    }
    bad = S.forbidden(named)
    assert set(bad) == {("io", 18, 31, 1, 1), ("io", 18, 31, 2, 2), ("logic", 11, 30, 1, 1), ("ramb", 6, 30, 1, 7),
                        ("ramt", 6, 29, 2, 2), ("ramt", 6, 29, 3, 3), ("ramb", 19, 23, 5, 5),
                        ("logic", 10, 29, 9, 9)}  # fmt: skip


class _Mode:
    """Just enough of a mode for ``mask_key``."""

    name = "twoin"

    def template_key(self):
        return "abc"


def test_rule_change_renames_every_mask(monkeypatch):
    """Changing the allowed bit kinds (or any other safety rule) changes every mask's name, so old masks no longer
    load and the full check runs until masks are rebuilt."""
    k1 = S.mask_key(_Mode(), True, {})
    monkeypatch.setattr(S, "ALLOWED", {**S.ALLOWED, "io": ("buffer", "routing", "IOB_")})
    k2 = S.mask_key(_Mode(), True, {})
    assert k1 != k2
    assert k1.split("_")[:2] == k2.split("_")[:2]  # same mode and template, different rules fingerprint


def test_variant_and_outputs_rename_the_mask():
    """Clocked/clockless and the allowed outputs (multi-output stream) are separate masks."""
    a = S.mask_key(_Mode(), True, {})
    b = S.mask_key(_Mode(), False, {})
    c = S.mask_key(_Mode(), True, {"outputs": frozenset({"io_18_31_1", "io_16_31_0"})})
    assert len({a, b, c}) == 3


def test_bram_rule_renames_every_mask(monkeypatch):
    """Allowing block-RAM data (mask version 2) is a safety rule: switching it off, or a different stored BRAM layout,
    changes every mask's name (WORKLOG item 15)."""
    from bgm.chip import bram

    k1 = S.mask_key(_Mode(), True, {})
    monkeypatch.setattr(S, "ALLOW_BRAM_DATA", False)
    k2 = S.mask_key(_Mode(), True, {})
    monkeypatch.setattr(S, "ALLOW_BRAM_DATA", True)
    lo = dict(bram.layout())
    lo["bram_runs"] = [[1, 2]]
    monkeypatch.setattr(bram, "layout", lambda: lo)
    k3 = S.mask_key(_Mode(), True, {})
    assert len({k1, k2, k3}) == 3
