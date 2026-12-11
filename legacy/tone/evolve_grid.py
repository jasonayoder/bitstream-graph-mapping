#!/usr/bin/env python3
"""
GRID-GENERIC copy of tone/evolve.py (adds --grid thompson|twoin). evolve.py is frozen while runs r2c/r2n
use it; merge this back into evolve.py when those runs are restarted (docs/15).

Stage 7 evolution (docs/07): Thompson-cell mode, DEAP, Thompson's GA, clocked + clockless populations
evolved in parallel (alternating generations on one board), time-boxed, checkpointed, stop on anomaly.

    ICEFARM_SERIAL=C47D0549D1C3DCA2 .venv312/bin/python tone/evolve.py --run r1 --until 06:15
    ... --resume   (continue from build/evolve/<run>/checkpoint.pkl)
GA (Thompson 1996, docs/09): population 50, 1 elite, linear rank selection (best = 2x median, worst = 0),
one-point crossover p=0.7, bit-flip mutation with an expected 2.7 flips per genome.
Every generation: one test sequence (policy C, per-generation seed) shared by all individuals; every
individual including the elite is measured fresh. Fitness = Thompson eqn. 1 (fitness.fitness_thompson).
Safety: every bitstream passes the client verifier (S4, run in a process pool) before anything is sent;
the firmware interlock (S3) checks again on the board.
Logs: build/evolve/<run>/gens.jsonl (per generation: all genomes as hex, fitness, segments, seed, sequence),
best/<mode>_g<gen>.bin, checkpoint.pkl, run.log.
"""
import argparse
import atexit
import concurrent.futures as cf
import datetime as dt
import json
import logging
import os
import pickle
import random
import shutil
import signal
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from deap import base, creator, tools   # noqa: E402
import thompson as T                     # noqa: E402
import twoin as T2                       # noqa: E402
import fitness as F                      # noqa: E402
import sequence as SQ                    # noqa: E402
from tone_client import ToneClient, client_check_tone   # noqa: E402

FA, FB = 1000, 10000
MODES = [("clocked", 1), ("clockless", 0)]

creator.create("FitnessMax", base.Fitness, weights=(1.0,))
creator.create("Individual", list, fitness=creator.FitnessMax)


def log(msg):
    line = f"{dt.datetime.now().strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOGF, "a") as f:
        f.write(line + "\n")


