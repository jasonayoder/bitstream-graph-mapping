"""Analog tone discrimination (Thompson 1996): the classic evolved-hardware task, measured in real time.

The timed-analog-measurement firmware plays a sequence of tone segments into FPGA pin 26 (tone A = ``fa`` Hz, tone B
= ``fb`` Hz, square waves) and measures, per segment, how long the output pin 27 was high. A good circuit is high
during one tone and low during the other (journals 09 tone discrimination plan, 12 dithered readout and 14 first
evolution: the design and the noise analysis).

Fitness (decision 15 in docs/decisions/0001-bgm-v1.md): ``noise_aware`` (default) = |mean_A - mean_B| - z * SE, with
per-segment levels h = high_us / dur_us (after ``k1``/``k2`` calibration, if given) and SE the standard error of the
difference; subtracting z standard errors removes the upward bias that the absolute value gives a circuit that only
reacts to readout noise (journal 14). ``thompson`` = Thompson's equation 1 (normalised, absolute value). Raw and
calibrated Thompson values are always reported in the metrics.

Sequences: ``counterbalanced`` (default; blocks ABBA / BAAB in seeded random order, which cancels slow linear drift),
``thompson`` (5 A + 5 B segments of 500 ms, random order), ``random`` (equal total time per tone, random lengths). A
new training sequence is drawn every generation (seed = run seed and generation), so a circuit cannot learn one
sequence; the held-out sequence uses a fixed seed."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from bgm.tasks.base import Score, Task, register_task

MAX_SEGMENTS, MAX_TOTAL_US, MIN_PERIODS = 256, 30_000_000, 10


@dataclass
class ToneStimulus:
    """One tone sequence: segments [(tone A or B, duration in µs)], the two frequencies, and the settle time at the
    start of each segment that is not measured."""

    seq: list  # [(tone "A" | "B", duration_us)]
    fa: int
    fb: int
    settle_us: int = 0
    kind: str = "tone"

    def header(self, clocked: bool, report: str = "high", tonesrc: str = "gpout", div: int = 1) -> str:
        """The header line for the timed-analog-measurement firmware (clock, tones, settle time, what to report, the
        segment sequence)."""
        body = ",".join(f"{t}{d}" for t, d in self.seq)
        return (
            f"T clk={int(clocked)} div={int(div)} fa={self.fa} fb={self.fb} settle_us={int(self.settle_us)} "
            f"report={report} tonesrc={tonesrc} seq={body}\n"
        )

    def bits(self, hz: int) -> tuple[list[int], list[tuple[str, int, int]]]:
        """Input bit per clock cycle at ``hz`` (sim backend) and [(tone, first cycle, n cycles scored)]."""
        out, spans = [], []
        for t, d in self.seq:
            f = self.fa if t == "A" else self.fb
            n = max(1, round(d * hz / 1e6))
            settle = min(n - 1, round(self.settle_us * hz / 1e6))
            half = max(1, round(hz / (2 * f)))
            start = len(out)
            out += [(i // half) % 2 for i in range(n)]
            spans.append((t, start + settle, n - settle))
        return out, spans


def validate(seq, fa, fb):
    """Refuse sequences the firmware cannot run: 1-256 segments, at most 30 s in total, and at least 10 tone periods
    per segment."""
    if not 1 <= len(seq) <= MAX_SEGMENTS or sum(d for _, d in seq) > MAX_TOTAL_US:
        raise ValueError("sequence: 1-256 segments, at most 30 s")
    for t, d in seq:
        if t not in ("A", "B") or not isinstance(d, int) or d <= 0:
            raise ValueError(f"bad segment {(t, d)}")
        if d * (fa if t == "A" else fb) < MIN_PERIODS * 1_000_000:
            raise ValueError(f"segment {t}{d} has fewer than {MIN_PERIODS} periods")


def seq_counterbalanced(rnd, blocks=3, seg_us=500_000):
    """``blocks`` blocks of four segments, each ABBA or BAAB at random: both tones get equal time and the same
    average position, so slow drift affects both alike."""
    seq = []
    for _ in range(blocks):
        seq += [(t, seg_us) for t in (rnd.choice(["ABBA", "BAAB"]))]
    return seq


def seq_thompson(rnd, per_tone=5, seg_us=500_000):
    """Thompson's sequence: ``per_tone`` segments of each tone in random order."""
    order = ["A"] * per_tone + ["B"] * per_tone
    rnd.shuffle(order)
    return [(t, seg_us) for t in order]


