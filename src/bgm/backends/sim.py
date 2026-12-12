"""The simulation backend: evaluates genomes in the software model instead of on boards.

Each genome is decoded by the mode into a phenotype and run in the cycle model (``models/fast.py``, or
``models/step.py`` when per-node traces are needed). Digital tasks get their episode stream; the analog tone task
is approximated by sampling the tone at ``tone_hz`` clock cycles (a digital approximation — clockless, analog
behaviour cannot be predicted by a model). With ``workers`` > 1, genomes are simulated in parallel processes."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

from bgm.backends.base import Evaluation, register_backend
from bgm.models.fast import simulate_fast
from bgm.models.step import simulate
from bgm.tasks.base import concat_inputs


def _sim_one(args):
    """Simulate one genome (runs in a worker process): decode, then the fast model, or the full model with traces."""
    mode, genome, bits, settle, trace, clocked = args
    ph = mode.decode(genome, clocked=clocked)
    if not trace:
        outs, conv = simulate_fast(ph, bits, settle_iters=settle)
        return Evaluation(outs, None, True, {"converged": conv})
    r = simulate(ph, bits, settle_iters=settle, trace=True)
    return Evaluation(r.outputs["out"], r.trace, True, {"converged": r.converged})


def tone_segments(outs, spans, hz) -> list[dict]:
    """Turn a simulated output stream into the per-segment measurements the timed-analog-measurement firmware reports
    (duration, high time, edges), so the tone task scores simulation and hardware alike."""
    segs = []
    for t, start, n in spans:
        o = outs[start : start + n]
        segs.append(
            {
                "tone": t,
                "dur_us": n * 1e6 / hz,
                "high_us": sum(o) * 1e6 / hz,
                "edges": sum(1 for a, b in zip(o, o[1:]) if a != b),
            }
        )
    return segs


@register_backend("sim")
class SimBackend:
    """Step() model. Digital tasks: the episode stream; analog tone task: the tone sampled at ``tone_hz`` clock
    cycles (a digital approximation - clockless circuits cannot be predicted)."""

    def __init__(self, mode, settle_iters: int = 20, workers: int = 1, clocked: bool = True, tone_hz: int = 100_000):
        """``settle_iters``: settle sweeps per cycle for circuits with loops; ``workers``: parallel processes;
        ``clocked``: registers enabled; ``tone_hz``: sample rate of the tone approximation."""
        self.mode, self.settle, self.workers, self.clocked, self.tone_hz = mode, settle_iters, workers, clocked, tone_hz
        self._pool = ProcessPoolExecutor(workers) if workers > 1 else None

    def evaluate(self, genomes, episodes, need_trace: bool = False) -> list[Evaluation]:
        """Evaluate a batch: tone stimuli are sampled and turned into segments; episodes with a register reset are
        simulated episode by episode (full model); everything else as one stream (fast model unless traces are
        needed)."""
        if getattr(episodes, "kind", None) == "tone":
            bits, spans = episodes.bits(self.tone_hz)
            evs = self._run(genomes, bits, False)
            for e in evs:
                e.info["segments"] = tone_segments(e.outs, spans, self.tone_hz)
                e.outs = None
            return evs
        if any(ep.meta.get("reset") for ep in episodes):  # registers back to zero at every episode (step model)
            lens = [len(ep.inputs) for ep in episodes]
            bits = concat_inputs(episodes)
            out = []
            for g in genomes:
                r = simulate(
                    self.mode.decode(list(map(int, g)), clocked=self.clocked),
                    bits,
                    settle_iters=self.settle,
                    trace=need_trace,
                    episodes=lens,
                )
                out.append(Evaluation(r.outputs["out"], r.trace, True, {"converged": r.converged}))
            return out
        return self._run(genomes, concat_inputs(episodes), need_trace)

    def _run(self, genomes, bits, need_trace):
        """Simulate every genome on one bit stream, in parallel if a process pool exists."""
        jobs = [(self.mode, list(map(int, g)), bits, self.settle, need_trace, self.clocked) for g in genomes]
        if self._pool:
            return list(self._pool.map(_sim_one, jobs, chunksize=max(1, len(jobs) // (4 * self.workers))))
        return [_sim_one(j) for j in jobs]

    def close(self):
        """Shut down the process pool."""
        if self._pool:
            self._pool.shutdown()
