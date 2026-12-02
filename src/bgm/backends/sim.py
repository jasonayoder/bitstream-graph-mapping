"""Simulation backend: the Step() model of each genome's phenotype (no hardware)."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

from bgm.backends.base import Evaluation, register_backend
from bgm.models.fast import simulate_fast
from bgm.models.step import simulate
from bgm.tasks.base import concat_inputs


def _sim_one(args):
    mode, genome, bits, settle, trace, clocked = args
    ph = mode.decode(genome, clocked=clocked)
    if not trace:
        outs, conv = simulate_fast(ph, bits, settle_iters=settle)
        return Evaluation(outs, None, True, {"converged": conv})
    r = simulate(ph, bits, settle_iters=settle, trace=True)
    return Evaluation(r.outputs["out"], r.trace, True, {"converged": r.converged})


@register_backend("sim")
class SimBackend:
    def __init__(self, mode, settle_iters: int = 20, workers: int = 1, clocked: bool = True):
        self.mode, self.settle, self.workers, self.clocked = mode, settle_iters, workers, clocked
        self._pool = ProcessPoolExecutor(workers) if workers > 1 else None

    def evaluate(self, genomes, episodes, need_trace: bool = False) -> list[Evaluation]:
        bits = concat_inputs(episodes)
        jobs = [(self.mode, list(map(int, g)), bits, self.settle, need_trace, self.clocked) for g in genomes]
        if self._pool:
            return list(self._pool.map(_sim_one, jobs, chunksize=max(1, len(jobs) // (4 * self.workers))))
        return [_sim_one(j) for j in jobs]

    def close(self):
        if self._pool:
            self._pool.shutdown()
