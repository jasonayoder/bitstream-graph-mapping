#!/usr/bin/env python3
"""VarMax smoke test (`timed-analog-measurement` state): input-free, clockless designs on an analog-wired board; each
evaluated twice. Prints variance (mean |delta| of ADC1 at 10 kS/s and raw 250 kS/s, counts) and ADC1 mean.
    python tools/hardware_checks/hw_varmax_smoke.py <serial>"""

import random
import sys


def main():
    from bgm.backends import get_backend
    from bgm.modes import get_mode
    from bgm.modes.twoin import BUF
    from bgm.tasks import get_task

    serial = sys.argv[1]
    m = get_mode("twoin", preset="fabric8", inputs="news_own_zero", output="pin_gene", no_input=True)
    t = get_task("varmax")
    far = [1, 0, 0, 0, 1, 0, 0, 0]  # pin gene: output at (7, 7)
    nodes = {(u, v): {"A": m.code("0"), "B": m.code("0"), "f": 0, "reg": 0} for u in range(8) for v in range(8)}
    osc = dict(nodes)
    osc[(7, 7)] = {"A": m.code("own"), "B": m.code("own"), "f": 0b0101, "reg": 0}  # inverter on its own output
    designs = [("const 0", m.constant_genome(0)[:-8] + far), ("const 1", m.constant_genome(1)[:-8] + far),
               ("ring oscillator (own inverter) at output", m.encode_nodes(osc, far))]
    rnd = random.Random(5)
    designs += [(f"random {i}", m.random_genome(rnd)) for i in range(5)]
    be = get_backend("timed-analog-measurement", mode=m, serials=[serial], clocked=False, health_check=False, workers=1)
    try:
        for rep in range(2):
            evs = be.evaluate([g for _, g in designs], t.stimulus("train", 1))
            for (n, _), e in zip(designs, evs):
                print(f"rep {rep}  {n:42s} var10k {e.info['variance']:8.2f}  var250k {e.info['variance_raw']:8.2f}  "
                      f"ADC1 {e.info['adc1_mv']:7.1f} mV  fitness {t.score_evaluation(None, e).fitness:.4f}")
    finally:
        be.close()
    del BUF


if __name__ == "__main__":
    main()
