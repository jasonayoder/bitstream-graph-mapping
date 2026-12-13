"""The digital task suite (docs/references/user/BENCHMARKS_task_suite_2026-12-01.md, section 3).

Clocked tasks, scored cycle by cycle on the clocked-digital-stream backend (or the simulator): ``delay-line``,
``seq-detect``, ``pulse-counter``, ``debounce`` and ``tone-discrim``. Each task fixes its own seed offsets,
episode counts, which cycles are scored and its fitness, following the suite's protocol. The random input streams
use Python's ``random.Random`` (the original C++ suite uses Numerical Recipes' ran1, so individual streams differ
while the protocol — distributions, seed offsets, episode counts, scored cycles, fitness — is the same). The
delay-line streams are identical to the legacy bgm pilot (tone/fabric.py)."""

from __future__ import annotations

import random

from bgm.tasks.base import Episode, Score, Task, balanced_accuracy, register_task, scored_pairs


def markov_stream(n, rnd, p_switch=0.25):
    """A random bit stream that switches value with probability ``p_switch`` per cycle (runs of equal bits, like a
    slowly changing signal)."""
    x = [int(rnd.random() < 0.5)]
    for _ in range(n - 1):
        x.append(1 - x[-1] if rnd.random() < p_switch else x[-1])
    return x


def bernoulli_stream(n, rnd, p=0.5):
    """A random bit stream of independent bits, each 1 with probability ``p``."""
    return [int(rnd.random() < p) for _ in range(n)]


@register_task("delay-line")
class DelayLine(Task):
    """Delay line: the output must equal the input ``d`` clock cycles earlier, output(t) = input(t - d). The first
    ``d`` cycles of an episode are not scored."""

    train_offset, heldout_seed = 104723, 2026111503

    def __init__(self, d: int = 8, train_episodes: int = 16, heldout_episodes: int = 64, cycles: int = 128):
        """``d``: delay in cycles (0-32); episode counts and length."""
        if not 0 <= d <= 32:
            raise ValueError("d in 0..32")
        self.d, self.ntr, self.nho, self.cycles = d, train_episodes, heldout_episodes, cycles

    def params(self):
        """{d}."""
        return {"d": self.d}

    def make_episodes(self, seed, split):
        """Episodes of Markov input streams with the delayed stream as target."""
        rnd = random.Random(seed)
        out = []
        for _ in range(self.ntr if split == "train" else self.nho):
            x = markov_stream(self.cycles, rnd)
            tgt = [x[t - self.d] if t >= self.d else 0 for t in range(self.cycles)]
            out.append(Episode(x, tgt, [t >= self.d for t in range(self.cycles)]))
        return out


@register_task("seq-detect")
class SeqDetect(Task):
    """Sequence detector: the output must be 1 exactly in the cycle in which the last ``len(pattern)`` input bits
    equal ``pattern`` (e.g. ``1101``)."""

    train_offset, heldout_seed = 104743, 2026111804

    def __init__(self, pattern: str = "1101", train_episodes: int = 32, heldout_episodes: int = 64, cycles: int = 128):
        """``pattern``: binary, starting with 1, length 2-8; episode counts and length."""
        pattern = str(pattern)
        if not (2 <= len(pattern) <= 8 and pattern[0] == "1" and set(pattern) <= {"0", "1"}):
            raise ValueError("pattern: binary, starts with 1, length 2..8")
        self.p, self.ntr, self.nho, self.cycles = pattern, train_episodes, heldout_episodes, cycles

    def params(self):
        """{pattern}."""
        return {"pattern": self.p}

    def make_episodes(self, seed, split):
        """Episodes of random input bits with the detection target (cycles before the pattern can be complete are not
        scored)."""
        rnd, L = random.Random(seed), len(self.p)
        pat = [int(c) for c in self.p]
        out = []
        for _ in range(self.ntr if split == "train" else self.nho):
            x = bernoulli_stream(self.cycles, rnd)
            tgt = [int(t >= L - 1 and x[t - L + 1 : t + 1] == pat) for t in range(self.cycles)]
            out.append(Episode(x, tgt, [t >= L - 1 for t in range(self.cycles)]))
        return out


