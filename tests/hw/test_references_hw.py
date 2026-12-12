"""H7 (marker hw): every model-verified reference circuit, and the evolved seq-detect 1101 genome, on a board via the
clocked-digital-stream backend. Each must equal the Step() model bit for bit on the held-out stream and score the same.

    BGM_HW_SERIAL=<serial> .venv312/bin/python -m pytest -m hw tests/hw/test_references_hw.py -x
"""

from __future__ import annotations

import json
import os
import subprocess

import pytest

pytestmark = pytest.mark.hw
SERIAL = os.environ.get("BGM_HW_SERIAL")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if not SERIAL:
    pytest.skip("set BGM_HW_SERIAL to run hardware stages", allow_module_level=True)

NEWS = dict(preset="fabric8")
OWN0 = dict(preset="fabric8", inputs="news_own_zero", output="pin_gene")
CASES = [
    ("delay-line", {"d": 8}, OWN0),
    *[("seq-detect", {"pattern": p}, OWN0) for p in ("10", "101", "1101", "11010")],
    *[("pulse-counter", {"k": k}, OWN0) for k in (1, 2, 3)],
    ("debounce", {"m": 2}, OWN0),
    ("debounce", {"m": 3}, NEWS),
    ("tone-discrim", {"target": 8}, NEWS),
]
LOG = os.path.join(ROOT, "results", "hw_references.jsonl")


def health():
    r = subprocess.run(
        [os.path.join(ROOT, "tools", "hardware_checks", "health_check_serial.sh"), SERIAL],
        capture_output=True,
        text=True,
    )
    return "1/1 evaluations passed" in r.stdout


def run_on_board(mode, genomes, stim):
    from bgm.backends import get_backend

    be = get_backend("clocked-digital-stream", mode=mode, serials=[SERIAL], health_check=False, workers=2)
    try:
        return be.evaluate(genomes, stim)
    finally:
        be.close()


@pytest.mark.parametrize("task,params,mopts", CASES)
def test_h7_reference_on_hardware(task, params, mopts):
    from bgm.models.step import simulate
    from bgm.modes import get_mode
    from bgm.tasks import get_task
    from bgm.tasks.base import concat_inputs
    from bgm.tasks.references import reference

    m = get_mode("twoin", **mopts)
    t = get_task(task, **params)
    ref = reference(t, m)
    stim = t.stimulus("heldout", 2026)
    (e,) = run_on_board(m, [ref], stim)
    model = simulate(m.decode(ref), concat_inputs(stim), settle_iters=50).outputs["out"]
    hw_score = t.heldout_evaluation(stim, e).fitness
    with open(LOG, "a") as f:
        f.write(
            json.dumps(
                {
                    "task": task,
                    "params": params,
                    "mode": mopts,
                    "serial": SERIAL,
                    "heldout_hw": hw_score,
                    "equal_model": e.outs == model,
                    "temp_c": e.info.get("temp_c"),
                }
            )
            + "\n"
        )
    assert e.outs == model
    assert hw_score == 1.0


def test_h7_evolved_seq1101_on_hardware():
    from bgm.models.step import simulate
    from bgm.modes import get_mode
    from bgm.recorder import hex_genome
    from bgm.tasks import get_task
    from bgm.tasks.base import concat_inputs

    d = os.path.join(ROOT, "results", "2026-12-02_seq1101_fabric8_core_sim")
    g = hex_genome(json.load(open(os.path.join(d, "best.json")))["genome"])
    m = get_mode("twoin", **OWN0)
    t = get_task("seq-detect", pattern="1101")
    stim = t.stimulus("heldout", 2026)
    (e,) = run_on_board(m, [g], stim)
    r = simulate(m.decode(g), concat_inputs(stim), settle_iters=50)
    hw = t.heldout_evaluation(stim, e).fitness
    sim = t.heldout_score(stim, r.outputs["out"]).fitness
    with open(LOG, "a") as f:
        f.write(
            json.dumps(
                {
                    "task": "seq-detect evolved",
                    "serial": SERIAL,
                    "heldout_hw": hw,
                    "heldout_sim": sim,
                    "converged": r.converged,
                    "equal_model": e.outs == r.outputs["out"],
                }
            )
            + "\n"
        )
    if r.converged:
        assert e.outs == r.outputs["out"]
    assert hw >= 0.95
    assert health()