def seq_random(rnd, total_us=5_000_000, n=10, min_seg_us=200_000):
    """``n`` segments with random lengths (at least ``min_seg_us``), half for each tone, equal total time per tone."""
    half = total_us // 2

    def split(total, parts):
        """Split ``total`` µs into ``parts`` random lengths of at least ``min_seg_us`` each."""
        free = total - parts * min_seg_us
        cuts = sorted(rnd.randint(0, free) for _ in range(parts - 1))
        return [min_seg_us + b - a for a, b in zip([0] + cuts, cuts + [free])]

    a, b = iter(split(half, n // 2)), iter(split(total_us - half, n // 2))
    order = ["A"] * (n // 2) + ["B"] * (n // 2)
    rnd.shuffle(order)
    return [(t, next(a) if t == "A" else next(b)) for t in order]


def levels(segments, k1=1.0, k2=1.0, tone1="A"):
    """The per-segment output levels (fraction of time high, scaled by the calibration factors ``k1``/``k2``) for
    tone A and for tone B."""
    g1 = [k1 * s["high_us"] / s["dur_us"] for s in segments if s["tone"] == tone1 and s["dur_us"] > 0]
    g2 = [k2 * s["high_us"] / s["dur_us"] for s in segments if s["tone"] != tone1 and s["dur_us"] > 0]
    if not g1 or not g2:
        raise ValueError("need both tones")
    return g1, g2


def thompson_fitness(segments, k1=1.0, k2=1.0):
    """Thompson's fitness: the absolute difference between the mean levels during the two tones (0 ... 1)."""
    g1, g2 = levels(segments, k1, k2)
    return abs(sum(g1) / len(g1) - sum(g2) / len(g2))


def noise_aware(segments, k1=1.0, k2=1.0, z=2.0):
    """The noise-aware fitness: |mean_A - mean_B| - z * SE; returns (fitness, signed difference, standard error)."""
    g1, g2 = levels(segments, k1, k2)
    m1, m2 = sum(g1) / len(g1), sum(g2) / len(g2)

    def var(g, m):
        """Sample variance of the levels ``g`` around their mean ``m``."""
        return sum((x - m) ** 2 for x in g) / (len(g) - 1) if len(g) > 1 else 0.0

    se = math.sqrt(var(g1, m1) / len(g1) + var(g2, m2) / len(g2))
    return abs(m1 - m2) - z * se, m1 - m2, se


@register_task("tone-analog")
class ToneAnalog(Task):
    """The analog tone task (parameters, fitness and sequences in the module docstring)."""

    kind = "analog"
    heldout_seed = 2026120201

    def __init__(
        self,
        fa: int = 1000,
        fb: int = 10000,
        sequence: str = "counterbalanced",
        blocks: int = 3,
        seg_us: int = 500_000,
        settle_us: int = 50_000,
        fitness: str = "noise_aware",
        z: float = 2.0,
        k1: float = 1.0,
        k2: float = 1.0,
        heldout_blocks: int = 6,
    ):
        """Tone frequencies, sequence type and size, segment length, settle time, fitness type, z, calibration
        factors, held-out size. Builds one sequence at once so invalid parameters fail at config time."""
        if sequence not in ("counterbalanced", "thompson", "random") or fitness not in ("noise_aware", "thompson"):
            raise ValueError("sequence counterbalanced|thompson|random; fitness noise_aware|thompson")
        self.fa, self.fb, self.sequence, self.blocks, self.seg_us = fa, fb, sequence, blocks, seg_us
        self.settle_us, self.fitness, self.z, self.k1, self.k2, self.hblocks = (
            settle_us,
            fitness,
            z,
            k1,
            k2,
            heldout_blocks,
        )
        self.stimulus("train", 0, 0)  # validates the parameters

    def params(self):
        """The main parameters (recorded with the run)."""
        return {
            "fa": self.fa,
            "fb": self.fb,
            "sequence": self.sequence,
            "fitness": self.fitness,
            "settle_us": self.settle_us,
        }

    def make_episodes(self, seed, split):
        """Not used: the analog task has a tone sequence instead of episodes."""
        raise NotImplementedError("analog task: use stimulus()")

    def stimulus(self, split: str, run_seed: int, generation: int = 0) -> ToneStimulus:
        """The tone sequence: a new one per generation for training, a fixed longer one for held-out."""
        if split == "train":
            rnd = random.Random(f"{run_seed}:{generation}")
            blocks = self.blocks
        else:
            rnd = random.Random(self.heldout_seed)
            blocks = self.hblocks
        if self.sequence == "counterbalanced":
            seq = seq_counterbalanced(rnd, blocks, self.seg_us)
        elif self.sequence == "thompson":
            seq = seq_thompson(rnd, 5 if split == "train" else 2 * blocks, self.seg_us)
        else:
            seq = seq_random(rnd, total_us=4 * blocks * self.seg_us, n=4 * blocks)
        validate(seq, self.fa, self.fb)
        if self.settle_us >= min(d for _, d in seq):
            raise ValueError("settle_us must be shorter than every segment")
        return ToneStimulus(seq, self.fa, self.fb, self.settle_us)

    def score_segments(self, segments) -> Score:
        """Fitness and metrics (raw and calibrated Thompson fitness, noise-aware fitness, difference, standard error)
        from the measured segments."""
        raw = thompson_fitness(segments)
        cal = thompson_fitness(segments, self.k1, self.k2)
        na, diff, se = noise_aware(segments, self.k1, self.k2, self.z)
        f = na if self.fitness == "noise_aware" else cal
        return Score(f, {"thompson_raw": raw, "thompson_calibrated": cal, "noise_aware": na, "diff": diff, "se": se})

    def score_evaluation(self, stimulus, evaluation) -> Score:
        """Training score from the evaluation's segments."""
        return self.score_segments(evaluation.info["segments"])

    def heldout_evaluation(self, stimulus, evaluation) -> Score:
        """Held-out score from the evaluation's segments."""
        return self.score_segments(evaluation.info["segments"])

    def solved(self, heldout: Score) -> bool:
        """Solved if the noise-aware fitness is at least 0.5 and the levels differ by at least 0.8 (almost always
        high for one tone, low for the other)."""
        return heldout.metrics["noise_aware"] >= 0.5 and abs(heldout.metrics["diff"]) >= 0.8
