#!/usr/bin/env python3
"""
DEAP + pyribs connector (docs/18): quality-diversity on bit-string genomes.

pyribs (archives, scheduler, ask/tell) provides the QD machinery; DEAP provides the bit-string variation
operators, which pyribs does not ship. The evaluation (bitstreams on iCEFARM boards, or a model) stays outside:
`QDRun` calls a user evaluator on batches.

    archive = make_grid_archive(n_bits, dims=[10, 10], ranges=[(0, 1), (0, 1)], seed=1)
    em = DeapBitEmitter(archive, batch_size=32, flips=2.0, cxpb=0.5, seed=2)
    run = QDRun(archive, [em], evaluate)          # evaluate(genomes) -> (objective, measures, fields)
    run.iterate(100)
    run.save("ckpt.pkl"); run = QDRun.load("ckpt.pkl", evaluate)
Pinned: ribs==0.12.2 (pyribs' API changed across 0.x).
"""
import pickle
import random

import numpy as np
from deap import tools
from ribs.archives import GridArchive
from ribs.emitters import EmitterBase
from ribs.schedulers import Scheduler

GENOME_DTYPE = np.int8
CROSSOVERS = {"one_point": tools.cxOnePoint, "two_point": tools.cxTwoPoint, "uniform": tools.cxUniform}


def make_grid_archive(n_bits, dims, ranges, seed=None, extra_fields=None, learning_rate=None, threshold_min=None):
    """GridArchive storing int8 0/1 genomes (objective/measures float64)."""
    kw = {}
    if learning_rate is not None:
        kw["learning_rate"] = learning_rate
    if threshold_min is not None:
        kw["threshold_min"] = threshold_min
    return GridArchive(solution_dim=n_bits, dims=dims, ranges=ranges, solution_dtype=GENOME_DTYPE,
                       objective_dtype=np.float64, measures_dtype=np.float64, seed=seed,
                       extra_fields=extra_fields, **kw)


class _PrivateRandom:
    """Runs code with Python's global `random` set to a private state (DEAP operators use the global module)."""

    def __init__(self, seed):
        r = random.Random(seed)
        self.state = r.getstate()

    def __enter__(self):
        self._outer = random.getstate()
        random.setstate(self.state)
        return random

    def __exit__(self, *exc):
        self.state = random.getstate()
        random.setstate(self._outer)
        return False


class DeapBitEmitter(EmitterBase):
    """Emitter for 0/1 genomes: parents from the archive, DEAP crossover (prob. `cxpb`) + DEAP bit-flip mutation
    with an expected `flips` flipped bits per genome. Empty archive: `initial_genomes` (if given) else random."""

    def __init__(self, archive, *, batch_size=32, flips=2.0, cxpb=0.5, crossover="one_point", uniform_p=0.5,
                 initial_genomes=None, seed=None):
        n = archive.solution_dim
        super().__init__(archive, solution_dim=n, bounds=None,
                         lower_bounds=np.zeros(n, dtype=GENOME_DTYPE), upper_bounds=np.ones(n, dtype=GENOME_DTYPE))
        if crossover not in CROSSOVERS:
            raise ValueError(f"crossover must be one of {sorted(CROSSOVERS)}")
        if not 0.0 <= cxpb <= 1.0 or flips < 0 or flips > n or batch_size < 1:
            raise ValueError("invalid cxpb / flips / batch_size")
        self._n, self._batch_size, self._flips, self._cxpb = n, batch_size, float(flips), float(cxpb)
        self._crossover, self._uniform_p = crossover, uniform_p
        self._rand = _PrivateRandom(seed)
        self._initial = None
        if initial_genomes is not None:
            g = np.asarray(initial_genomes, dtype=GENOME_DTYPE)
            if g.ndim != 2 or g.shape[1] != n or not np.isin(g, (0, 1)).all():
                raise ValueError("initial_genomes must be (k, n_bits) of 0/1")
            self._initial = g
        self.stats = {"asked": 0, "told": 0, "new": 0, "improve": 0}

    @property
    def batch_size(self):
        return self._batch_size

    def _cross(self, a, b, R):
        if self._crossover == "uniform":
            return tools.cxUniform(a, b, self._uniform_p)
        return CROSSOVERS[self._crossover](a, b)

    def ask(self):
        with self._rand as R:
            if self.archive.empty:
                if self._initial is not None:
                    out = self._initial.copy()
                else:
                    out = np.array([[R.randint(0, 1) for _ in range(self._n)] for _ in range(self._batch_size)],
                                   dtype=GENOME_DTYPE)
                self.stats["asked"] += len(out)
                return out
            # parent indices are drawn from the archive's generator (seeded by the archive)
            par = self.archive.sample_elites(2 * self._batch_size)["solution"]
            out = np.empty((self._batch_size, self._n), dtype=GENOME_DTYPE)
            indpb = self._flips / self._n
            for i in range(self._batch_size):
                a = par[2 * i].astype(int).tolist()            # copies: archive data are never modified
                if R.random() < self._cxpb:
                    b = par[2 * i + 1].astype(int).tolist()
                    a, _ = self._cross(a, b, R)
                (a,) = tools.mutFlipBit(a, indpb)
                out[i] = a
        self.stats["asked"] += self._batch_size
        return out

    def tell(self, solution, objective, measures, add_info, **fields):
        st = np.asarray(add_info["status"])
        self.stats["told"] += len(st)
        self.stats["new"] += int((st == 2).sum())
        self.stats["improve"] += int((st == 1).sum())


