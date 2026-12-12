"""Variance maximisation: make the output voltage change as much as possible, with no input at all.

The circuit gets NO stimulus (pin 26 not driven; use ``twoin`` with ``no_input: true``) and normally NO clock
(``clocked: false``; clocked only for testing). The RP2350 samples FPGA pin 27 through its ADC1 input, which needs
an extra wire on the board (J3-9 → J3-19, e.g. board I; docs/reference/analog-wiring.md).

Primary backend: ``timed-analog-measurement`` (``tonesrc=none``, per-segment ADC1 variance at 250 kS/s / ``vdec``,
default 10 kS/s = iCEFARM's rate). iCEFARM's original ``variance`` state (backend ``varmax``: 500 samples at 10
kHz, free-running clock) is kept for comparison only.

Fitness = mean |x[i+1] - x[i]| of the ADC counts (0 ... 4095), iCEFARM's VarMax fitness; reported also normalised
(÷ 4095). Higher = the output changes more between samples (ideal: full-swing toggling at half the sampling rate)."""

from __future__ import annotations

from dataclasses import dataclass

from bgm.tasks.base import Score, Task, register_task

ADC_FULL = 4095.0


@dataclass
class VarMaxStimulus:
    """The measurement plan: one segment of ``seg_us``, scored after ``settle_us``, with ADC decimation ``vdec`` (and
    the FPGA clock divider for clocked test circuits)."""

    kind: str = "varmax"
    seg_us: int = 200_000  # one segment; scored after settle_us
    settle_us: int = 100_000
    vdec: int = 25
    div: int = 1  # FPGA clock = 48 MHz / div (clocked test circuits only)

    def header(self, clocked: bool, report: str = "high", tonesrc: str = "none") -> str:
        """The header line for the timed-analog-measurement firmware: no tone, one segment, ADC variance at the given
        decimation."""
        return (
            f"T clk={int(clocked)} div={self.div} fa=1000 fb=1000 settle_us={self.settle_us} report={report} "
            f"tonesrc=none vdec={self.vdec} seq=A{self.seg_us}\n"
        )


@register_task("varmax")
class VarMax(Task):
    """The variance-maximisation task (measurement and fitness in the module docstring)."""

    kind = "varmax"

    def __init__(
        self,
        normalise: bool = True,
        solved_at: float | None = None,
        seg_us: int = 200_000,
        settle_us: int = 100_000,
        vdec: int = 25,
    ):
        """``normalise`` (fitness ÷ 4095), ``solved_at`` (optional fitness that counts as solved), segment length,
        settle time, ADC decimation."""
        if not (0 <= settle_us < seg_us <= 30_000_000) or not 1 <= vdec <= 100000:
            raise ValueError("varmax: 0 <= settle_us < seg_us <= 30 s, vdec 1..100000")
        self.normalise, self.solved_at = normalise, solved_at
        self.seg_us, self.settle_us, self.vdec = seg_us, settle_us, vdec

    def params(self):
        """All parameters (recorded with the run)."""
        return {
            "normalise": self.normalise,
            "solved_at": self.solved_at,
            "seg_us": self.seg_us,
            "settle_us": self.settle_us,
            "vdec": self.vdec,
        }

    def make_episodes(self, seed, split):
        """Not used: varmax has a measurement plan instead of episodes."""
        raise NotImplementedError("varmax has no episodes")

    def stimulus(self, split: str, run_seed: int, generation: int = 0):
        """The same measurement plan for training and held-out (there is no input to vary)."""
        return VarMaxStimulus(seg_us=self.seg_us, settle_us=self.settle_us, vdec=self.vdec)

    def _score(self, evaluation) -> Score:
        """Fitness from the measured variance (normalised or in ADC counts)."""
        raw = float(evaluation.info["variance"])
        f = raw / ADC_FULL if self.normalise else raw
        return Score(f, {"variance_counts": raw, "variance_norm": raw / ADC_FULL})

    def score_evaluation(self, stimulus, evaluation) -> Score:
        """Training score."""
        return self._score(evaluation)

    def heldout_evaluation(self, stimulus, evaluation) -> Score:
        """Held-out score."""
        return self._score(evaluation)

    def solved(self, heldout: Score) -> bool:
        """Solved only if ``solved_at`` is set and reached (variance maximisation has no natural end)."""
        return self.solved_at is not None and heldout.fitness >= self.solved_at
