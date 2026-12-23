"""The run loop: the one place where the config, the search algorithm, the task, the backend and the recorder meet.

What happens in one generation (``Runner.step``)::

    genomes = algorithm.ask()                         # the algorithm proposes a batch of genomes
    stimulus = task.stimulus("train", seed, gen)      # what the circuits' input will see this generation
    evaluations = backend.evaluate(genomes, stimulus) # run every circuit (model or board)
    fitness = task.score_evaluation(...)              # how well each circuit did
    measures = descriptors(...)                       # how each circuit behaves (quality-diversity runs only)
    algorithm.tell(genomes, fitness, measures)        # the algorithm learns from the results

Around that, ``Runner.run`` keeps the budget, records every generation and evaluation in the run directory, saves
checkpoints, and every ``validate_every`` generations re-tests the best genome on the *held-out* stimulus (the only
results that decide "solved"). On hardware it also guarantees the safety routine: whatever happens, the boards are
released and health-checked before the run ends.

Why it matters: every experiment — simulated or on boards, any mode, task or algorithm — runs through this same
tested loop, so results are comparable and reproducible (``Runner.resume(run_dir)`` continues a checkpointed run
exactly). Generations run one batch at a time (batch-synchronous; decision 14 in docs/decisions/0001-bgm-v1.md).
Overview with diagrams: docs/reference/architecture.md, section "The run loop".
"""

from __future__ import annotations

import time

from bgm.algorithms import get_algorithm
from bgm.backends import get_backend
from bgm.config import RunConfig, dump_config
from bgm.descriptors import Context, compute, get_descriptors
from bgm.modes import get_mode
from bgm.recorder import Recorder, genome_hex
from bgm.tasks import get_task
from bgm.tasks.references import reference