@register_task("pulse-counter")
class PulseCounter(Task):
    """Target: bit k of the number of 1s since reset (current cycle included).
    ``reset="stream"`` (default): the count runs from the start of the stream (episodes are played back to back after
    one zero start - the only option on hardware); ``reset="episode"``: registers return to zero at every episode
    (the user's suite; sim backend only, step model). Selection fitness: ``scoring="joint"`` (per-node traces: sim)
    or ``"pin"`` (hardware: decision 10, pin-only scoring on hardware)."""

    train_offset, heldout_seed = 130363, 2026111504

    def __init__(
        self,
        k: int = 2,
        scoring: str = "auto",
        reset: str = "stream",
        train_episodes: int = 16,
        heldout_episodes: int = 64,
        cycles: int = 128,
    ):
        """``k``: which bit of the count is the output (0-5); ``scoring``; ``reset``; episode counts and length."""
        if not 0 <= k <= 5 or scoring not in ("auto", "joint", "pin") or reset not in ("stream", "episode"):
            raise ValueError("k in 0..5, scoring auto|joint|pin, reset stream|episode")
        self.k, self.scoring, self.reset = k, scoring, reset
        self.ntr, self.nho, self.cycles = train_episodes, heldout_episodes, cycles

    def params(self):
        """{k, scoring, reset}."""
        return {"k": self.k, "scoring": self.scoring, "reset": self.reset}

    def make_episodes(self, seed, split):
        """Episodes of random input bits; the target is bit ``k`` of the running count of 1s (reset per episode only
        with ``reset='episode'``). The counts are kept in ``meta`` for joint scoring."""
        rnd = random.Random(seed)
        out, c = [], 0
        for _ in range(self.ntr if split == "train" else self.nho):
            x = bernoulli_stream(self.cycles, rnd)
            if self.reset == "episode":
                c = 0
            q = []
            for b in x:
                c += b
                q.append(c)
            tgt = [(v >> self.k) & 1 for v in q]
            out.append(Episode(x, tgt, [True] * self.cycles, {"count": q, "reset": self.reset == "episode"}))
        return out

    def score(self, episodes, outs, trace=None):
        """``pin`` scoring: balanced accuracy of the output. ``joint`` scoring (simulator only): half that, half the
        mean over the counter stages j = 0..k of the best balanced accuracy any internal node reaches on count bit
        j — rewarding circuits that already contain the lower counter stages."""
        pin = balanced_accuracy(scored_pairs(episodes, outs))
        if self.scoring == "pin" or (self.scoring == "auto" and trace is None):
            return Score(pin, {"balanced_accuracy": pin, "scoring": "pin"})
        if trace is None:
            raise ValueError("joint scoring needs per-node traces (sim backend)")
        counts = [c for ep in episodes for c in ep.meta["count"]]
        nn = len(trace[0])
        stage = []
        for j in range(self.k + 1):
            qj = [(c >> j) & 1 for c in counts]
            stage.append(max(balanced_accuracy(zip(qj, (row[i] for row in trace))) for i in range(nn)))
        f = 0.5 * pin + 0.5 * sum(stage) / (self.k + 1)
        return Score(f, {"balanced_accuracy": pin, "stage_ba": stage, "scoring": "joint"})


