"""The first hardware test stages H0–H5 (marker ``hw``; never run by default; added with milestone M6, the hardware
backends). Requires a free board:

    BGM_HW_SERIAL=<serial> pytest -m hw tests/hw -x

Rules (docs/guide/operations.md): boards only via iCEFARM; every bitstream passes the firmware interlock (S3) and the
client verifier (S4) — the backends refuse otherwise; health check before and after; stop at the first unexpected
result (-x). Stages: H0 health; H1 clocked-digital-stream: reference delay line, constants and random genomes on
twoin/fabric8 equal the Step() model bit for bit; H2 the same on the own/0 + pin-gene variant; H3 the same on zigzag
and alt4; H4 timed-analog-measurement: Thompson wire and constant controls; H5 health."""

from __future__ import annotations

import os
import random
import subprocess

import pytest

pytestmark = pytest.mark.hw
SERIAL = os.environ.get("BGM_HW_SERIAL")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if not SERIAL:
    pytest.skip("set BGM_HW_SERIAL to run hardware stages", allow_module_level=True)


def health():
    r = subprocess.run(
        [os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), SERIAL],
        capture_output=True,
        text=True,
    )
    return "1/1 evaluations passed" in r.stdout


def stream_equal_model(mode_name, n_random=8, **opts):
    from bgm.backends import get_backend
    from bgm.models.step import simulate
    from bgm.modes import get_mode
    from bgm.tasks import get_task
    from bgm.tasks.base import concat_inputs
    from bgm.tasks.references import reference

    m = get_mode(mode_name, **opts)
    t = get_task("delay-line", d=8)
    eps = t.stimulus("train", 2026)
    rnd = random.Random(5)
    ref = reference(t, m)
    gs = [ref, m.constant_genome(0), m.constant_genome(1)] + [m.random_genome(rnd) for _ in range(n_random)]
    be = get_backend("clocked-digital-stream", mode=m, serials=[SERIAL], health_check=False)
    try:
        evs = be.evaluate(gs, eps)
    finally:
        be.close()
    bits = concat_inputs(eps)
    agree = 0
    for g, e in zip(gs, evs):
        r = simulate(m.decode(g), bits, settle_iters=50)
        if r.converged:
            assert e.outs == r.outputs["out"]
            agree += 1
    assert t.score(eps, evs[0].outs).fitness == 1.0
    assert agree >= 3


def test_h0_health():
    assert health()


def test_h1_stream_fabric8():
    stream_equal_model("twoin", preset="fabric8")
    assert health()


def test_h2_stream_own0_pin():
    stream_equal_model("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene")
    assert health()


@pytest.mark.parametrize("mode_name", ["zigzag", "alt4", "onein"])
def test_h3_stream_lutgrid(mode_name):
    stream_equal_model(mode_name)
    assert health()


def test_h4_tone_thompson_controls():
    from bgm.backends import get_backend
    from bgm.modes import get_mode
    from bgm.tasks import get_task

    m = get_mode("thompson")
    t = get_task("tone-analog")
    stim = t.stimulus("train", 1, 0)
    be = get_backend("timed-analog-measurement", mode=m, serials=[SERIAL], health_check=False, clocked=True)
    try:
        wire, c0, c1 = be.evaluate([m.wire_genome(), m.constant_genome(0), m.constant_genome(1)], stim)
    finally:
        be.close()
    duty = [
        sum(s["high_us"] for s in e.info["segments"]) / sum(s["dur_us"] for s in e.info["segments"])
        for e in (wire, c0, c1)
    ]
    assert 0.4 < duty[0] < 0.6  # a wire copies the tone
    assert duty[1] > 0.99 and duty[2] < 0.01  # inv=True: F = 0 -> pin high, F = 1 -> pin low
    assert health()


def test_h5_health():
    assert health()