class Runner:
    """One experiment: built from a ``RunConfig``, it owns the mode, task, algorithm, backend and recorder.

    Use ``Runner.start(cfg).run()`` for a new run or ``Runner.resume(run_dir).run()`` to continue one (``bgm run`` and
    ``bgm resume`` do exactly this). ``recorder=None`` runs without writing files (used by tests)."""

    def __init__(self, cfg: RunConfig, recorder: Recorder | None = None, log=print):
        """Build every plug-in named in the config (the algorithm is created later, by ``start`` or ``resume``,
        because a resumed run restores it from its checkpoint instead)."""
        self.cfg, self.log = cfg, log
        # The plug-ins, each looked up by the name written in the config file.
        self.mode = get_mode(cfg.mode.name, **cfg.mode.params)
        self.task = get_task(cfg.task.name, **cfg.task.params)
        self.descs = get_descriptors(cfg.descriptors)
        bkw = dict(cfg.backend.params)
        if cfg.backend.name != "sim":  # hardware backends need to know which boards to reserve
            bkw.setdefault("serials", cfg.boards.serials)
        self.backend = get_backend(cfg.backend.name, mode=self.mode, clocked=cfg.clocked, **bkw)
        # The held-out stimulus is fixed for the whole run (same seed, no generation number), so validations at
        # different generations are directly comparable. The algorithm never sees it.
        self.heldout = self.task.stimulus("heldout", cfg.seed)
        # Per-node traces (the value of every node in every cycle) are only available from the simulator and cost
        # time, so they are recorded only when a descriptor or the task's scoring needs them.
        self.need_trace = any("trace" in d.needs for d in self.descs) or (
            cfg.backend.name == "sim" and self.task.name == "pulse-counter" and self.task.scoring in ("auto", "joint")
        )
        self.rec = recorder
        self.alg = None
        self.elapsed = 0.0
        self.history: list[dict] = []

    # ---------------------------------------------------------------- setup
    def seed_population(self, cfg) -> list[list[int]]:
        """The genomes the first population starts from (warm start), from the config's ``seed_genomes``.

        Each entry is a run directory or ``best.json`` (its best genome, plus ``seed_mutants`` mutated copies with
        ``seed_flips`` expected bit flips each) or a pool file ``{"genomes": [hex, ...]}`` (every genome, no copies).
        Why: a long hardware run can continue from what an earlier run found instead of from random circuits. The
        mutations use their own random generator derived from the run seed, so seeding is reproducible. Genome
        lengths must match the mode (a genome from another mode would mean a different circuit)."""
        import json
        import os
        import random

        from bgm.recorder import hex_genome

        out, rnd = [], random.Random(cfg.seed * 7919 + 17)
        for src in cfg.seed_genomes:
            if src.endswith(".json") and "genomes" in (pool := json.load(open(src))):  # a pool: {"genomes": [hex, ...]}
                for h in pool["genomes"]:
                    g = list(hex_genome(h))
                    if len(g) != self.mode.genome_length:
                        raise ValueError(f"seed pool {src}: {len(g)} bits, the mode has {self.mode.genome_length}")
                    out.append(g)
                continue
            path = os.path.join(src, "best.json") if os.path.isdir(src) else src
            g = list(hex_genome(json.load(open(path))["genome"]))
            if len(g) != self.mode.genome_length:
                raise ValueError(f"seed genome {path}: {len(g)} bits, the mode has {self.mode.genome_length}")
            out.append(g)
            p = min(1.0, cfg.seed_flips / len(g))
            for _ in range(cfg.seed_mutants):
                out.append([b ^ (rnd.random() < p) for b in g])
        return [[int(b) for b in g] for g in out]

    def new_algorithm(self):
        """Create the search algorithm for a new run, with its initial genomes: the task's hand-built reference
        circuit (if ``seed_references`` and one exists for this task and mode — a control that the setup can
        represent a solution) followed by the warm-start genomes from ``seed_population``."""
        cfg = self.cfg
        init = []
        if cfg.seed_references:
            r = reference(self.task, self.mode)
            if r is not None:
                init.append(r)
        init += self.seed_population(cfg)
        kw = dict(cfg.algorithm.params)
        alg_cls = __import__("bgm.algorithms", fromlist=["ALGORITHMS"]).ALGORITHMS[cfg.algorithm.name]
        if alg_cls.uses_measures:  # quality-diversity archives need the range of each descriptor axis
            kw.setdefault("measure_ranges", [d.range for d in self.descs])
        return get_algorithm(cfg.algorithm.name, n_bits=self.mode.genome_length, seed=cfg.seed, initial=init, **kw)

    @classmethod
    def start(cls, cfg: RunConfig, log=print, source: str | None = None, command=None, overrides=()) -> Runner:
        """Begin a new run: create its run directory and a fresh algorithm. The run directory stores the resolved
        config; with ``source`` (the YAML file the run was started from) also a byte-for-byte copy of that file and,
        with ``command``/``overrides``, how the run was started — so the run can be repeated from its folder."""
        rec = Recorder.create(
            cfg.recorder.root, cfg.name, dump_config(cfg), source=source, command=command, overrides=overrides
        )
        r = cls(cfg, rec, log)
        r.alg = r.new_algorithm()
        log(f"run dir {rec.path}; genome {r.mode.genome_length} bits; task {r.task.name} {r.task.params()}")
        return r

    @classmethod
    def resume(cls, run_dir: str, log=print) -> Runner:
        """Continue a run from its directory: reload the config saved there and restore the algorithm (population or
        archive, random state, counters) from the last checkpoint, so the run continues exactly as if it had never
        stopped. Without a checkpoint the run starts over in the same directory."""
        from bgm.config import load_config

        rec = Recorder(run_dir)
        cfg = load_config(rec.file("config.yaml"))
        r = cls(cfg, rec, log)
        st = rec.load_checkpoint()
        if st is None:
            r.alg = r.new_algorithm()
        else:
            r.alg, r.elapsed = st["algorithm"], st["elapsed"]
            log(f"resumed {run_dir} at generation {r.alg.generation}")
        return r

    # ---------------------------------------------------------------- evaluation
    def evaluate(self, genomes, stimulus, record_split=None):
        """Evaluate a batch on the backend and score it: returns (fitnesses, descriptor values or None, scores,
        evaluations). Any failed evaluation stops the run — a missing result must never be scored as a bad circuit.
        Traces are requested only for training batches (``record_split="train"``), where descriptors use them."""
        evs = self.backend.evaluate(genomes, stimulus, need_trace=self.need_trace and record_split == "train")
        fits, meas, scores = [], [], []
        episodes = stimulus if isinstance(stimulus, list) else None
        for g, e in zip(genomes, evs):
            if not e.ok:
                raise RuntimeError(f"evaluation failed: {e.info}")
            sc = self.task.score_evaluation(stimulus, e)
            # A simulated circuit whose feedback loops never settle has no well-defined output; with the "penalize"
            # policy it gets a fixed fitness instead (the real score is kept in the metrics for analysis).
            if self.cfg.oscillation.policy == "penalize" and e.info.get("converged") is False:
                sc.metrics["unpenalized"] = sc.fitness
                sc.fitness = self.cfg.oscillation.value
            fits.append(sc.fitness)
            scores.append(sc)
            if self.descs:
                ctx = Context(
                    self.mode.decode(g, clocked=self.cfg.clocked), e.outs, e.trace, episodes, extra=dict(sc.metrics)
                )
                meas.append(compute(self.descs, ctx))
        return fits, (meas if self.descs else None), scores, evs

    def validate(self, genome) -> dict:
        """Test one genome (normally the current best) on the held-out stimulus; returns the record written to
        ``validation.jsonl``, including whether the task counts as solved. Why: selection only ever sees the
        training stimulus, so this is the honest test of whether a circuit really does the task."""
        evs = self.backend.evaluate([genome], self.heldout)
        sc = self.task.heldout_evaluation(self.heldout, evs[0])
        return {
            "generation": self.alg.generation,
            "fitness": sc.fitness,
            **sc.metrics,
            "solved": self.task.solved(sc),
            "genome": genome_hex(genome),
            "info": evs[0].info,
        }

    # ---------------------------------------------------------------- loop
    def done(self) -> bool:
        """True when any configured budget limit (generations, evaluations, evaluation hours) is reached."""
        b, a = self.cfg.budget, self.alg
        return bool(
            (b.generations is not None and a.generation >= b.generations)
            or (b.evaluations is not None and a.evaluations >= b.evaluations)
            or (b.wall_hours is not None and self.elapsed >= b.wall_hours * 3600)
        )

    def step(self) -> dict:
        """Run one generation (ask → evaluate → score → tell), record it, and return its statistics. The elapsed time
        counts only time spent here, which is what a hardware budget (``wall_hours``) is about."""
        t0 = time.time()
        genomes = self.alg.ask()
        stim = self.task.stimulus("train", self.cfg.seed, self.alg.generation)
        fits, meas, scores, evs = self.evaluate(genomes, stim, "train")
        if getattr(self.alg, "wants_metrics", False):  # e.g. MAP-Elites' confirmation needs the measured frequencies
            self.alg.batch_metrics = [sc.metrics for sc in scores]
        self.alg.tell(genomes, fits, meas)
        self.elapsed += time.time() - t0
        st = {
            **self.alg.stats(),
            "elapsed": round(self.elapsed, 2),
            "batch": len(genomes),
            "nonconverged": sum(1 for e in evs if not e.info.get("converged", True)),
        }
        if self.rec:
            gen = self.alg.generation - 1  # tell() already advanced the counter; record the generation just run
            if self.cfg.recorder.record_evaluations:
                for i, (g, f) in enumerate(zip(genomes, fits)):
                    self.rec.append(
                        "evaluations.jsonl",
                        {
                            "generation": gen,
                            "i": i,
                            "genome": genome_hex(g),
                            "fitness": f,
                            "measures": meas[i] if meas else None,
                            "metrics": scores[i].metrics,
                            "info": evs[i].info,
                        },
                    )
            self.rec.append("generations.jsonl", {"time": time.time(), **st})
        return st

    def checkpoint(self):
        """Save the complete algorithm state and elapsed time, so ``resume`` can continue exactly from here."""
        if self.rec:
            self.rec.save_checkpoint({"algorithm": self.alg, "elapsed": self.elapsed})

    def run(self) -> dict:
        """Run to the budget. Hardware: on any exception the reservation is released, the boards are health-checked
        (recorded in health.json) and the exception propagates (the run stops at the first unexpected result)."""
        try:
            return self._run()
        except BaseException:
            self._finish_hardware("anomaly")
            raise

    def _finish_hardware(self, when: str):
        """End the hardware part of a run once (at the end, or after an error): release the boards, health-check
        each one and record the result in ``health.jsonl``; returns the health results, or None in simulation.
        Why: operations rule — every hardware step ends with a health check, so a damaged or hung board is noticed
        before the next experiment uses it."""
        if getattr(self, "_hw_finished", False):  # may be called twice (anomaly during the final steps)
            return None
        self._hw_finished = True
        if hasattr(self.backend, "health_checks") and getattr(self.backend, "do_health", False):
            hc = self.backend.health_checks()
            self.log(f"health checks ({when}): {hc}")
            if self.rec:
                self.rec.append("health.jsonl", {"time": time.time(), "when": when, "result": hc})
            return hc
        if hasattr(self.backend, "close"):
            self.backend.close()
        return None

    def _run(self) -> dict:
        """The loop itself (see ``run``): generations until the budget or "solved", then the final validation and
        summary. Raises if the boards fail their health check after the run, so a bad board cannot go unnoticed."""
        cfg = self.cfg
        solved = False
        while not self.done():
            st = self.step()
            g = self.alg.generation
            if self.rec and g % cfg.recorder.checkpoint_every == 0:
                self.checkpoint()
            line = f"gen {g:4d}: best {st['best']:.4f}"
            if "median" in st:
                line += f" median {st['median']:.4f}"
            if "elites" in st:
                line += f" elites {st['elites']} qd {st['qd_score']:.2f}"
            self.log(line + f" | {st['elapsed']:.0f} s")
            if cfg.validate_every and g % cfg.validate_every == 0 and self.alg.best_genome is not None:
                v = self.validate(self.alg.best_genome)
                solved = solved or v["solved"]
                if self.rec:
                    self.rec.append("validation.jsonl", v)
                self.log(f"  held-out {v['fitness']:.4f}{' SOLVED' if v['solved'] else ''}")
                if solved and cfg.budget.stop_when_solved:
                    break
        # Final: checkpoint, one last held-out check of the best genome, and the summary files.
        self.checkpoint()
        v = self.validate(self.alg.best_genome)
        summary = {
            "generations": self.alg.generation,
            "evaluations": self.alg.evaluations,
            "best_train": self.alg.best_fitness,
            "heldout": v["fitness"],
            "solved": v["solved"] or solved,
            "elapsed": self.elapsed,
            "best_genome": v["genome"],
        }
        counts = getattr(self.backend, "counts", {})
        if "safety_fast" in counts:  # how many bitstreams the fast safety check cleared, and how many got the full one
            summary["safety_checks"] = {"fast": counts["safety_fast"], "full": counts["safety_full"]}
        if self.rec:
            self.rec.append("validation.jsonl", v)
            self.rec.write_json("best.json", {"genome": v["genome"], "train": self.alg.best_fitness, "heldout": v})
            self.rec.write_json("summary.json", summary)
        hc = self._finish_hardware("end")
        if hc is not None:
            summary["health"] = hc
            if self.rec:
                self.rec.write_json("summary.json", summary)
            if not all(hc.values()):
                raise RuntimeError(f"health check failed after the run: {hc}")
        return summary
