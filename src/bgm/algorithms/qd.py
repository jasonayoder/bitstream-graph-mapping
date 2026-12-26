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

import warnings

import numpy as np
from deap import tools
from ribs.archives import DNSArchive, GridArchive, ProximityArchive
from ribs.emitters import EmitterBase
from ribs.schedulers import Scheduler

from bgm.algorithms.base import Algorithm, PrivateRandom, register_algorithm

GENOME_DTYPE = np.int8
CROSSOVERS = {"one_point": tools.cxOnePoint, "two_point": tools.cxTwoPoint}


def gray4(v: int) -> list[int]:
    """4-bit Gray code of v, most significant bit first (the pin gene's coding in mode ``twoin``)."""
    g = v ^ (v >> 1)
    return [(g >> (3 - i)) & 1 for i in range(4)]


def ungray4(bits) -> int:
    """The value of a 4-bit Gray code (most significant bit first)."""
    v = 0
    for b in bits:
        v = (v << 1) | ((v & 1) ^ int(b))
    return v


def stage_copy(a: list[int], R, grid, stage) -> list[int] | None:
    """Repeat the block that ends at the output node, and move the output onto the copy. ``stage`` = (width, height,
    ax, ay): the block is the width × height rectangle in which the output node sits at column ax, row ay (for the
    divider tile of ``tools/studies/divider_fabric.py``: 4 × 6 with the output at (3, 3)); the copy lands one block
    width to the right. Why: a divider stage takes its timing signal from the cell left of its output row, which is
    exactly the previous stage's output — so this one step adds a halving to a chain, which random block copies
    almost never do (they must hit the block, the shift and the output at once). Returns None if the genome has no
    pin gene, the copy does not fit, or the new output node cannot be selected."""
    W, H, nb = grid
    w, h, ax, ay = stage
    pin = W * H * nb
    if len(a) != pin + 8:
        return None
    row, col = ungray4(a[pin : pin + 4]) * H // 16, ungray4(a[pin + 4 : pin + 8]) * W // 16
    sx, sy = col - ax, row - ay
    cv = [x for x in range(16) if x * W // 16 == col + w]
    if sx < 0 or sy < 0 or sy + h > H or sx + 2 * w > W or not cv:
        return None
    out = list(a)
    for v in range(sy, sy + h):
        for u in range(sx, sx + w):
            s, d = (v * W + u) * nb, (v * W + u + w) * nb
            out[d : d + nb] = a[s : s + nb]
    out[pin + 4 : pin + 8] = gray4(cv[0])
    return out


def block_copy(a: list[int], R, grid, block_max=(12, 8)) -> list[int]:
    """Copy a random rectangle of grid nodes to another place of the genome (a duplication mutation). ``grid`` =
    (columns, rows, bits per node): the genome holds the nodes row by row, then (optionally) the 8-bit output pin gene
    of mode ``twoin`` (two 4-bit Gray fields: row value, column value; value v selects row / column floor(v * n / 16)).
    Half of the copies land directly next to the source (shifted by the block's own width or height: a tiling
    duplicate), the others anywhere. If the output node lies in the source block, the output moves with the copy with
    probability 1/2 (when the shifted node can be selected by the pin gene). Why: node inputs are relative (N, S, E,
    W), so a copied sub-circuit — e.g. one frequency-divider stage — still works where it lands; bit-flips cannot
    build such a stage, duplication can repeat one. Returns the genome unchanged if no placement fits."""
    W, H, nb = grid
    for _ in range(10):
        w, h = R.randint(1, min(block_max[0], W)), R.randint(1, min(block_max[1], H))
        sx, sy = R.randrange(W - w + 1), R.randrange(H - h + 1)
        if R.random() < 0.5:
            dx, dy = R.choice(((w, 0), (-w, 0), (0, h), (0, -h)))
        else:
            dx, dy = R.randrange(W - w + 1) - sx, R.randrange(H - h + 1) - sy
        if (dx or dy) and 0 <= sx + dx <= W - w and 0 <= sy + dy <= H - h:
            break
    else:
        return a
    out = list(a)
    for v in range(sy, sy + h):
        for u in range(sx, sx + w):
            s, d = (v * W + u) * nb, ((v + dy) * W + u + dx) * nb
            out[d : d + nb] = a[s : s + nb]
    pin = W * H * nb
    if len(a) == pin + 8 and R.random() < 0.5:
        row, col = ungray4(a[pin : pin + 4]) * H // 16, ungray4(a[pin + 4 : pin + 8]) * W // 16
        if sx <= col < sx + w and sy <= row < sy + h:
            rv = [x for x in range(16) if x * H // 16 == row + dy]
            cv = [x for x in range(16) if x * W // 16 == col + dx]
            if rv and cv:
                out[pin : pin + 8] = gray4(rv[0]) + gray4(cv[0])
    return out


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
        block_copy=0.0,
        block_grid=None,
        block_max=(12, 8),
        block_stage=None,
        block_stage_share=0.5,
    ):
        """Check and store the operator settings; ``initial_genomes`` (k × n_bits array of 0/1) are emitted first,
        before any random genomes; ``random_init``: emit random genomes (no mutation) until this many genomes have
        been asked for — the random phase of MAP-Elites (0: random only while the archive is empty). ``block_copy``:
        share of offspring made by the duplication mutation ``block_copy`` (instead of bit-flips) on a grid genome
        ``block_grid`` = [columns, rows, bits per node], blocks up to ``block_max`` = [width, height] nodes;
        ``block_stage`` = [width, height, ax, ay]: that share (``block_stage_share``) of the duplications repeats the
        block ending at the output node and moves the output onto the copy (``stage_copy``)."""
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
        if not 0.0 <= block_copy <= 1.0 or (block_copy and (block_grid is None or len(block_grid) != 3)):
            raise ValueError("block_copy needs 0..1 and block_grid = [columns, rows, bits per node]")
        self._block, self._grid, self._bmax = float(block_copy), block_grid and tuple(block_grid), tuple(block_max)
        self._stage, self._stage_p = block_stage and tuple(block_stage), float(block_stage_share)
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
                    if self._block and R.random() < self._block:
                        b = None  # a duplication instead of bit-flips
                        if self._stage and R.random() < self._stage_p:
                            b = stage_copy(a, R, self._grid, self._stage)
                        a = b if b is not None else block_copy(a, R, self._grid, self._bmax)
                    else:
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
        block_copy=0.0,
        block_grid=None,
        block_max=(12, 8),
        block_stage=None,
        block_stage_share=0.5,
    ):
        """``measure_ranges``: the range of each descriptor axis (from the descriptors, or the config);
        ``batch_size``, ``emitters``, ``flips``, ``cxpb``, ``crossover``: the emitter settings; ``random_init``: number
        of random genomes per emitter before mutation starts (0: only while the archive is empty); ``block_copy``,
        ``block_grid``, ``block_max``, ``block_stage``, ``block_stage_share``: the duplication mutations
        (``DeapBitEmitter``). The warm-start genomes go to the first emitter."""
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
                block_copy=block_copy,
                block_grid=block_grid,
                block_max=block_max,
                block_stage=block_stage,
                block_stage_share=block_stage_share,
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
                 reevaluate=0.0, confirm=0, confirm_spread=0.03, evict_spread=None, confirm_scale=None,
                 **kw):  # fmt: skip
        """``dims``: cells per axis (e.g. [46, 16]); ``threshold_min``: minimum objective to enter the archive (e.g.
        0.0 keeps dead circuits with objective -1 out); ``reevaluate``: share of each batch (0 ... 1) added to
        re-measure archive elites (0 = plain MAP-Elites).

        ``confirm`` > 0 (oscillation tasks; needs the metrics ``f_min_hz`` / ``f_max_hz`` / ``f_mean_hz``): a
        circuit enters the archive only after ``confirm`` further, independent measurements. Why: a cell needs only
        one occupant, so erratic circuits whose single measurement happened to look steady fill the slow cells
        (2026-12-22: 0 of 883 elites below 100 kHz confirmed). A newcomer that would take a cell and whose windows
        agree within ``confirm_spread`` (max / min − 1) is measured again; it is rejected as soon as a measurement is
        dead or the frequencies of ALL its windows so far differ by more than ``confirm_spread``; after 1 +
        ``confirm`` agreeing measurements it enters with its worst objective and the measures of its median
        measurement. A re-measured elite (``reevaluate``) is removed if it is dead or its frequency has left the
        range it entered with by more than ``evict_spread`` (default 2 × ``confirm_spread``, to allow slow drift);
        otherwise it keeps its cell.

        ``confirm_scale`` (None: off): score by consistency. The archive objective becomes the worst measured
        objective divided by (1 + s / ``confirm_scale``), s = the spread of all windows of all the circuit's
        measurements so far (max / min − 1). With a wide ``confirm_spread`` (e.g. 0.2) imperfect circuits may then
        take a cell — stepping stones — and a more consistent circuit replaces a looser one in the same cell (the
        user's proposal, 2026-12-26); a re-measured elite's score falls as its range widens."""
        if not 0.0 <= reevaluate <= 1.0:
            raise ValueError("reevaluate must be between 0 and 1")
        if confirm < 0 or confirm_spread <= 0:
            raise ValueError("confirm >= 0 and confirm_spread > 0")
        self.confirm, self.cspread = int(confirm), float(confirm_spread)
        self.cscale = float(confirm_scale) if confirm_scale else None
        self._base: dict = {}  # genome bytes -> worst measured objective of a confirmed elite (with confirm_scale)
        self.espread = float(evict_spread) if evict_spread is not None else 2 * self.cspread
        self.wants_metrics = self.confirm > 0  # the runner then sets ``batch_metrics`` before every tell
        self.batch_metrics = None
        self._cand: dict = {}  # genome bytes -> the measurements of a candidate awaiting confirmation
        self._range: dict = {}  # genome bytes -> (lowest, highest window frequency) of a confirmed elite
        self._pending_conf: list = []
        self.c_stats = {"candidates": 0, "confirmed": 0, "rejected": 0, "evicted": 0}
        self.dims, self.tmin, self.reeval = list(dims), threshold_min, float(reevaluate)
        self._rng = np.random.default_rng(seed + 7919)
        self._n_meas: dict = {}  # genome bytes -> number of measurements of an archive elite
        self._pending_new, self._pending_re = 0, []
        self.re_stats = {"remeasured": 0, "moved": 0, "dropped": 0}
        super().__init__(n_bits, seed, initial, measure_ranges=measure_ranges, **kw)

    def ask(self):
        """The emitters' batch, plus (with ``reevaluate``) the least-measured archive elites to measure again."""
        batch = super().ask()
        self._pending_new, self._pending_re, self._pending_conf = len(batch), [], []
        for key, c in list(self._cand.items())[:16]:  # confirmations: every measurement a candidate still needs
            for _ in range(1 + self.confirm - len(c["obj"])):
                self._pending_conf.append(key)
                batch.append(list(c["genome"]))
        k = int(round(self.reeval * self._pending_new))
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
        if self.confirm:
            self._tell_confirm(genomes, fit, measures)
            return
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

    def _tell_confirm(self, genomes, fit, measures):
        """``_tell`` with ``confirm``: nothing enters the archive unconfirmed (see ``__init__``)."""
        mets = self.batch_metrics
        if mets is None or len(mets) != len(genomes):
            raise ValueError("confirm needs the batch's metrics (Runner sets batch_metrics)")
        self.batch_metrics = None
        n, nc = self._pending_new, len(self._pending_conf)
        a, tmin = self.archive, (self.tmin if self.tmin is not None else float("-inf"))

        def fr(m):  # (lowest, highest, mean window frequency) of one measurement, or None if dead
            lo, hi = m.get("f_min_hz") or 0.0, m.get("f_max_hz") or 0.0
            return (lo, hi, m.get("f_mean_hz") or 0.0) if lo > 0 and m.get("alive", True) else None

        # the emitters must be told about their batch, but none of it may enter the archive directly
        with warnings.catch_warnings():  # pyribs warns that nothing was added to an empty archive: intended here
            warnings.simplefilter("ignore", UserWarning)
            super()._tell(genomes[:n], [tmin - 1.0] * n, measures[:n])

        def score(worst, lo, hi):  # the archive objective (consistency-scaled with confirm_scale)
            return worst / (1 + (hi / lo - 1) / self.cscale) if self.cscale else worst

        d = a.data()
        held = {int(i): float(o) for i, o in zip(d["index"], d["objective"])}
        for g, f, m, met in zip(genomes[:n], fit[:n], measures[:n], mets[:n]):  # newcomers → candidates
            r = fr(met)
            if f <= tmin or r is None or r[1] / r[0] - 1 > self.cspread:
                continue
            cell = int(a.index_of(np.asarray([m], dtype=float))[0])
            key = np.asarray(g, dtype=GENOME_DTYPE).tobytes()
            if score(f, r[0], r[1]) > held.get(cell, float("-inf")) and key not in self._cand and len(self._cand) < 64:
                self._cand[key] = {"genome": list(g), "obj": [float(f)], "meas": [list(map(float, m))], "fr": [r]}
                self.c_stats["candidates"] += 1
        for key, f, m, met in zip(self._pending_conf, fit[n : n + nc], measures[n : n + nc], mets[n : n + nc]):
            c = self._cand.get(key)
            if c is None:  # already rejected by an earlier measurement of this batch
                continue
            r = fr(met)
            lo = min([x[0] for x in c["fr"]] + ([r[0]] if r else []))
            hi = max([x[1] for x in c["fr"]] + ([r[1]] if r else []))
            if f <= tmin or r is None or hi / lo - 1 > self.cspread:
                del self._cand[key]
                self.c_stats["rejected"] += 1
                continue
            c["obj"].append(float(f))
            c["meas"].append(list(map(float, m)))
            c["fr"].append(r)
            if len(c["obj"]) == 1 + self.confirm:  # confirmed: worst objective, the median measurement's cell
                mid = sorted(range(len(c["fr"])), key=lambda i: c["fr"][i][2])[len(c["fr"]) // 2]
                a.add(np.asarray([c["genome"]], dtype=GENOME_DTYPE), np.asarray([score(min(c["obj"]), lo, hi)]),
                      np.asarray([c["meas"][mid]]))  # fmt: skip
                self._range[key], self._base[key] = (lo, hi), min(c["obj"])
                del self._cand[key]
                self.c_stats["confirmed"] += 1
        if self._pending_re:  # re-measured elites: dead or drifted out of their range → removed; else they stay
            d = a.data()
            sols = [np.asarray(x, dtype=GENOME_DTYPE) for x in d["solution"]]
            objs, meas = list(map(float, d["objective"])), [list(map(float, m)) for m in d["measures"]]
            pos = {x.tobytes(): i for i, x in enumerate(sols)}
            drop = set()
            for key, f, met in zip(self._pending_re, fit[n + nc :], mets[n + nc :]):
                i = pos.get(key)
                if i is None:
                    continue
                self.re_stats["remeasured"] += 1
                self._n_meas[key] = self._n_meas.get(key, 1) + 1
                r, (lo, hi) = fr(met), self._range.get(key, (None, None))
                if f <= tmin or r is None or (lo and max(hi, r[1]) / min(lo, r[0]) - 1 > self.espread):
                    drop.add(i)
                    self.c_stats["evicted"] += 1
                elif self.cscale and lo:  # the range widens, the worst objective may fall: the score follows
                    self._range[key] = (min(lo, r[0]), max(hi, r[1]))
                    self._base[key] = min(self._base.get(key, float(f)), float(f))
                    objs[i] = score(self._base[key], *self._range[key])
                else:
                    objs[i] = min(objs[i], float(f))
            a.clear()
            keep = [i for i in range(len(sols)) if i not in drop]
            if keep:
                a.add(np.stack([sols[i] for i in keep]), np.asarray([objs[i] for i in keep]),
                      np.asarray([meas[i] for i in keep]))  # fmt: skip
        alive = {np.asarray(x, dtype=GENOME_DTYPE).tobytes() for x in a.data()["solution"]}
        self._n_meas = {k: v for k, v in self._n_meas.items() if k in alive}
        self._range = {k: v for k, v in self._range.items() if k in alive}
        self._base = {k: v for k, v in self._base.items() if k in alive}

    def stats(self):
        """MAP-Elites statistics plus the re-measurement counters (with ``reevaluate``) and the confirmation
        counters (with ``confirm``)."""
        out = super().stats()
        if self.reeval:
            out.update(self.re_stats)
        if self.confirm:
            out.update(self.c_stats, awaiting=len(self._cand))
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
