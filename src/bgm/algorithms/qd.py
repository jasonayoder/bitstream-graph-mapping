"""Quality-diversity algorithms on bit-string genomes, built on pyribs (decision 11 in
docs/decisions/0001-bgm-v1.md).

Instead of one best circuit, a quality-diversity (QD) run keeps an *archive* of good circuits that behave
differently, indexed by behaviour descriptors (``bgm.descriptors``): one axis per descriptor. pyribs provides the
archives and the ask/tell scheduler; DEAP provides the bit operators (``DeapBitEmitter`` makes new genomes from
archive members).

- ``map_elites``: a grid archive (one cell per combination of descriptor bins); a genome enters if its cell is empty
  or it beats the occupant. With ``reevaluate`` > 0 (noisy hardware), each batch also re-measures that share of
  archive elites (least-measured first): an elite keeps the WORST objective it has ever had and moves to the cell of
  its newest measurement, so a lucky measurement cannot hold a cell (WORKLOG item 19).
- ``cma_mae``: a *soft* grid archive whose acceptance threshold drifts towards the best objective seen in each cell
  (``learning_rate`` < 1, starting at ``threshold_min``), plus a normal result archive. (The CMA part of CMA-MAE is
  replaced by bit-flip emitters, because genomes are binary.)
- ``novelty``: novelty search with a proximity archive (``local_competition`` for novelty search with local
  competition).
- ``dns``: dominated novelty search with a fixed-capacity archive.

Pinned: ribs==0.12.2 (archive behaviour differs between versions)."""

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
        self,
        archive,
        *,
        batch_size=32,
        flips=2.0,
        cxpb=0.5,
        crossover="one_point",
        initial_genomes=None,
        seed=None,
        random_init=0,
    ):
        """Check and store the operator settings; ``initial_genomes`` (k × n_bits array of 0/1) are emitted first,
        before any random genomes; ``random_init``: emit random genomes (no mutation) until this many genomes have
        been asked for — the random phase of MAP-Elites (0: random only while the archive is empty)."""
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
        self._random_init = int(random_init)
        self._initial, self._ip = None, 0
        if initial_genomes is not None and len(initial_genomes):
            g = np.asarray(initial_genomes, dtype=GENOME_DTYPE)
            if g.ndim != 2 or g.shape[1] != n or not np.isin(g, (0, 1)).all():
                raise ValueError("initial_genomes must be (k, n_bits) of 0/1")
            self._initial = g
        self.stats = {"asked": 0, "told": 0, "new": 0, "improve": 0}

    @property
    def batch_size(self):
        """Genomes per ``ask`` (required by pyribs)."""
        return self._batch_size

    def ask(self):
        """A batch of new genomes: first the warm-start genomes (filled up with random genomes or archive mutants),
        then — while the archive is empty — random genomes, then offspring of archive members (crossover with
        probability ``cxpb``, bit-flip mutation)."""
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
            elif self.archive.empty or self.stats["asked"] < self._random_init:  # the random phase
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
        """Count how many genomes of the batch created a new archive cell or improved one (for statistics only; the
        archive itself is updated by the scheduler)."""
        st = np.asarray(add_info.get("status", np.zeros(len(objective))))
        self.stats["told"] += len(st)
        self.stats["new"] += int((st == 2).sum())
        self.stats["improve"] += int((st == 1).sum())


def _kw(dtype=True):
    """The data types pyribs archives should use: 0/1 genomes as int8 (compact), objectives and measures as float64."""
    return (
        {"solution_dtype": GENOME_DTYPE, "objective_dtype": np.float64, "measures_dtype": np.float64} if dtype else {}
    )


