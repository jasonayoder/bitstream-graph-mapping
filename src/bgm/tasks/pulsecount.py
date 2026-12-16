"""The frequency tasks ``pulsecount`` (oscillate at a target frequency) and ``oscillation`` (oscillate steadily).

Both are input-free and normally clockless: the circuit gets no input and no clock, and must make its output pin
27 toggle by itself (a ring oscillator or something stranger). The RP2350 counts rising edges in hardware-timed
windows (the timed-analog-measurement firmware with ``tonesrc=none``, ``report=edges``; the same exact timer as
every other timed task, so no extra firmware is needed). ``pulsecount`` continues the pulse-count experiments of
BitstreamEvolution (desired frequencies 1 kHz ... 10 MHz) inside the bgm framework.

Stimulus = one lead segment (not scored: the circuit settles after configuration) followed by ``windows``
back-to-back windows of ``window_us`` (settle_us = 0, so the windows are contiguous). Measured frequency of window
i: f_i = rising edges / window length (Hz).

``pulsecount`` fitness (selection objective, 0 ... 1, higher is better), from the WORST window's log error
e = max_i |ln(f_i / f_target)| (a window with no edges counts as e = ``e_dead``; using the worst window, like the
older NUM_SAMPLES minimum, rewards a STABLE frequency)::

    fitness = 0.8 / (1 + (e / tol)^2) + 0.2 * max(0, 1 - e / ln(1e4))

The second term is a coarse slope over four decades so that circuits far from the target still rank; the first is
a sharp peak (half height at e = tol, i.e. about ±tol relative error). SOLVED = held-out worst-window e <= ln(1 +
solved_tol) (default 3 %) on ``heldout_windows`` longer windows."""

from __future__ import annotations

import math
from dataclasses import dataclass

from bgm.tasks.base import Score, Task, register_task

E_FAR = math.log(1e4)  # slope term reaches 0 at a factor of 10,000


@dataclass
class PulseCountStimulus:
    """The measurement plan of a frequency task: a lead segment, then ``windows`` windows of ``window_us`` (and the
    FPGA clock divider, used only by clocked test circuits)."""

    kind: str = "pulsecount"
    lead_us: int = 100_000
    window_us: int = 200_000
    windows: int = 5
    div: int = 1  # FPGA clock = 48 MHz / div (clocked test circuits only)

    def header(self, clocked: bool, report: str = "edges", tonesrc: str = "none") -> str:
        """The header line for the timed-analog-measurement firmware: no tone, report edge counts, the segment
        sequence (A = the same dummy tone for every segment)."""
        seq = ",".join([f"A{self.lead_us}"] + [f"A{self.window_us}"] * self.windows)
        return (
            f"T clk={int(clocked)} div={self.div} fa=1000 fb=1000 settle_us=0 report=edges tonesrc=none vdec=25 "
            f"seq={seq}\n"
        )


def window_freqs(segments, lead: int = 1) -> list[float]:
    """Rising-edge frequency (Hz) of every scored segment (the first ``lead`` segments are skipped)."""
    return [s["edges"] * 1e6 / max(1, s["dur_us"]) for s in segments[lead:]]


def log_errors(freqs, target_hz: float, e_dead: float) -> list[float]:
    """|ln(f / target)| for each window frequency (``e_dead`` for a window without edges): the error on a log scale,
    so being 2x too fast and 2x too slow count the same."""
    return [abs(math.log(f / target_hz)) if f > 0 else e_dead for f in freqs]