@register_task("debounce")
class Debounce(Task):
    """Debouncer (glitch filter): the output follows the input only after the input has kept a new value for ``m``
    cycles; shorter glitches are ignored. Cycles before the first stable value are not scored."""

    train_offset, heldout_seed = 104759, 2026112701

    def __init__(self, m: int = 2, train_episodes: int = 16, heldout_episodes: int = 64, cycles: int = 128):
        """``m``: cycles a value must be stable (2-8); episode counts and length."""
        if not 2 <= m <= 8:
            raise ValueError("m in 2..8")
        self.m, self.ntr, self.nho, self.cycles = m, train_episodes, heldout_episodes, cycles

    def params(self):
        """{m}."""
        return {"m": self.m}

    def stream(self, rnd):
        """A random input with real level changes (probability 0.08 per cycle) and glitches shorter than ``m`` cycles
        (probability 0.15)."""
        level = int(rnd.random() < 0.5)
        x, glitch = [level], 0
        for _ in range(self.cycles - 1):
            if glitch > 0:
                glitch -= 1
                x.append(1 - level)
                continue
            if rnd.random() < 0.08:
                level = 1 - level
                x.append(level)
            elif rnd.random() < 0.15:
                glitch = rnd.randint(1, self.m - 1) - 1  # this cycle + the remaining ones
                x.append(1 - level)
            else:
                x.append(level)
        return x

    def make_episodes(self, seed, split):
        """Episodes of glitchy streams with the debounced level as target."""
        rnd = random.Random(seed)
        out = []
        for _ in range(self.ntr if split == "train" else self.nho):
            x = self.stream(rnd)
            y, run, prev, valid = [], 0, None, False
            state = 0
            mask = []
            for b in x:
                run = run + 1 if b == prev else 1
                prev = b
                if run >= self.m:
                    state, valid = b, True
                y.append(state)
                mask.append(valid)
            out.append(Episode(x, y, mask))
        return out


@register_task("tone-discrim")
class ToneDiscrim(Task):
    """Square waves of period T in {2, 4, 8, 16}; high iff T == target. 96-cycle presentations, cycles 0-31 warm-up.
    Training: every phase of every period (30 presentations; zero start, so the two panel states coincide)."""

    train_offset, heldout_seed = 7919, 2026111502
    PERIODS = (2, 4, 8, 16)

    def __init__(self, target: int = 8, cycles: int = 96, warmup: int = 32, heldout_per_period: int = 16):
        """``target``: the period to detect (2, 4, 8 or 16 cycles); presentation length, warm-up, held-out
        presentations per period."""
        if target not in self.PERIODS:
            raise ValueError("target period in 2, 4, 8, 16")
        self.target, self.cycles, self.warmup, self.nho = target, cycles, warmup, heldout_per_period

    def params(self):
        """{target}."""
        return {"target": self.target}

    def wave(self, T, phi):
        """A square wave of period ``T`` cycles, shifted by phase ``phi``."""
        return [((t + phi) // (T // 2)) % 2 for t in range(self.cycles)]

    def make_episodes(self, seed, split):
        """One episode per presentation: every phase of every period for training, ``heldout_per_period`` phases per
        period for held-out; target 1 for the target period, else 0."""
        out = []
        for T in self.PERIODS:
            phases = range(T) if split == "train" else [i % T for i in range(self.nho)]
            for phi in phases:
                y = int(T == self.target)
                out.append(
                    Episode(
                        self.wave(T, phi), [y] * self.cycles, [t >= self.warmup for t in range(self.cycles)], {"T": T}
                    )
                )
        return out

    def score(self, episodes, outs, trace=None):
        """Fitness = half the mean output during the target period + half (1 - mean output during the other periods),
        so a constant output scores 0.5; balanced accuracy and the per-period means are recorded."""
        k, mean = 0, {T: [] for T in self.PERIODS}
        for ep in episodes:
            o = outs[k : k + len(ep.inputs)]
            k += len(ep.inputs)
            sc = [o[t] for t in range(len(o)) if ep.mask[t]]
            mean[ep.meta["T"]].append(sum(sc) / len(sc))
        m = {T: sum(v) / len(v) for T, v in mean.items()}
        dis = [m[T] for T in self.PERIODS if T != self.target]
        f = 0.5 * m[self.target] + 0.5 * (1 - sum(dis) / len(dis))
        ba = balanced_accuracy(scored_pairs(episodes, outs))
        return Score(f, {"balanced_accuracy": ba, "period_means": m})