class _QD(Algorithm):
    """Common base of the quality-diversity algorithms: builds the archive(s) (``_archives``, per algorithm), one or
    more ``DeapBitEmitter``s and a pyribs scheduler, and maps ask/tell onto it."""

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
        random_init=0,
    ):
        """``measure_ranges``: the range of each descriptor axis (from the descriptors, or the config);
        ``batch_size``, ``emitters``, ``flips``, ``cxpb``, ``crossover``: the emitter settings; ``random_init``: number
        of random genomes per emitter before mutation starts (0: only while the archive is empty). The warm-start
        genomes go to the first emitter."""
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
                random_init=random_init,
            )
            for i in range(emitters)
        ]
        self.scheduler = Scheduler(archive, ems, result_archive=result, add_mode="batch")

    def _archives(self, seed):
        """Build (archive used for selection, result archive or None); defined by each algorithm."""
        raise NotImplementedError

    @property
    def archive(self):
        """The archive holding the run's results (the result archive if there is a separate one)."""
        return self.scheduler.result_archive

    def ask(self):
        """The next batch of genomes from the scheduler's emitters."""
        return self.scheduler.ask().astype(int).tolist()

    def _tell(self, genomes, fit, measures):
        """Pass objectives and descriptor values to the scheduler, which inserts them into the archive(s)."""
        if measures is None:
            raise ValueError(f"{self.name} needs descriptors (measures)")
        self.scheduler.tell(np.asarray(fit, dtype=float), np.asarray(measures, dtype=float))

    def stats(self):
        """Base statistics plus archive figures: number of elites, QD score (sum of objectives in the archive), best
        objective and, for grid archives, coverage."""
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
        """Every archive member as {genome, objective, measures} (for analysis after a run)."""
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
    """MAP-Elites: a grid archive with ``dims`` cells per descriptor axis."""

    def __init__(self, n_bits, seed=0, initial=None, *, measure_ranges, dims=(10, 10), threshold_min=None,
                 reevaluate=0.0, **kw):  # fmt: skip
        """``dims``: cells per axis (e.g. [46, 16]); ``threshold_min``: minimum objective to enter the archive (e.g.
        0.0 keeps dead circuits with objective -1 out); ``reevaluate``: share of each batch (0 ... 1) added to
        re-measure archive elites (0 = plain MAP-Elites)."""
        if not 0.0 <= reevaluate <= 1.0:
            raise ValueError("reevaluate must be between 0 and 1")
        self.dims, self.tmin, self.reeval = list(dims), threshold_min, float(reevaluate)
        self._rng = np.random.default_rng(seed + 7919)
        self._n_meas: dict = {}  # genome bytes -> number of measurements of an archive elite
        self._pending_new, self._pending_re = 0, []
        self.re_stats = {"remeasured": 0, "moved": 0, "dropped": 0}
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def ask(self):
        """The emitters' batch, plus (with ``reevaluate``) the least-measured archive elites to measure again."""
        batch = super().ask()
        self._pending_new, self._pending_re = len(batch), []
        k = int(round(self.reeval * len(batch)))
        d = self.archive.data()
        if k and len(d["objective"]):
            keys = [np.asarray(x, dtype=GENOME_DTYPE).tobytes() for x in d["solution"]]
            order = sorted(range(len(keys)), key=lambda i: (self._n_meas.get(keys[i], 1), self._rng.random()))
            for i in order[:k]:
                self._pending_re.append(keys[i])
                batch.append(np.asarray(d["solution"][i]).astype(int).tolist())
        return batch

    def _tell(self, genomes, fit, measures):
        """New genomes go to the scheduler as usual; re-measured elites get min(old, new) objective and the new
        measures, and the archive is rebuilt from its updated elites (the library cannot lower an elite in place)."""
        n = self._pending_new
        super()._tell(genomes[:n], fit[:n], None if measures is None else measures[:n])
        if not self._pending_re:
            return
        a = self.archive
        d = a.data()
        sols = [np.asarray(x, dtype=GENOME_DTYPE) for x in d["solution"]]
        objs, meas = list(map(float, d["objective"])), [list(map(float, m)) for m in d["measures"]]
        pos = {x.tobytes(): i for i, x in enumerate(sols)}
        for key, f, m in zip(self._pending_re, fit[n:], measures[n:]):
            i = pos.get(key)
            if i is None:  # replaced by a better newcomer in this batch: nothing to update
                continue
            self.re_stats["remeasured"] += 1
            self._n_meas[key] = self._n_meas.get(key, 1) + 1
            old_cell = int(a.index_of(np.asarray([meas[i]]))[0])
            objs[i], meas[i] = min(objs[i], float(f)), list(map(float, m))
            if int(a.index_of(np.asarray([meas[i]]))[0]) != old_cell:
                self.re_stats["moved"] += 1
            if self.tmin is not None and objs[i] <= self.tmin:
                self.re_stats["dropped"] += 1
        a.clear()
        keep = [i for i in range(len(sols)) if self.tmin is None or objs[i] > self.tmin]
        if keep:
            a.add(np.stack([sols[i] for i in keep]), np.asarray([objs[i] for i in keep]),
                  np.asarray([meas[i] for i in keep]))  # fmt: skip
        alive = {sols[i].tobytes() for i in keep}
        self._n_meas = {k: v for k, v in self._n_meas.items() if k in alive}

    def stats(self):
        """MAP-Elites statistics plus the re-measurement counters (with ``reevaluate``)."""
        out = super().stats()
        if self.reeval:
            out.update(self.re_stats)
        return out

    def _archives(self, seed):
        # threshold_min needs a learning rate in pyribs; learning_rate = 1 is exactly MAP-Elites
        # (an objective <= threshold_min is never inserted)
        """One grid archive (no separate result archive)."""
        extra = {} if self.tmin is None else {"threshold_min": float(self.tmin), "learning_rate": 1.0}
        a = GridArchive(
            solution_dim=self.n_bits, dims=self.dims, ranges=self.measure_ranges, seed=seed, **extra, **_kw()
        )
        return a, None


@register_algorithm("cma_mae")
class CmaMae(_QD):
    """CMA-MAE with bit-flip emitters: a soft grid archive for selection and a plain grid archive for the results."""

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
        """``dims``: cells per axis; ``learning_rate``: how fast a cell's threshold follows its best objective;
        ``threshold_min``: the starting threshold."""
        self.dims, self.lr, self.tmin = list(dims), learning_rate, threshold_min
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def _archives(self, seed):
        """The soft archive (annealed thresholds) used for selection, and a normal grid archive collecting the
        results."""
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
    """Novelty search: an unstructured archive that accepts genomes whose behaviour is far enough from their nearest
    neighbours."""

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
        """``k_neighbors``: neighbours used to measure novelty; ``novelty_threshold``: minimum novelty to enter;
        ``local_competition``: also compare objectives among neighbours."""
        self.k, self.thr, self.lc = k_neighbors, novelty_threshold, local_competition
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def _archives(self, seed):
        """One proximity archive."""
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
    """Dominated novelty search: a fixed-size archive that keeps the solutions that are both good and different from
    better ones."""

    def __init__(self, n_bits, seed=0, initial=None, *, measure_ranges, capacity=256, k_neighbors=3, **kw):
        """``capacity``: archive size; ``k_neighbors``: neighbours compared."""
        self.cap, self.k = capacity, k_neighbors
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def _archives(self, seed):
        """One DNS archive."""
        a = DNSArchive(
            solution_dim=self.n_bits,
            measure_dim=len(self.measure_ranges),
            capacity=self.cap,
            k_neighbors=self.k,
            seed=seed,
            **_kw(),
        )
        return a, None