@register_task("pulsecount")
class PulseCount(Task):
    """Target-frequency task: evolve a circuit whose output oscillates at ``target_hz`` (fitness and solved rule in
    the module docstring)."""

    kind = "freq"

    def __init__(
        self,
        target_hz: float = 1_000_000.0,
        windows: int = 5,
        window_us: int = 200_000,
        lead_us: int = 100_000,
        heldout_windows: int = 10,
        heldout_window_us: int = 500_000,
        tol: float = 0.03,
        solved_tol: float = 0.03,
        e_dead: float = 12.0,
    ):
        """``target_hz`` (1 Hz-24 MHz: the edge counter is exact up to 24 MHz), windows and their lengths for
        training and held-out, ``tol`` (width of the fitness peak), ``solved_tol``, ``e_dead``. Refuses windows so
        short that fewer than 20 target edges would be counted (counting resolution worse than 5 %)."""
        if not 1 <= target_hz <= 24_000_000:
            raise ValueError("pulsecount: target_hz 1 ... 24e6 (the edge counter is exact up to 24 MHz, doc 24)")
        if not (1 <= windows <= 100 and 1 <= heldout_windows <= 100):
            raise ValueError("pulsecount: 1 ... 100 windows")
        if window_us < 1000 or heldout_window_us < 1000 or lead_us < 0 or window_us * windows + lead_us > 60_000_000:
            raise ValueError("pulsecount: windows >= 1 ms, total <= 60 s")
        if target_hz * window_us / 1e6 < 20:
            raise ValueError("pulsecount: fewer than 20 target edges per window: counting resolution > 5 %")
        if tol <= 0 or solved_tol <= 0:
            raise ValueError("pulsecount: tol, solved_tol > 0")
        self.target_hz, self.windows, self.window_us, self.lead_us = float(target_hz), windows, window_us, lead_us
        self.heldout_windows, self.heldout_window_us = heldout_windows, heldout_window_us
        self.tol, self.solved_tol, self.e_dead = tol, solved_tol, e_dead

    def params(self):
        """All parameters (recorded with the run)."""
        return {
            "target_hz": self.target_hz,
            "windows": self.windows,
            "window_us": self.window_us,
            "lead_us": self.lead_us,
            "heldout_windows": self.heldout_windows,
            "heldout_window_us": self.heldout_window_us,
            "tol": self.tol,
            "solved_tol": self.solved_tol,
            "e_dead": self.e_dead,
        }

    def make_episodes(self, seed, split):
        """Not used: frequency tasks have a measurement plan instead of episodes."""
        raise NotImplementedError("pulsecount has no episodes")

    def stimulus(self, split: str, run_seed: int, generation: int = 0):
        """The training plan (short windows) or the held-out plan (more, longer windows)."""
        if split == "heldout":
            return PulseCountStimulus(
                lead_us=self.lead_us, window_us=self.heldout_window_us, windows=self.heldout_windows
            )
        return PulseCountStimulus(lead_us=self.lead_us, window_us=self.window_us, windows=self.windows)

    def fitness_of(self, freqs) -> tuple[float, dict]:
        """Fitness and metrics (worst error, relative error, mean/min/max frequency, spread, dead windows) from the
        window frequencies."""
        errs = log_errors(freqs, self.target_hz, self.e_dead)
        e = max(errs)
        f = 0.8 / (1.0 + (e / self.tol) ** 2) + 0.2 * max(0.0, 1.0 - e / E_FAR)
        pos = [x for x in freqs if x > 0]
        return f, {
            "e_worst": e,
            "rel_err_worst": math.exp(e) - 1.0 if e < 50 else float("inf"),
            "f_mean_hz": sum(freqs) / len(freqs),
            "f_min_hz": min(freqs),
            "f_max_hz": max(freqs),
            "spread": (max(pos) / min(pos) - 1.0) if len(pos) == len(freqs) and pos else float("inf"),
            "n_dead": len(freqs) - len(pos),
        }

    def _score(self, evaluation, lead: int = 1) -> Score:
        """Score one evaluation from its measured segments (the lead segment skipped)."""
        freqs = window_freqs(evaluation.info["segments"], lead)
        f, m = self.fitness_of(freqs)
        # die temperature is not recorded: the sensor reading is contaminated by FPGA activity (journal 25, section
        # CORRECTION)
        return Score(f, m)

    def score_evaluation(self, stimulus, evaluation) -> Score:
        """Training score."""
        return self._score(evaluation)

    def heldout_evaluation(self, stimulus, evaluation) -> Score:
        """Held-out score (same rule, on the held-out windows)."""
        return self._score(evaluation)

    def solved(self, heldout: Score) -> bool:
        """Solved if the worst held-out window is within ``solved_tol`` of the target."""
        return heldout.metrics.get("e_worst", 99.0) <= math.log1p(self.solved_tol)


