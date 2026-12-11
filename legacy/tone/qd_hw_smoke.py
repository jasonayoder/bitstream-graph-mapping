#!/usr/bin/env python3
"""H1 (docs/18): hardware smoke test of the DEAP + pyribs connector on the digital-task fabric.

    ICEFARM_SERIAL=<board> .venv312/bin/python tone/qd_hw_smoke.py [iterations] [batch]
MAP-Elites on the delay line (d = 8) through ask/tell batches on one board (`stream` state, 1 MHz, zero start):
build -> S4 verify (pool) -> evaluate -> balanced accuracy + descriptors (fraction of registered nodes, output toggle
rate). Checks: no anomalies, archive fills, the seeded reference stores objective 1.0, checkpoint written every
iteration, and every elite's hardware output equals the Step() model bit for bit.
"""
import atexit
import concurrent.futures as cf
import json
import logging
import os
import pickle
import random
import signal
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import fabric as FB                        # noqa: E402
FB.use_out_dir()
import twoin as T2                         # noqa: E402
import qd_connector as Q                   # noqa: E402
import stream_client as SC                 # noqa: E402
from tone_client import client_check_tone  # noqa: E402

D = 8
ITER = int(sys.argv[1]) if len(sys.argv) > 1 else 10
BATCH = int(sys.argv[2]) if len(sys.argv) > 2 else 20
SERIAL = os.environ["ICEFARM_SERIAL"]
OUT = os.path.join(ROOT, "build", "qd_smoke")
os.makedirs(OUT, exist_ok=True)
cfg = FB.config()
tmpl = pickle.load(open(os.path.join(FB.OUT_DIR, "template.pkl"), "rb"))["tmpl"]
NB = cfg.W * cfg.H * T2.BITS_PER_NODE
EPS = FB.delay_line_corpus(2026120202, 16, 128)
BITS = [b for e in EPS for b in e]
HDR = SC.header(BITS, 1000000)
LOG = open(os.path.join(OUT, "smoke.jsonl"), "a")
OUTS = {}                                   # genome bytes -> hardware output bits (for the final model comparison)

signal.signal(signal.SIGALRM, lambda *x: (_ for _ in ()).throw(TimeoutError("smoke cap")))
signal.alarm(3600)
lg = logging.getLogger("qdh"); lg.setLevel(logging.WARNING); lg.addHandler(logging.StreamHandler(sys.stdout))
client = SC.StreamClient("http://localhost:8080", f"bitstream-mapping-claude-qdh-{os.getpid()}", lg)
atexit.register(client.stop)
signal.signal(signal.SIGTERM, lambda *x: sys.exit(143))
got = None
for _ in range(20):
    got = client.reserveSpecific([SERIAL])
    if got and list(got) == [SERIAL]:
        break
    time.sleep(10)
assert got and list(got) == [SERIAL], got
pool = cf.ProcessPoolExecutor(3)


def measures_of(genome, outs):
    nodes = T2.effective_nodes(cfg, list(genome))
    m1 = sum(n["reg"] for n in nodes.values()) / len(nodes)
    m2 = sum(1 for a, b in zip(outs, outs[1:]) if a != b) / (len(outs) - 1)
    return m1, m2


def evaluate(G):
    G = np.asarray(G)
    ext = client.extend([SERIAL])
    if not ext or SERIAL not in ext:
        raise RuntimeError(f"reservation extension failed {ext!r}")
    with tempfile.TemporaryDirectory(dir=OUT) as td:
        paths = []
        for i, g in enumerate(G):
            ic, _ = T2.apply_genome(tmpl, cfg, g.tolist(), clocked=True)
            paths.append(T2.write_bin(ic, os.path.join(td, f"c{i:03d}")))
        ver = list(pool.map(client_check_tone, paths))
        if not all(v[0] for v in ver):
            raise RuntimeError(f"S4 refused: {[v for v in ver if not v[0]][:1]}")
        res = {}
        for r in client.evaluate([(p, HDR) for p in paths], verify=False, result_timeout=120):
            res[r.evaluation.filepath] = r.value
        obj, meas = [], []
        for g, p in zip(G, paths):
            v = res.get(p)
            if not isinstance(v, dict) or v.get("status") != "ok" or v.get("n") != len(BITS):
                raise RuntimeError(f"bad result: {str(v)[:200]}")
            outs = SC.decode(v["out"], len(BITS))
            OUTS[g.tobytes()] = outs
            obj.append(FB.score_delay(EPS, outs, D))
            meas.append(measures_of(g, outs))
    return np.array(obj), np.array(meas), None


def main():
    rnd = random.Random(5)
    ar = Q.make_grid_archive(NB, [8, 8], [(0, 1), (0, 1)], seed=5)
    init = np.array([FB.delay_reference(cfg, D), FB.constant_genome(cfg, 0), FB.constant_genome(cfg, 1)] +
                    [T2.random_genome(cfg, rnd) for _ in range(BATCH - 3)], dtype=np.int8)
    em = Q.DeapBitEmitter(ar, batch_size=BATCH, flips=4.0, cxpb=0.3, initial_genomes=init, seed=6)
    run = Q.QDRun(ar, [em], evaluate)
    t0 = time.time()
    for it in range(ITER):
        try:
            run.iterate(1)
        except Exception as e:
            print(f"ANOMALY at iteration {it}: {e!r}")
            return False
        run.save(os.path.join(OUT, "checkpoint.pkl"))
        s = run.stats()
        LOG.write(json.dumps({"time": time.time(), **s}) + "\n")
        print(f"iter {it:2d}: elites {s['elites']:3d} coverage {s['coverage']:.3f} qd {s['qd_score']:.2f} "
              f"best {s['obj_max']:.4f} | {time.time() - t0:.0f} s", flush=True)
    d = run.archive.data()
    ref = np.array(FB.delay_reference(cfg, D), dtype=np.int8)
    ref_ok = any(np.array_equal(x, ref) and o == 1.0 for x, o in zip(d["solution"], d["objective"]))
    agree = []
    for sol in d["solution"]:
        model, _ = FB.simulate_stream(cfg, sol.tolist(), BITS, settle_iters=50)
        agree.append(model == OUTS[sol.tobytes()])
    ok = run.evaluations == ITER * BATCH and len(run.archive) > 3 and ref_ok
    print(f"\n{run.evaluations} evaluations, {len(run.archive)} elites; reference stored with 1.0: {ref_ok}; "
          f"elites hardware == model bit for bit: {sum(agree)}/{len(agree)}")
    print("H1:", "PASS" if ok and all(agree) else "CHECK")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
