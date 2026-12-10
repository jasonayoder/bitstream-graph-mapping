#!/usr/bin/env python3
"""Re-measure genomes of a VarMax run on a board (tone2, clockless): best genome n times + summary of the model.
    .venv312/bin/python tools/hw_varmax_remeasure.py <run dir> <serial> [n] [outfile suffix]"""

import json
import sys


def main():
    from bgm.backends import get_backend
    from bgm.config import load_config
    from bgm.modes import get_mode
    from bgm.recorder import hex_genome
    from bgm.tasks import get_task

    run, serial = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cfg = load_config(f"{run}/config.yaml")
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    t = get_task(cfg.task.name, **cfg.task.params)
    g = hex_genome(json.load(open(f"{run}/best.json"))["genome"])
    be = get_backend("tone", mode=m, serials=[serial], clocked=False, health_check=False, workers=1)
    out = []
    try:
        for i in range(n):
            (e,) = be.evaluate([g], t.stimulus("train", 1))
            out.append(e.info)
            print(f"rep {i}: var10k {e.info['variance']:.2f}  var250k {e.info['variance_raw']:.2f}  "
                  f"ADC1 {e.info['adc1_mv']:.1f} mV  fitness {e.info['variance'] / 4095:.4f}"
                  + (f"  temp {e.info['temp0_c']:.1f}->{e.info['temp1_c']:.1f} C" if "temp_c" in e.info else ""), flush=True)
    finally:
        be.close()
    ph = m.decode(g, clocked=False)
    cone = ph.reachable_from_outputs()
    print(f"output node {ph.outputs['out'][1]}, cone {len(cone)} nodes, comb loops {ph.combinational_loops()}")
    json.dump({"remeasure": out, "cone_nodes": len(cone)}, open(f"{run}/remeasure{sys.argv[4] if len(sys.argv) > 4 else ''}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
