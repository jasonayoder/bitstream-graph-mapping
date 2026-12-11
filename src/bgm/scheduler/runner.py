"""The run loop: ask -> evaluate (backend) -> score (task) -> descriptors -> tell, with recording, checkpoints,
held-out validation and budgets. Batch-synchronous (decision 14; async QD scheduling comes with the hardware
backends in M6). ``Runner.resume(run_dir)`` continues a checkpointed run exactly."""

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
    def __init__(self, cfg: RunConfig, recorder: Recorder | None = None, log=print):
        self.cfg, self.log = cfg, log
        self.mode = get_mode(cfg.mode.name, **cfg.mode.params)
        self.task = get_task(cfg.task.name, **cfg.task.params)
        self.descs = get_descriptors(cfg.descriptors)
        bkw = dict(cfg.backend.params)
        if cfg.backend.name != "sim":
            bkw.setdefault("serials", cfg.boards.serials)
        self.backend = get_backend(cfg.backend.name, mode=self.mode, clocked=cfg.clocked, **bkw)
        self.heldout = self.task.stimulus("heldout", cfg.seed)
        self.need_trace = any("trace" in d.needs for d in self.descs) or (
            cfg.backend.name == "sim" and self.task.name == "pulse-counter" and self.task.scoring in ("auto", "joint")
        )
        self.rec = recorder
        self.alg = None
        self.elapsed = 0.0
        self.history: list[dict] = []

    # ---------------------------------------------------------------- setup
    def seed_population(self, cfg) -> list[list[int]]:
        """seed_genomes: the best genome of each listed run dir / best.json (exact), then ``seed_mutants`` copies of
        each with
        ``seed_flips`` expected bit flips (reproducible: run seed). Genome length must match the mode."""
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
        cfg = self.cfg
        init = []
        if cfg.seed_references:
            r = reference(self.task, self.mode)
            if r is not None:
                init.append(r)
        init += self.seed_population(cfg)
        kw = dict(cfg.algorithm.params)
        alg_cls = __import__("bgm.algorithms", fromlist=["ALGORITHMS"]).ALGORITHMS[cfg.algorithm.name]
        if alg_cls.uses_measures:
            kw.setdefault("measure_ranges", [d.range for d in self.descs])
        return get_algorithm(cfg.algorithm.name, n_bits=self.mode.genome_length, seed=cfg.seed, initial=init, **kw)

    @classmethod
    def start(cls, cfg: RunConfig, log=print) -> Runner:
        rec = Recorder.create(cfg.recorder.root, cfg.name, dump_config(cfg))
        r = cls(cfg, rec, log)
        r.alg = r.new_algorithm()
        log(f"run dir {rec.path}; genome {r.mode.genome_length} bits; task {r.task.name} {r.task.params()}")
        return r

    @classmethod
    def resume(cls, run_dir: str, log=print) -> Runner:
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
        evs = self.backend.evaluate(genomes, stimulus, need_trace=self.need_trace and record_split == "train")
        fits, meas, scores = [], [], []
        episodes = stimulus if isinstance(stimulus, list) else None
        for g, e in zip(genomes, evs):
            if not e.ok:
                raise RuntimeError(f"evaluation failed: {e.info}")
            sc = self.task.score_evaluation(stimulus, e)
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
        b, a = self.cfg.budget, self.alg
        return bool(
            (b.generations is not None and a.generation >= b.generations)
            or (b.evaluations is not None and a.evaluations >= b.evaluations)
            or (b.wall_hours is not None and self.elapsed >= b.wall_hours * 3600)
        )

    def step(self) -> dict:
        t0 = time.time()
        genomes = self.alg.ask()
        stim = self.task.stimulus("train", self.cfg.seed, self.alg.generation)
        fits, meas, scores, evs = self.evaluate(genomes, stim, "train")
        self.alg.tell(genomes, fits, meas)
        self.elapsed += time.time() - t0
        st = {
            **self.alg.stats(),
            "elapsed": round(self.elapsed, 2),
            "batch": len(genomes),
            "nonconverged": sum(1 for e in evs if not e.info.get("converged", True)),
        }
        if self.rec:
            gen = self.alg.generation - 1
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
        if getattr(self, "_hw_finished", False):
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
