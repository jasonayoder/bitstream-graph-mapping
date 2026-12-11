"""pyribs quality-diversity algorithms on bit-string genomes (decision 11; connector of docs/history/18).

pyribs provides archives and the ask/tell scheduler; DEAP provides the bit operators (``DeapBitEmitter``).

- ``map_elites``: GridArchive over the configured descriptors.
- ``cma_mae``: soft archive (``learning_rate`` < 1, ``threshold_min``) driving selection + a plain result archive.
  (The CMA part is replaced by bit-flip emitters, as genomes are binary.)
- ``novelty``: ProximityArchive (novelty search; ``local_competition`` for NSLC).
- ``dns``: DNSArchive (Dominated Novelty Search, fixed capacity).
Pinned: ribs==0.12.2.
"""

from __future__ import annotations

import numpy as np
from deap import tools
from ribs.archives import DNSArchive, GridArchive, ProximityArchive
from ribs.emitters import EmitterBase
from ribs.schedulers import Scheduler

from bgm.algorithms.base import Algorithm, PrivateRandom, register_algorithm

GENOME_DTYPE = np.int8
CROSSOVERS = {"one_point": tools.cxOnePoint, "two_point": tools.cxTwoPoint}


class DeapBitEmitter(EmitterBase):
    """0/1 genomes: parents sampled from the archive, DEAP crossover (prob. ``cxpb``) + bit-flip mutation with
    ``flips`` expected flipped bits. Empty archive: ``initial_genomes`` then random genomes."""

    def __init__(
        self, archive, *, batch_size=32, flips=2.0, cxpb=0.5, crossover="one_point", initial_genomes=None, seed=None
    ):
        n = archive.solution_dim
        super().__init__(
            archive,
            solution_dim=n,
            bounds=None,
            lower_bounds=np.zeros(n, dtype=GENOME_DTYPE),
            upper_bounds=np.ones(n, dtype=GENOME_DTYPE),
        )
        if crossover not in (*CROSSOVERS, "uniform"):
            raise ValueError(f"crossover must be one of {[*CROSSOVERS, 'uniform']}")
        if not 0.0 <= cxpb <= 1.0 or flips < 0 or flips > n or batch_size < 1:
            raise ValueError("invalid cxpb / flips / batch_size")
        self._n, self._batch_size, self._flips, self._cxpb, self._crossover = (
            n,
            batch_size,
            float(flips),
            float(cxpb),
            crossover,
        )
        self._rand = PrivateRandom(seed)
        self._initial, self._ip = None, 0
        if initial_genomes is not None and len(initial_genomes):
            g = np.asarray(initial_genomes, dtype=GENOME_DTYPE)
            if g.ndim != 2 or g.shape[1] != n or not np.isin(g, (0, 1)).all():
                raise ValueError("initial_genomes must be (k, n_bits) of 0/1")
            self._initial = g
        self.stats = {"asked": 0, "told": 0, "new": 0, "improve": 0}

    @property
    def batch_size(self):
        return self._batch_size

    def ask(self):
        with self._rand as R:
            if self._initial is not None and self._ip < len(self._initial):  # warm-start pool, batch by batch
                k = min(len(self._initial) - self._ip, self._batch_size)
                rows = [self._initial[self._ip + i] for i in range(k)]
                self._ip += k
                rows += (
                    [[R.randint(0, 1) for _ in range(self._n)] for _ in range(self._batch_size - k)]
                    if self.archive.empty
                    else []
                )
                if len(rows) < self._batch_size:  # fill the batch with mutants of archive parents
                    par = self.archive.sample_elites(self._batch_size - len(rows))["solution"]
                    indpb = self._flips / self._n
                    rows += [tools.mutFlipBit(p.astype(int).tolist(), indpb)[0] for p in par]
                out = np.array(rows, dtype=GENOME_DTYPE)
            elif self.archive.empty:
                rows = [[R.randint(0, 1) for _ in range(self._n)] for _ in range(self._batch_size)]
                out = np.array(rows, dtype=GENOME_DTYPE)
            else:
                par = self.archive.sample_elites(2 * self._batch_size)["solution"]
                out = np.empty((self._batch_size, self._n), dtype=GENOME_DTYPE)
                indpb = self._flips / self._n
                for i in range(self._batch_size):
                    a = par[2 * i].astype(int).tolist()
                    if R.random() < self._cxpb:
                        b = par[2 * i + 1].astype(int).tolist()
                        a, _ = (
                            tools.cxUniform(a, b, 0.5)
                            if self._crossover == "uniform"
                            else CROSSOVERS[self._crossover](a, b)
                        )
                    (a,) = tools.mutFlipBit(a, indpb)
                    out[i] = a
        self.stats["asked"] += len(out)
        return out

    def tell(self, solution, objective, measures, add_info, **fields):
        st = np.asarray(add_info.get("status", np.zeros(len(objective))))
        self.stats["told"] += len(st)
        self.stats["new"] += int((st == 2).sum())
        self.stats["improve"] += int((st == 1).sum())


