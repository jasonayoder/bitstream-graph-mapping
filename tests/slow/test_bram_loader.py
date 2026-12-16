"""The BRAM loader (``timing/bram/loader/``, WORKLOG item 15, M3) in the CXXRTL twin of the stream firmware: words
written at run time over the stream pins are read back exactly, with frames back to back; and, where the rebuilt
nextpnr exists, the loader's bitstream passes the safety checks S3 and S4 (it drives only pin 27). Needs yosys and
g++; the simulation also needs ``yosys-config`` (the CXXRTL headers; Ubuntu package yosys-dev)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

import pytest

import bgm.chip.env  # noqa: F401

pytestmark = pytest.mark.slow
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOADER = os.path.join(ROOT, "timing", "bram", "loader")


@pytest.mark.skipif(not (shutil.which("yosys") and shutil.which("yosys-config") and shutil.which("g++")),
                    reason="yosys, yosys-config (CXXRTL headers; Ubuntu package yosys-dev) or g++ missing")  # fmt: skip
def test_loader_reads_back_what_it_wrote():
    """42 run-time writes (random places in 4 block RAMs, plus the first and last address) read back exactly."""
    r = subprocess.run([sys.executable, os.path.join(LOADER, "loader_trial.py"), "sim"], capture_output=True,
                       text=True, cwd=ROOT)  # fmt: skip
    assert r.returncode == 0, r.stdout + r.stderr
    assert "42/42 words" in r.stdout


@pytest.mark.skipif(not os.path.exists(os.path.join(ROOT, "ctrnn", "build", "tools", "nextpnr-ice40")),
                    reason="the rebuilt nextpnr is not here")  # fmt: skip
def test_loader_bitstream_is_safe():
    """The loader bitstream (30 block RAMs) passes the firmware interlock S3 and the full client verifier S4."""
    sys.path.insert(0, LOADER)
    import loader_trial

    data = loader_trial.build_and_verify()
    assert len(data) == 104090
