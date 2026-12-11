#!/usr/bin/env python3
"""Re-measure every elite of an oscillation MAP-Elites run with the held-out stimulus (10 x 500 ms) and check that the archive
is not filled with lucky readings (winner's curse, mode switching of the oscillator). No AI agent.
  .venv312/bin/python tools/validate_archive.py <run dir> <serial> --out <validated.json> [--reps 1] [--max 300]
For every elite: new mean frequency, new consistency, alive?, did it move to another cell? Writes the JSON used by
plot_qd_archive.py --validated and prints a summary. The board is reserved through iCEFARM (do not run it while the
evolution on the same board is running); health check at the end."""
import argparse
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("serial")
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--max", type=int, default=400)
    a = ap.parse_args()
    from plot_qd_archive import load_elites

    from bgm.backends import get_backend
    from bgm.config import load_config
    from bgm.modes import get_mode
    from bgm.tasks import get_task

    assert subprocess.run([os.path.join(ROOT, "tools", "hw_guard.sh")], capture_output=True).returncode == 0, "hw_guard"
    cfg = load_config(os.path.join(a.run, "config.yaml"))
    m = get_mode(cfg.mode.name, **cfg.mode.params)
    task = get_task(cfg.task.name, **cfg.task.params)
    alg, el = load_elites(a.run)
    nf, nc = alg.dims
    (flo, fhi), (clo, chi) = alg.measure_ranges
    cell = lambda lf, cone: (min(nf - 1, int((lf - flo) / (fhi - flo) * nf)), min(nc - 1, int((cone - clo) / (chi - clo) * nc)))
    el = sorted(el, key=lambda e: -e["objective"])[: a.max]
    stim = task.stimulus("heldout", cfg.seed)
    part = a.out + ".partial.jsonl"  # one line per validated elite, written as it goes: a crash loses nothing (rerun resumes)
    out = [json.loads(x) for x in open(part)] if os.path.exists(part) else []
    done = len(out)
    if done:
        print(f"resuming after {done} validated elites", flush=True)
    be = get_backend("tone", mode=m, serials=[a.serial], clocked=False, health_check=False, workers=1)
    try:
        for k in range(done, len(el), 16):
            chunk = el[k : k + 16]
            print(f"  chunk {k}-{k + len(chunk) - 1} (elite ranks by training objective) ...", flush=True)  # names the chunk if the board fails
            for _ in range(a.reps):
                evs = be.evaluate([e["genome"] for e in chunk], stim)
                for e, ev in zip(chunk, evs):
                    sc = task.heldout_evaluation(stim, ev)
                    mt = sc.metrics
                    cone = e["measures"][1]
                    lf = math.log10(mt["f_mean_hz"]) if mt["f_mean_hz"] > 0 else flo
                    old = cell(*e["measures"])
                    new = cell(lf, cone)
                    rec = {"cell": list(old), "consistency": sc.fitness, "alive": bool(mt["alive"]), "moved": new != old,
                                "objective_train": e["objective"], "f_old_hz": 10 ** e["measures"][0], "f_new_hz": mt["f_mean_hz"],
                           "spread": mt["spread"], "rank": k + chunk.index(e)}
                    out.append(rec)
                    with open(part, "a") as fp:
                        fp.write(json.dumps(rec) + "\n")
            print(f"  {min(k + 16, len(el))}/{len(el)}", flush=True)
    finally:
        be.close()
    json.dump({"elites": out}, open(a.out, "w"), indent=1)
    alive = [o for o in out if o["alive"]]
    import numpy as np

    tr = np.array([o["objective_train"] for o in alive]); va = np.array([o["consistency"] for o in alive])
    print(f"validated {len(out)} elites: alive {len(alive)}, moved cell {sum(o['moved'] for o in out)}, "
          f"median consistency train {np.median(tr):.3f} -> held-out {np.median(va):.3f} (mean change {np.mean(va - tr):+.3f})")
    hc = subprocess.run([os.path.join(ROOT, "firmware", "health_check_serial.sh"), a.serial], capture_output=True, text=True)
    print("health after:", "1/1 evaluations passed" in hc.stdout)


if __name__ == "__main__":
    main()
