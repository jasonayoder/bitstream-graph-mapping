"""The pulse-ring design (``pulse_decay/``, WORKLOG item 21) without a board: the build's checks (the loop survives
place-and-route, firmware interlock rules S3, full pin check S4) and the whole design in the event-driven netlist
simulation — command frames, pulse generator, ring, ripple lap counter and readout, with the cycle layout of
``frames.py``. Needs yosys, the repository's nextpnr and IceStorm (skipped otherwise)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

import pytest

import bgm.chip.env  # noqa: F401

pytestmark = pytest.mark.slow
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PD = os.path.join(ROOT, "pulse_decay")
HAVE = bool(shutil.which("yosys") and shutil.which("icepack")) and os.path.exists(
    os.path.join(ROOT, "ctrnn", "build", "tools", "nextpnr-ice40")
)


@pytest.fixture(scope="module")
def built():
    """Build the 9-stage compact ring (its checks raise on failure) and return the simulation module."""
    if not HAVE:
        pytest.skip("needs yosys, IceStorm and the rebuilt nextpnr")
    r = subprocess.run([sys.executable, os.path.join(PD, "build.py"), "n9c"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "42 fixed cells in place, S3 ok, S4 ok" in r.stdout
    sys.path.insert(0, PD)
    import sim

    return sim


def test_control_stays_at_zero(built):
    """Without a trigger nothing circulates: 0 laps, ring idle, for both polarities."""
    for pol in (0, 1):
        laps, _, fate, _ = built.trials("n9c", [{"pol": pol, "wsel": 3, "pulse": False}])[0]
        assert (laps, fate) == (0, "none")


def test_pulse_circulates_and_is_counted(built):
    """With equal rise and fall delays a pulse persists: the count rises by one lap per 9 ns (9 stages of 1 ns)."""
    _, _, fate, counts = built.trials("n9c", [{"pol": 0, "wsel": 3}], period=400.0)[0]
    assert fate == "running"
    steps = {b - a for a, b in zip(counts, counts[1:])}
    assert steps == {36 * 400 // 9}


def test_shrinking_pulse_dies_and_growing_pulse_saturates(built):
    """Rise slower than fall: a high pulse shrinks and dies (ring idle again); a low pulse grows until it fills the
    ring (count stopped, ring at the other level). The two are told apart by the level bit."""
    slow_rise = {"ring_rise": 1.03, "ring_fall": 1.0}
    laps, stopped, fate, _ = built.trials("n9c", [{"pol": 0, "wsel": 3}], **slow_rise)[0]
    assert fate == "died" and 3 < laps < 40 and stopped == 0
    laps, _, fate, _ = built.trials("n9c", [{"pol": 1, "wsel": 3}], **slow_rise)[0]
    assert fate == "saturated" and 3 < laps < 60


def test_wider_pulses_live_longer_and_trials_do_not_leak(built):
    """Lifetime grows with the pulse width (2, 4, 6 stages: all shorter than one lap of 9), a pulse as long as a lap
    (9 stages) fills the ring at once, and several trials in one stream do not disturb each other."""
    specs = [{"pol": 0, "wsel": k} for k in (1, 3, 4, 5)] + [{"pol": 0, "wsel": 3, "pulse": False}]
    res = built.trials("n9c", specs, ring_rise=1.03, ring_fall=1.0)
    laps = [r[0] for r in res[:3]]
    assert [r[2] for r in res[:3]] == ["died"] * 3 and laps == sorted(laps) and laps[0] < laps[2]
    assert res[3][2] == "saturated"
    assert res[4][2] == "none"


def test_calibration_counts_the_delay_chain(built):
    """In calibration mode the chain oscillates through the selected tap: longer taps give lower rates."""
    rates = []
    for k in (0, 3, 7):
        _, _, fate, counts = built.trials("n9c", [{"pol": 0, "wsel": k, "cal": True}])[0]
        assert fate == "running"
        rates.append(counts[-1] - counts[0])
    assert rates[0] > rates[1] > rates[2] > 0


def test_lap_mode_measures_the_lap_time(built):
    """In lap mode the cleared ring oscillates with a period of two laps: 9 stages of 1 ns → one count per 18 ns."""
    _, _, fate, counts = built.trials("n9c", [{"pol": 0, "wsel": 7, "lap": True}], period=400.0)[0]
    assert fate == "running"
    assert {b - a for a, b in zip(counts, counts[1:])} == {36 * 400 // 18}