@register_task("oscillation")
class Oscillation(Task):
    """Free-running oscillation for quality-diversity runs (no target): objective = CONSISTENCY of the frequency over
    the scored windows, ``1 / (1 + spread / spread_scale)`` with spread = max/min - 1 (a steady oscillator -> 1),
    optionally times a SLOWNESS factor ``(slowness_ref_hz / f_mean) ** slowness_exp`` (``slowness_exp`` 0 = off, the
    default; e.g. 0.1 with 1 kHz: 0.79 at 10 kHz, 0.50 at 1 MHz — slower wins among equally steady circuits; WORKLOG
    item 19).
    A circuit with a dead window or a mean frequency below ``min_hz`` gets objective -1 (never archived when the archive
    has ``threshold_min: 0``). The behaviour descriptors (``log_freq``, ``cone_size``, ...) come from
    ``bgm.descriptors``; the measurements are those of the pulsecount task (hardware-timed windows)."""

    kind = "freq"

    def __init__(
        self,
        windows: int = 5,
        window_us: int = 200_000,
        lead_us: int = 100_000,
        heldout_windows: int = 10,
        heldout_window_us: int = 500_000,
        spread_scale: float = 0.01,
        min_hz: float = 1000.0,
        slowness_exp: float = 0.0,
        slowness_ref_hz: float = 1000.0,
    ):
        """Windows and their lengths, ``spread_scale`` (the spread at which the steadiness is 0.5), ``min_hz``
        (slower circuits count as dead) and the slowness factor ``(slowness_ref_hz / f) ** slowness_exp`` (0 = off)."""
        if not (1 <= windows <= 100 and 1 <= heldout_windows <= 100) or window_us < 1000 or heldout_window_us < 1000:
            raise ValueError("oscillation: 1 ... 100 windows of >= 1 ms")
        if spread_scale <= 0 or min_hz < 1:
            raise ValueError("oscillation: spread_scale > 0, min_hz >= 1")
        if not 0 <= slowness_exp <= 2 or slowness_ref_hz <= 0:
            raise ValueError("oscillation: 0 <= slowness_exp <= 2, slowness_ref_hz > 0")
        self.slowness_exp, self.slowness_ref_hz = float(slowness_exp), float(slowness_ref_hz)
        self.windows, self.window_us, self.lead_us = windows, window_us, lead_us
        self.heldout_windows, self.heldout_window_us = heldout_windows, heldout_window_us
        self.spread_scale, self.min_hz = spread_scale, min_hz

    def params(self):
        """All parameters (recorded with the run)."""
        return {
            "windows": self.windows,
            "window_us": self.window_us,
            "lead_us": self.lead_us,
            "heldout_windows": self.heldout_windows,
            "heldout_window_us": self.heldout_window_us,
            "spread_scale": self.spread_scale,
            "min_hz": self.min_hz,
            "slowness_exp": self.slowness_exp,
            "slowness_ref_hz": self.slowness_ref_hz,
        }

    def make_episodes(self, seed, split):
        """Not used: frequency tasks have a measurement plan instead of episodes."""
        raise NotImplementedError("oscillation has no episodes")

    def stimulus(self, split: str, run_seed: int, generation: int = 0):
        """The training or held-out measurement plan (as ``pulsecount``)."""
        if split == "heldout":
            return PulseCountStimulus(
                lead_us=self.lead_us, window_us=self.heldout_window_us, windows=self.heldout_windows
            )
        return PulseCountStimulus(lead_us=self.lead_us, window_us=self.window_us, windows=self.windows)

    def _score(self, evaluation) -> Score:
        """Objective steadiness × slowness for a live circuit (steadiness 1 / (1 + spread / spread_scale); slowness
        1 unless ``slowness_exp`` > 0), -1 for a dead one; the frequencies go into the metrics (the ``log_freq``,
        ``freq_bin_slow`` and ``log_spread`` descriptors read them)."""
        freqs = window_freqs(evaluation.info["segments"], 1)
        pos = [x for x in freqs if x > 0]
        f_mean = sum(freqs) / len(freqs)
        alive = len(pos) == len(freqs) and f_mean >= self.min_hz
        spread = (max(freqs) / min(freqs) - 1.0) if alive else float("inf")
        steady = 1.0 / (1.0 + spread / self.spread_scale) if alive else -1.0
        slow = (self.slowness_ref_hz / f_mean) ** self.slowness_exp if alive and self.slowness_exp else 1.0
        f = steady * slow if alive else -1.0
        return Score(
            f,
            {
                "steadiness": steady,
                "slowness": slow,
                "f_mean_hz": sum(freqs) / len(freqs),
                "f_min_hz": min(freqs),
                "f_max_hz": max(freqs),
                "spread": spread,
                "n_dead": len(freqs) - len(pos),
                "alive": alive,
            },
        )

    def score_evaluation(self, stimulus, evaluation) -> Score:
        """Training score."""
        return self._score(evaluation)

    def heldout_evaluation(self, stimulus, evaluation) -> Score:
        """Held-out score."""
        return self._score(evaluation)

    def solved(self, heldout: Score) -> bool:
        """Never: a quality-diversity run has no single goal to reach."""
        return False
