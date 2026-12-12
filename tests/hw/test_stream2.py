"""M7 hardware stage H6 (marker hw): stream2 firmware on a free board, after the image bmc/icefarm:v2-tone5-stream2 is
applied (patches/icefarm_stream2/APPLY.md). The multi-output probe must give pin 27 = x(t), pin 18 = NOT x(t),
pin 9 = x(t), pin 19 = x(t - 1) bit for bit, and temp_c must be plausible.

    BGM_HW_SERIAL=<serial> .venv312/bin/python -m pytest -m hw tests/hw/test_stream2.py -x
"""

from __future__ import annotations

import os
import random
import subprocess
import tempfile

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


def test_h6_stream2_probe():
    from bgm.backends.icefarm import _make_client, stream_decode, stream_header
    from bgm.chip.interlock import output_cells, verify_file
    from bgm.phenotype.pack import write_bin
    from bgm.phenotype.probe import PROBE_OUTPUTS, build_probe, expected

    assert health()
    ic, _ = build_probe()
    pins = list(PROBE_OUTPUTS)
    with tempfile.TemporaryDirectory() as td:
        b = write_bin(ic, os.path.join(td, "probe"))
        assert verify_file(b, outputs=output_cells(pins)) == (True, "ok")  # S3 + S4 for exactly these outputs
        rnd = random.Random(7)
        x = [rnd.randint(0, 1) for _ in range(512)]
        import logging

        cl = _make_client("stream", "http://localhost:8080", f"bgm-h6-{os.getpid()}", logging.getLogger("h6"))
        try:
            assert sorted(cl.reserve_serials([SERIAL])) == [SERIAL]
            (r,) = list(
                cl.evaluateEvaluations([cl.make_eval(SERIAL, b, stream_header(x, 1_000_000, pins))], result_timeout=120)
            )
        finally:
            cl.stop()
    v = r.value
    assert v["status"] == "ok" and v["n"] == len(x) and 10.0 < float(v["temp_c"]) < 80.0
    exp = expected(x)
    for p in pins:
        assert stream_decode(str(v[f"o{p}"]), len(x)) == exp[p], p
    assert health()