def to_hex(bits):
    return "%0*x" % ((len(bits) + 3) // 4, int("".join(map(str, bits)), 2))


def rank_select(pop, k, rnd):
    """Linear ranking: expected copies 2 for the best, 1 for the median, 0 for the worst."""
    ranked = sorted(pop, key=lambda i: i.fitness.values[0], reverse=True)
    n = len(ranked)
    w = [2.0 - 2.0 * r / (n - 1) for r in range(n)]
    return [ranked[_pick(w, rnd)] for _ in range(k)]


def _pick(w, rnd):
    x = rnd.random() * sum(w)
    for i, wi in enumerate(w):
        x -= wi
        if x <= 0:
            return i
    return len(w) - 1


def next_generation(pop, tb, rnd, cxpb=0.7):
    elite = tb.clone(max(pop, key=lambda i: i.fitness.values[0]))
    off = [tb.clone(i) for i in rank_select(pop, len(pop) - 1, rnd)]
    for a, b in zip(off[::2], off[1::2]):
        if rnd.random() < cxpb:
            tb.mate(a, b)
    for m in off:
        tb.mutate(m)
        del m.fitness.values
    del elite.fitness.values
    return [elite] + off


def verify_all(paths, workers=3):
    with cf.ProcessPoolExecutor(workers) as ex:
        return list(ex.map(client_check_tone, paths))


def main():
    global LOGF
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--until", required=True, help="HH:MM local deadline (no generation starts after it would end)")
    ap.add_argument("--pop", type=int, default=50)
    ap.add_argument("--seed", type=int, default=20261129)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-gens", type=int, default=10**9, help="per mode (pilot runs)")
    ap.add_argument("--grid", default="thompson", choices=["thompson", "twoin"])
    ap.add_argument("--modes", default="both", choices=["both", "clocked", "clockless"],
                    help="evolve both populations alternately, or only one (one board per mode)")
    ap.add_argument("--workers", type=int, default=3, help="verifier processes")
    ap.add_argument("--calibrated", action="store_true",
                    help="select on Thompson-calibrated fitness (k1/k2 from tone/calibration.json, per clock mode); "
                         "raw fitness is logged as well")
    a = ap.parse_args()
    run_dir = os.path.join(ROOT, "build", "evolve", a.run)
    os.makedirs(os.path.join(run_dir, "best"), exist_ok=True)
    LOGF = os.path.join(run_dir, "run.log")
    now = dt.datetime.now()
    hh, mm = map(int, a.until.split(":"))
    deadline = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if deadline <= now:
        deadline += dt.timedelta(days=1)
    serial = os.environ["ICEFARM_SERIAL"]

    M = T if a.grid == "thompson" else T2
    d = pickle.load(open(os.path.join(M.OUT_DIR, "template.pkl"), "rb"))
    cfg, tmpl = M.Config(), d["tmpl"]
    nbits = cfg.W * cfg.H * M.GENOME_BITS
    tb = base.Toolbox()
    tb.register("mate", tools.cxOnePoint)
    tb.register("mutate", tools.mutFlipBit, indpb=2.7 / nbits)
    ck = os.path.join(run_dir, "checkpoint.pkl")
    if a.resume:
        st = pickle.load(open(ck, "rb"))
        random.setstate(st["rng"])
        log(f"resume run {a.run}: gens {st['gen']}")
    else:
        assert not os.path.exists(ck), "checkpoint exists; use --resume or a new --run"
        random.seed(a.seed)
        st = {"gen": {m: 0 for m, _ in MODES}, "pop": {}, "base_seed": a.seed, "best": {m: [] for m, _ in MODES},
              "config": {"cfg": cfg.__dict__, "pop": a.pop, "cxpb": 0.7, "flips": 2.7, "nbits": nbits,
                         "fa": FA, "fb": FB, "policy": "C", "fitness": "thompson", "serial": serial,
                         "grid": a.grid}}
        for m, _ in MODES:
            st["pop"][m] = [creator.Individual(random.randint(0, 1) for _ in range(nbits)) for _ in range(a.pop)]
        log(f"new run {a.run}: pop {a.pop}, {nbits} bits, deadline {deadline}")
    rnd = random
    kcal = {1: (1.0, 1.0), 0: (1.0, 1.0)}
    if a.calibrated:
        cpath = os.path.join(HERE, f"calibration_{serial}.json" if a.grid == "thompson"
                             else f"calibration_{serial}_{a.grid}.json")
        if not os.path.exists(cpath):
            raise SystemExit(f"no calibration for board {serial} ({cpath}); run tone/calibrate_wire.py on it")
        cj = json.load(open(cpath))
        kcal = {1: (cj["clk1"]["k1"], cj["clk1"]["k2"]), 0: (cj["clk0"]["k1"], cj["clk0"]["k2"])}
        log(f"calibrated fitness: {kcal} (calibration.json {cj['date']})")
    st.setdefault("config", {})["calibrated"] = kcal if a.calibrated else None

    logger = logging.getLogger("evo"); logger.setLevel(logging.WARNING); logger.addHandler(logging.StreamHandler(sys.stdout))
    client = ToneClient("http://localhost:8080", f"bitstream-mapping-claude-evo-{os.getpid()}", logger)
    atexit.register(client.stop)
    # SIGTERM (e.g. a stopped task / timeout) -> normal exit so atexit ends the reservation
    signal.signal(signal.SIGTERM, lambda *x: sys.exit(143))
    got = None
    for attempt in range(20):       # the board needs a moment after a previous reservation ends
        got = client.reserveSpecific([serial])
        if got and list(got) == [serial]:
            break
        log(f"reservation attempt {attempt + 1} returned {got!r}; waiting 10 s")
        time.sleep(10)
    assert got and list(got) == [serial], f"could not reserve {serial}: {got!r}"
    log(f"reserved {got}")
    signal.signal(signal.SIGALRM, lambda *x: (_ for _ in ()).throw(TimeoutError("generation watchdog")))
    last_dur = 0
    mi = sum(st["gen"].values()) % 2
    while True:
        if a.modes != "both":
            mi = [m for m, _ in MODES].index(a.modes)
        mode, clk = MODES[mi]
        active = [m for m, _ in MODES] if a.modes == "both" else [a.modes]
        if all(st["gen"][m] >= a.max_gens for m in active):
            log("max generations reached"); break
        if st["gen"][mode] >= a.max_gens:
            mi = 1 - mi; continue
        if dt.datetime.now() + dt.timedelta(seconds=last_dur * 1.2) > deadline:
            log(f"deadline {deadline.strftime('%H:%M')} reached (last generation took {last_dur:.0f} s)"); break
        # iCEFARM reservations last 1 h: extend before every generation (stop if that fails)
        ext = client.extend([serial])
        if not ext or serial not in ext:
            log(f"ANOMALY: reservation extension failed ({ext!r}); stopping"); break
        g = st["gen"][mode]
        pop = st["pop"][mode]
        t0 = time.time()
        gseed = SQ.seed_for(st["base_seed"], 2 * g + mi)
        seq = SQ.policy_c(seed=gseed, fa=FA, fb=FB)
        header = SQ.header(seq, FA, FB, clk=clk, report="high")
        gdir = os.path.join(run_dir, f"{mode}_g{g:04d}")
        os.makedirs(gdir, exist_ok=True)
        paths = []
        for k, ind in enumerate(pop):
            ic, _ = M.apply_genome(tmpl, cfg, ind, clocked=bool(clk))
            p = M.write_bin(ic, os.path.join(gdir, f"i{k:02d}"))
            os.remove(os.path.join(gdir, f"i{k:02d}.asc"))
            paths.append(p)
        ver = verify_all(paths, a.workers)
        bad = [(p, v) for p, v in zip(paths, ver) if not v[0]]
        if bad:
            log(f"ANOMALY: client verifier refused {len(bad)} bitstream(s), e.g. {bad[0]}; stopping"); break
        signal.alarm(1800)
        try:
            res = {}
            items = [(p, header) for p in paths]
            for r in client.evaluate(items, verify=False, result_timeout=120):   # verified above (S4)
                res[r.evaluation.filepath] = r.value
        except Exception as e:
            signal.alarm(0)
            log(f"ANOMALY: evaluation error {e!r}; stopping"); break
        signal.alarm(0)
        fits, raws, segs_all, anomaly = [], [], [], None
        for p, ind in zip(paths, pop):
            v = res.get(p)
            if not isinstance(v, dict) or v.get("status") != "ok" or not v.get("segments"):
                anomaly = (p, v)
                break
            segs = v["segments"]
            raw = F.fitness_thompson(segs)
            fit = F.fitness_thompson(segs, *kcal[clk]) if a.calibrated else raw
            ind.fitness.values = (fit,)
            fits.append(fit)
            raws.append(raw)
            segs_all.append([[s["tone"], s["dur_us"], s["high_us"], s["edges"], s.get("high_ns")] for s in segs])
        if anomaly:
            log(f"ANOMALY: bad result {str(anomaly)[:300]}; stopping"); break
        bi = max(range(len(pop)), key=lambda i: fits[i])
        shutil.copy(paths[bi], os.path.join(run_dir, "best", f"{mode}_g{g:04d}.bin"))
        with open(os.path.join(run_dir, "gens.jsonl"), "a") as f:
            f.write(json.dumps({"time": time.time(), "mode": mode, "clk": clk, "gen": g, "seed": gseed,
                                "seq": "".join(t for t, _ in seq), "serial": serial,
                                "fitness": fits, "raw_fitness": raws, "calibrated": a.calibrated, "best": bi, "genomes": [to_hex(i) for i in pop],
                                "segments": segs_all}) + "\n")
        shutil.rmtree(gdir)
        st["best"][mode].append((g, fits[bi]))
        last_dur = time.time() - t0
        srt = sorted(fits, reverse=True)
        log(f"{mode:9s} gen {g:4d}: best {srt[0]:.4f} median {srt[len(srt) // 2]:.4f} "
            f"mean {sum(fits) / len(fits):.4f} | {last_dur:.0f} s")
        st["pop"][mode] = next_generation(pop, tb, rnd)
        st["gen"][mode] = g + 1
        st["rng"] = random.getstate()
        pickle.dump(st, open(ck + ".tmp", "wb"))
        os.replace(ck + ".tmp", ck)
        mi = 1 - mi
    log("run stopped; checkpoint saved")


if __name__ == "__main__":
    main()