def _kw(dtype=True):
    return (
        {"solution_dtype": GENOME_DTYPE, "objective_dtype": np.float64, "measures_dtype": np.float64} if dtype else {}
    )


class _QD(Algorithm):
    uses_measures = True

    def __init__(
        self,
        n_bits,
        seed=0,
        initial=None,
        *,
        measure_ranges,
        batch_size=32,
        emitters=1,
        flips=2.0,
        cxpb=0.3,
        crossover="one_point",
    ):
        super().__init__(n_bits, seed, initial)
        self.measure_ranges = [tuple(map(float, r)) for r in measure_ranges]
        archive, result = self._archives(seed)
        init = np.asarray(self.initial, dtype=GENOME_DTYPE) if self.initial else None
        ems = [
            DeapBitEmitter(
                archive,
                batch_size=batch_size,
                flips=flips,
                cxpb=cxpb,
                crossover=crossover,
                initial_genomes=init if i == 0 else None,
                seed=seed * 1009 + i + 1,
            )
            for i in range(emitters)
        ]
        self.scheduler = Scheduler(archive, ems, result_archive=result, add_mode="batch")

    def _archives(self, seed):
        raise NotImplementedError

    @property
    def archive(self):
        return self.scheduler.result_archive

    def ask(self):
        return self.scheduler.ask().astype(int).tolist()

    def _tell(self, genomes, fit, measures):
        if measures is None:
            raise ValueError(f"{self.name} needs descriptors (measures)")
        self.scheduler.tell(np.asarray(fit, dtype=float), np.asarray(measures, dtype=float))

    def stats(self):
        a = self.archive
        s = a.stats
        out = {
            **super().stats(),
            "elites": len(a),
            "qd_score": float(s.qd_score),
            "obj_max": None if s.obj_max is None else float(s.obj_max),
        }
        if hasattr(s, "coverage"):
            out["coverage"] = float(s.coverage)
        return out

    def elites(self) -> list[dict]:
        d = self.archive.data()
        return [
            {
                "genome": d["solution"][i].astype(int).tolist(),
                "objective": float(d["objective"][i]),
                "measures": d["measures"][i].tolist(),
            }
            for i in range(len(d["objective"]))
        ]


@register_algorithm("map_elites")
class MapElites(_QD):
    def __init__(self, n_bits, seed=0, initial=None, *, measure_ranges, dims=(10, 10), threshold_min=None, **kw):
        self.dims, self.tmin = list(dims), threshold_min
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def _archives(self, seed):
        # threshold_min needs a learning rate in pyribs; learning_rate = 1 is exactly MAP-Elites
        # (an objective <= threshold_min is never inserted)
        extra = {} if self.tmin is None else {"threshold_min": float(self.tmin), "learning_rate": 1.0}
        a = GridArchive(
            solution_dim=self.n_bits, dims=self.dims, ranges=self.measure_ranges, seed=seed, **extra, **_kw()
        )
        return a, None


@register_algorithm("cma_mae")
class CmaMae(_QD):
    def __init__(
        self,
        n_bits,
        seed=0,
        initial=None,
        *,
        measure_ranges,
        dims=(10, 10),
        learning_rate=0.01,
        threshold_min=0.0,
        **kw,
    ):
        self.dims, self.lr, self.tmin = list(dims), learning_rate, threshold_min
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def _archives(self, seed):
        soft = GridArchive(
            solution_dim=self.n_bits,
            dims=self.dims,
            ranges=self.measure_ranges,
            seed=seed,
            learning_rate=self.lr,
            threshold_min=self.tmin,
            **_kw(),
        )
        result = GridArchive(
            solution_dim=self.n_bits, dims=self.dims, ranges=self.measure_ranges, seed=seed + 1, **_kw()
        )
        return soft, result


@register_algorithm("novelty")
class Novelty(_QD):
    def __init__(
        self,
        n_bits,
        seed=0,
        initial=None,
        *,
        measure_ranges,
        k_neighbors=15,
        novelty_threshold=0.05,
        local_competition=False,
        **kw,
    ):
        self.k, self.thr, self.lc = k_neighbors, novelty_threshold, local_competition
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def _archives(self, seed):
        a = ProximityArchive(
            solution_dim=self.n_bits,
            measure_dim=len(self.measure_ranges),
            k_neighbors=self.k,
            novelty_threshold=self.thr,
            local_competition=self.lc,
            seed=seed,
            **_kw(),
        )
        return a, None


@register_algorithm("dns")
class DNS(_QD):
    def __init__(self, n_bits, seed=0, initial=None, *, measure_ranges, capacity=256, k_neighbors=3, **kw):
        self.cap, self.k = capacity, k_neighbors
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def _archives(self, seed):
        a = DNSArchive(
            solution_dim=self.n_bits,
            measure_dim=len(self.measure_ranges),
            capacity=self.cap,
            k_neighbors=self.k,
            seed=seed,
            **_kw(),
        )
        return a, None
