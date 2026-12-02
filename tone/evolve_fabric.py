#!/usr/bin/env python3
"""
Evolve a digital task on the fabric (docs/17 P5): delay line d = 8, DEAP GA, hardware (`stream`) or sim.

    ICEFARM_SERIAL=<board> .venv312/bin/python tone/evolve_fabric.py --run d8a --until 06:00
    .venv312/bin/python tone/evolve_fabric.py --run simtest --backend sim --until 23:59 --max-gens 3
Protocol (user's suite, decisions Q-b/c/d): Markov input (switch p = 0.25); training corpus = 16 episodes x 128
cycles from the run seed (fixed for the run); held-out = 64 x 128 from a fixed seed, scored for the best
individual every --validate-every generations and at the end. Episodes run back to back from zero start (state
after configuration); cycles t < d of every episode are unscored. Fitness = balanced accuracy at the output pin.
GA: population --pop (50), 1 elite, linear rank selection (best = 2x median), one-point crossover 0.7,
expected 2.7 bit flips per genome; every individual (incl. the elite) is re-evaluated each generation.
Safety: every bitstream passes S4 before sending (process pool); the firmware interlock checks again.
Solved = held-out balanced accuracy >= 0.95.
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
from deap import base, creator, tools      # noqa: E402
import fabric as FB                        # noqa: E402
FB.use_out_dir()
import twoin as T2                         # noqa: E402
import stream_client as SC                 # noqa: E402
from tone_client import client_check_tone  # noqa: E402
from evolve import rank_select, next_generation, to_hex   # noqa: E402  (same GA operators as the tone runs)

D_DELAY = 8
HELDOUT_SEED = 2026111503             # the user's suite's held-out seed for delay-line
TRAIN_OFFSET = 104723                 # training seed = run seed + 104723 (suite convention)

if not hasattr(creator, "FitnessMax"):
    creator.create("FitnessMax", base.Fitness, weights=(1.0,))
    creator.create("Individual", list, fitness=creator.FitnessMax)


def log(msg):
    line = f"{dt.datetime.now().strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOGF, "a") as f:
        f.write(line + "\n")


class SimBackend:
    def __init__(self, cfg, settle):
        self.cfg, self.settle = cfg, settle

    def run(self, genomes, paths, bits):
        return [FB.simulate_stream(self.cfg, g, bits, settle_iters=self.settle)[0] for g in genomes]


class HwBackend:
    def __init__(self, serial, hz):
        self.serial, self.hz = serial, hz
        lg = logging.getLogger("fevo"); lg.setLevel(logging.WARNING); lg.addHandler(logging.StreamHandler(sys.stdout))
        self.client = SC.StreamClient("http://localhost:8080", f"bitstream-mapping-claude-fevo-{os.getpid()}", lg)
        atexit.register(self.client.stop)
        got = None
        for attempt in range(20):
            got = self.client.reserveSpecific([serial])
            if got and list(got) == [serial]:
                break
            log(f"reservation attempt {attempt + 1} returned {got!r}; waiting 10 s")
            time.sleep(10)
        assert got and list(got) == [serial], got
        log(f"reserved {got}")

    def run(self, genomes, paths, bits):
        ext = self.client.extend([self.serial])                 # reservations last 1 h
        if not ext or self.serial not in ext:
            raise RuntimeError(f"reservation extension failed ({ext!r})")
        hdr = SC.header(bits, self.hz)
        items = [(p, hdr) for p in paths]
        res = {}
        for r in self.client.evaluate(items, verify=False, result_timeout=120):   # verified by the caller
            res[r.evaluation.filepath] = r.value
        outs = []
        for p in paths:
            v = res.get(p)
            if not isinstance(v, dict) or v.get("status") != "ok" or "out" not in v or v.get("n") != len(bits):
                raise RuntimeError(f"bad result for {os.path.basename(p)}: {str(v)[:200]}")
            outs.append(SC.decode(v["out"], len(bits)))
        return outs


def main():
    global LOGF
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--pop", type=int, default=50)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--backend", choices=["hw", "sim"], default="hw")
    ap.add_argument("--hz", type=int, default=1000000)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-gens", type=int, default=10**9)
    ap.add_argument("--validate-every", type=int, default=10)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--sim-settle", type=int, default=20, help="sim backend: settle iteration cap (loops)")
    a = ap.parse_args()
    rd = os.path.join(ROOT, "build", "evolve", a.run)
    os.makedirs(os.path.join(rd, "best"), exist_ok=True)
    LOGF = os.path.join(rd, "run.log")
    now = dt.datetime.now()
    hh, mm = map(int, a.until.split(":"))
    deadline = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if deadline <= now:
        deadline += dt.timedelta(days=1)
    d = pickle.load(open(os.path.join(FB.OUT_DIR, "template.pkl"), "rb"))
    cfg, tmpl = FB.config(), d["tmpl"]
    nbits = cfg.W * cfg.H * T2.BITS_PER_NODE
    tb = base.Toolbox()
    tb.register("mate", tools.cxOnePoint)
    tb.register("mutate", tools.mutFlipBit, indpb=2.7 / nbits)
    ck = os.path.join(rd, "checkpoint.pkl")
    if a.resume:
        st = pickle.load(open(ck, "rb"))
        random.setstate(st["rng"])
        log(f"resume run {a.run} at gen {st['gen']}")
    else:
        assert not os.path.exists(ck), "checkpoint exists; use --resume or a new --run"
        random.seed(a.seed)
        st = {"gen": 0, "pop": [creator.Individual(random.randint(0, 1) for _ in range(nbits)) for _ in range(a.pop)],
              "seed": a.seed, "best_ever": (0.0, None), "validations": [],
              "config": {"task": "delay-line", "d": D_DELAY, "pop": a.pop, "nbits": nbits, "backend": a.backend,
                         "hz": a.hz, "grid": "8x8 fabric (docs/17)", "start": "zero, episodes back to back"}}
        log(f"new run {a.run}: delay line d={D_DELAY}, pop {a.pop}, {nbits} bits, backend {a.backend}, deadline {deadline}")
    train = FB.delay_line_corpus(st["seed"] + TRAIN_OFFSET, 16, 128)
    held = FB.delay_line_corpus(HELDOUT_SEED, 64, 128)
    tbits = [b for e in train for b in e]
    hbits = [b for e in held for b in e]
    backend = SimBackend(cfg, a.sim_settle) if a.backend == "sim" else HwBackend(os.environ["ICEFARM_SERIAL"], a.hz)
    signal.signal(signal.SIGTERM, lambda *x: sys.exit(143))
    signal.signal(signal.SIGALRM, lambda *x: (_ for _ in ()).throw(TimeoutError("generation watchdog")))
    last = 0
    ex = cf.ProcessPoolExecutor(a.workers)

    def build(genomes, tag):
        gdir = os.path.join(rd, tag)
        os.makedirs(gdir, exist_ok=True)
        paths = []
        for k, g in enumerate(genomes):
            ic, _ = T2.apply_genome(tmpl, cfg, g, clocked=True)
            p = T2.write_bin(ic, os.path.join(gdir, f"i{k:02d}"))
            os.remove(os.path.join(gdir, f"i{k:02d}.asc"))
            paths.append(p)
        if a.backend == "hw":
            bad = [(p, v) for p, v in zip(paths, ex.map(client_check_tone, paths)) if not v[0]]
            if bad:
                raise RuntimeError(f"client verifier refused {bad[0]}")
        return gdir, paths

    while st["gen"] < a.max_gens:
        if dt.datetime.now() + dt.timedelta(seconds=last * 1.2) > deadline:
            log(f"deadline reached (last generation {last:.0f} s)"); break
        t0 = time.time()
        g = st["gen"]
        pop = st["pop"]
        signal.alarm(1800)
        try:
            gdir, paths = build(pop, f"g{g:05d}")
            outs = backend.run(pop, paths, tbits)
        except Exception as e:
            signal.alarm(0)
            log(f"ANOMALY: {e!r}; stopping"); break
        signal.alarm(0)
        fits = [FB.score_delay(train, o, D_DELAY) for o in outs]
        for ind, f in zip(pop, fits):
            ind.fitness.values = (f,)
        bi = max(range(len(pop)), key=lambda i: fits[i])
        shutil.copy(paths[bi], os.path.join(rd, "best", f"g{g:05d}.bin"))
        shutil.rmtree(gdir)
        rec = {"time": time.time(), "gen": g, "fitness": fits, "best": bi, "genomes": [to_hex(i) for i in pop]}
        if g % a.validate_every == 0 or fits[bi] >= 0.95:
            try:
                vdir, vp = build([pop[bi]], f"v{g:05d}")
                vout = backend.run([pop[bi]], vp, hbits)[0]
                shutil.rmtree(vdir)
                hba = FB.score_delay(held, vout, D_DELAY)
                rec["heldout_best"] = hba
                st["validations"].append((g, fits[bi], hba))
            except Exception as e:
                log(f"ANOMALY in validation: {e!r}; stopping"); break
        with open(os.path.join(rd, "gens.jsonl"), "a") as f:
            f.write(json.dumps(rec) + "\n")
        if fits[bi] > st["best_ever"][0]:
            st["best_ever"] = (fits[bi], to_hex(pop[bi]))
        last = time.time() - t0
        srt = sorted(fits, reverse=True)
        log(f"gen {g:5d}: best {srt[0]:.4f} median {srt[len(srt) // 2]:.4f} mean {sum(fits) / len(fits):.4f}"
            + (f" | held-out best {rec['heldout_best']:.4f}" if "heldout_best" in rec else "") + f" | {last:.0f} s")
        if rec.get("heldout_best", 0) >= 0.95:
            log(f"SOLVED: held-out balanced accuracy {rec['heldout_best']:.4f} at gen {g}")
        st["pop"] = next_generation(pop, tb, random)
        st["gen"] = g + 1
        st["rng"] = random.getstate()
        pickle.dump(st, open(ck + ".tmp", "wb"))
        os.replace(ck + ".tmp", ck)
    ex.shutdown()
    log("run stopped; checkpoint saved")


if __name__ == "__main__":
    main()
