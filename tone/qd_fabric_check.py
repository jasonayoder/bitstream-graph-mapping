#!/usr/bin/env python3
"""F1 (docs/18): DEAP + pyribs connector on the digital-task fabric with the Step() model (no hardware).

    .venv312/bin/python tone/qd_fabric_check.py
MAP-Elites on the delay line (d = 8). Descriptors: m1 = fraction of registered nodes (genome), m2 = output toggle
rate (behaviour). Objective = balanced accuracy. Checks: descriptors in [0, 1]; the reference delay line (seeded)
is stored with objective 1.0; every elite builds into a bitstream that passes S4; re-simulating the stored elites
reproduces their objective and measures exactly; checkpoint/resume with the real evaluator continues identically.
"""
import os
import pickle
import random
import sys
import tempfile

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
from tone_client import client_check_tone  # noqa: E402

D = 8
cfg = FB.config()
tmpl = pickle.load(open(os.path.join(FB.OUT_DIR, "template.pkl"), "rb"))["tmpl"]
NB = cfg.W * cfg.H * T2.BITS_PER_NODE
EPS = FB.delay_line_corpus(777, 4, 64)
BITS = [b for e in EPS for b in e]


def measures_of(genome, outs):
    nodes = T2.effective_nodes(cfg, list(genome))
    m1 = sum(n["reg"] for n in nodes.values()) / len(nodes)
    m2 = sum(1 for a, b in zip(outs, outs[1:]) if a != b) / (len(outs) - 1)
    return m1, m2


def evaluate(G):
    obj, meas = [], []
    for g in np.asarray(G):
        outs, _ = FB.simulate_stream(cfg, g.tolist(), BITS, settle_iters=8)
        obj.append(FB.score_delay(EPS, outs, D))
        meas.append(measures_of(g, outs))
    return np.array(obj), np.array(meas), None


def make_run(seed=1):
    ar = Q.make_grid_archive(NB, [6, 6], [(0, 1), (0, 1)], seed=seed)
    rnd = random.Random(seed)
    init = np.array([FB.delay_reference(cfg, D), FB.constant_genome(cfg, 0)] +
                    [T2.random_genome(cfg, rnd) for _ in range(6)], dtype=np.int8)
    em = Q.DeapBitEmitter(ar, batch_size=8, flips=4.0, cxpb=0.3, initial_genomes=init, seed=seed + 1)
    return Q.QDRun(ar, [em], evaluate)


def main():
    ok = True
    run = make_run().iterate(6)
    s = run.stats()
    print("after 6 iterations:", s)
    d = run.archive.data()
    inrange = bool(((d["measures"] >= 0) & (d["measures"] <= 1)).all())
    print(f"- descriptors in [0, 1]: {inrange}")
    ok &= inrange
    best = float(d["objective"].max())
    ref = np.array(FB.delay_reference(cfg, D), dtype=np.int8)
    ref_stored = any(np.array_equal(sol, ref) for sol in d["solution"])
    print(f"- best objective {best:.4f} (reference delay line stored: {ref_stored})")
    ok &= best == 1.0 and ref_stored
    # re-simulate every elite: objective and measures must reproduce exactly
    o2, m2, _ = evaluate(d["solution"])
    rep = bool(np.allclose(o2, d["objective"]) and np.allclose(m2, d["measures"]))
    print(f"- {len(o2)} elites re-simulated, objective/measures reproduce: {rep}")
    ok &= rep
    # every elite builds into a bitstream that passes the client verifier (S4)
    bad = 0
    with tempfile.TemporaryDirectory() as td:
        for i, sol in enumerate(d["solution"]):
            ic, _ = T2.apply_genome(tmpl, cfg, sol.tolist(), clocked=True)
            p = T2.write_bin(ic, os.path.join(td, f"e{i}"))
            bad += not client_check_tone(p)[0]
    print(f"- elites built + S4 verified: {len(d['solution']) - bad}/{len(d['solution'])}")
    ok &= bad == 0
    # checkpoint/resume with the real evaluator
    full = make_run().iterate(8)
    part = make_run().iterate(5)
    with tempfile.TemporaryDirectory() as td:
        part.save(os.path.join(td, "ck.pkl"))
        resumed = Q.QDRun.load(os.path.join(td, "ck.pkl"), evaluate).iterate(3)
    da, db = full.archive.data(), resumed.archive.data()
    oa, ob = np.argsort(da["index"]), np.argsort(db["index"])
    same = (np.array_equal(da["index"][oa], db["index"][ob]) and np.array_equal(da["solution"][oa], db["solution"][ob])
            and np.allclose(da["objective"][oa], db["objective"][ob]))
    print(f"- checkpoint/resume identical to an uninterrupted run: {same}")
    ok &= same
    print("F1:", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