class QDRun:
    """ask/tell loop. evaluate(genomes: (b, n) int8) -> (objective (b,), measures (b, m), fields dict or None).
    repeats > 1: every genome is evaluated `repeats` times and the objective/measures/fields averaged (noise)."""

    def __init__(self, archive, emitters, evaluate, repeats=1, add_mode="batch"):
        self.scheduler = Scheduler(archive, emitters, add_mode=add_mode)
        self.evaluate = evaluate
        self.repeats = int(repeats)
        self.iterations = 0
        self.evaluations = 0

    @property
    def archive(self):
        return self.scheduler.archive

    def _eval(self, genomes):
        objs, meas, fields = [], [], []
        for _ in range(self.repeats):
            o, m, f = self.evaluate(genomes)
            objs.append(np.asarray(o, dtype=float))
            meas.append(np.asarray(m, dtype=float))
            fields.append(f or {})
        self.evaluations += len(genomes) * self.repeats
        f0 = {k: np.mean([f[k] for f in fields], axis=0) for k in fields[0]}
        return np.mean(objs, axis=0), np.mean(meas, axis=0), f0

    def iterate(self, n=1, callback=None):
        for _ in range(n):
            genomes = self.scheduler.ask()
            obj, meas, fields = self._eval(genomes)
            self.scheduler.tell(obj, meas, **fields)
            self.iterations += 1
            if callback:
                callback(self)
        return self

    def stats(self):
        s = self.archive.stats
        return {"iterations": self.iterations, "evaluations": self.evaluations, "elites": len(self.archive),
                "coverage": float(s.coverage), "qd_score": float(s.qd_score),
                "obj_max": None if s.obj_max is None else float(s.obj_max)}

    def save(self, path):
        evaluate = self.evaluate
        self.evaluate = None                       # the evaluator (hardware client) is not pickled
        try:
            with open(path, "wb") as f:
                pickle.dump(self, f)
        finally:
            self.evaluate = evaluate

    @staticmethod
    def load(path, evaluate):
        with open(path, "rb") as f:
            run = pickle.load(f)
        run.evaluate = evaluate
        return run

    def elites(self):
        """list of dicts (genome int8 array, objective, measures, extra fields) — archive snapshot."""
        d = self.archive.data()
        keys = [k for k in d if k not in ("index",)]
        return [{k: d[k][i] for k in keys} for i in range(len(d["objective"]))]
