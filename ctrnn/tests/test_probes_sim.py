"""Register-level simulation of the tool probes (yosys cell models + CXXRTL, driven like the stream2 firmware)."""

import os
import random
import shutil
import subprocess

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(shutil.which("yosys") is None, reason="yosys not installed")


def sim(name: str, bits: str) -> tuple[str, str]:
    out = subprocess.run(
        [os.path.join(HERE, "tools", "sim_stream.sh"), name, bits], check=True, capture_output=True, text=True
    )
    dout, sync = out.stdout.split()
    return dout, sync


def pat(a: int) -> int:
    return ((a * 0x9E37) ^ 0x5A5A) & 0xFFFF


def test_ebr_rom_reads_back_its_image():
    n = 16 * 256 + 32  # every word once, then the wrap to word 0
    dout, sync = sim("probe_ebr_rom", "0" * n)
    for t in range(n):
        assert dout[t] == str(pat((t // 16) % 256) >> (t % 16) & 1), f"cycle {t}"
        assert sync[t] == ("1" if t % 16 == 0 else "0")


@pytest.mark.parametrize("seed", [1, 2])
def test_mac16_signed_times_unsigned(seed):
    rnd = random.Random(seed)
    corner = [0, 1, 0x7FFF, 0x8000, 0xFFFF]
    pairs = [(a, b) for a in corner for b in corner] + [(rnd.getrandbits(16), rnd.getrandbits(16)) for _ in range(200)]
    bits = ""
    for a, b in pairs:
        v = a | b << 16
        bits += "".join(str(v >> i & 1) for i in range(32)) + "0" * 32
    bits += "0" * 64
    dout, _ = sim("probe_mac16", bits)
    for k, (a, b) in enumerate(pairs):
        sa = a - 0x10000 if a & 0x8000 else a  # A signed, B unsigned (probe defaults)
        want = (sa * b) & 0xFFFFFFFF
        got = sum(int(dout[64 * k + 63 + i]) << i for i in range(32))  # bit 0 in cycle 63 of the operand frame
        assert got == want, f"pair {k}: {a:#06x} * {b:#06x}"


# No simulation test for probe_spram: yosys' SB_SPRAM256KA model has a 16,384-iteration reset loop that stalls
# `proc` (stopped after 8 minutes and 0.9 GB on 2026-12-10). The single-port RAM needs its own simulation model
# before it is used; see notes/02.
