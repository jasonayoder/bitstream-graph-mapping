"""The genetic-algorithm family, built on DEAP's bit-string operators (decision 11 in docs/decisions/0001-bgm-v1.md).

All work on one population that improves over generations; they differ in how parents are chosen and who survives:

- ``thompson_ga``: generational GA after Thompson (1996): rank selection, one-point crossover, one elite.
- ``mu_plus_lambda``: (μ + λ): λ offspring, the μ best of parents and offspring survive.
- ``one_plus_lambda``: (1 + λ) with neutral drift: one parent, replaced by its best mutant if at least as fit.
- ``tournament_ga``: generational GA with tournament selection and elites.
- ``microbial``: Harvey's microbial GA on a ring: pairs compete, the loser copies genes from the winner.

"Flips" is the expected number of flipped bits per mutated genome (each bit flips with probability flips /
n_bits)."""

from __future__ import annotations

import statistics

from deap import tools

from bgm.algorithms.base import Algorithm, register_algorithm


def _mutate(g, flips, n):
    """A copy of genome ``g`` with each of its ``n`` bits flipped with probability ``flips / n`` (``flips`` expected
    flips)."""
    (g,) = tools.mutFlipBit(list(g), flips / n)
    return g


def _pop_stats(fit) -> dict:
    """Max, median and mean fitness of a population (for the progress statistics)."""
    return {"max": max(fit), "median": statistics.median(fit), "mean": statistics.fmean(fit)}


@register_algorithm("thompson_ga")
class ThompsonGA(Algorithm):
    """Generational GA after Thompson (1996), as in the legacy runs: linear rank selection (expected copies 2 for the
    best, 0 for the worst), one-point crossover (cxpb), bit-flip mutation (``flips`` expected per genome), one elite
    copied unchanged. ``reevaluate_elite``: the elite is evaluated again every generation (noisy hardware)."""

    def __init__(self, n_bits, seed=0, initial=None, pop=50, cxpb=0.7, flips=2.7, reevaluate_elite=True):
        """Population size ``pop``, crossover probability ``cxpb``, expected bit flips ``flips``, and whether the
        elite is re-evaluated each generation."""
        super().__init__(n_bits, seed, initial)
        self.pop_size, self.cxpb, self.flips, self.reeval = pop, cxpb, flips, reevaluate_elite
        self.pop: list[list[int]] = []
        self.fit: list[float] = []
        self._pending: list[list[int]] | None = None
        self._elite_fit = None

    def _rank_pick(self, R, ranked):
        """Linear rank selection: pick one genome from the fitness-sorted list with weight falling linearly from 2
        (best) to 0 (worst)."""
        n = len(ranked)
        w = [2.0 - 2.0 * r / (n - 1) for r in range(n)]
        x = R.random() * sum(w)
        for i, wi in enumerate(w):
            x -= wi
            if x <= 0:
                return ranked[i]
        return ranked[-1]

    def ask(self):
        """First call: the initial population. Then: the elite plus pop - 1 offspring (rank selection, one-point
        crossover on pairs, mutation); the elite is only included in the batch if it is re-evaluated."""
        with self.rand as R:
            if not self.pop:
                self._pending = self.initial_population(R, self.pop_size)
                return [list(g) for g in self._pending]
            order = sorted(range(len(self.pop)), key=lambda i: self.fit[i], reverse=True)
            ranked = [self.pop[i] for i in order]
            elite = list(ranked[0])
            self._elite_fit = self.fit[order[0]]
            off = [list(self._rank_pick(R, ranked)) for _ in range(self.pop_size - 1)]
            for i in range(0, len(off) - 1, 2):
                if R.random() < self.cxpb:
                    off[i], off[i + 1] = tools.cxOnePoint(off[i], off[i + 1])
            off = [_mutate(g, self.flips, self.n_bits) for g in off]
            self._pending = [elite] + off
        return [list(g) for g in (self._pending if self.reeval else self._pending[1:])]

    def _tell(self, genomes, fit, measures):
        """The evaluated batch becomes the population (with the elite's previous fitness if it was not re-evaluated)."""
        if not self.reeval and self.pop:
            fit = [self._elite_fit] + fit
        self.pop, self.fit = [list(g) for g in self._pending], fit

    def stats(self):
        """Base statistics plus the population's max, median and mean fitness."""
        return {**super().stats(), **(_pop_stats(self.fit) if self.fit else {})}


@register_algorithm("mu_plus_lambda")
class MuPlusLambda(Algorithm):
    """(mu + lambda): lambda offspring by crossover (cxpb, parents uniform from the population) or mutation; the
    mu best of parents + offspring survive (parents keep their fitness)."""

    def __init__(self, n_bits, seed=0, initial=None, mu=20, lambda_=40, cxpb=0.3, flips=2.0):
        """μ (``mu``, survivors), λ (``lambda_``, offspring per generation), crossover probability and expected bit
        flips."""
        super().__init__(n_bits, seed, initial)
        self.mu, self.lam, self.cxpb, self.flips = mu, lambda_, cxpb, flips
        self.pop: list[list[int]] = []
        self.fit: list[float] = []

    def ask(self):
        """First call: μ initial genomes. Then: λ offspring, each a uniformly chosen parent (two-point crossover with
        a second parent with probability ``cxpb``), mutated."""
        with self.rand as R:
            if not self.pop:
                return self.initial_population(R, self.mu)
            off = []
            for _ in range(self.lam):
                a = list(self.pop[R.randrange(self.mu)])
                if R.random() < self.cxpb:
                    b = list(self.pop[R.randrange(self.mu)])
                    a, _ = tools.cxTwoPoint(a, b)
                off.append(_mutate(a, self.flips, self.n_bits))
            return off

    def _tell(self, genomes, fit, measures):
        """Keep the μ best of parents and offspring (parents keep their earlier fitness)."""
        allg, allf = self.pop + [list(g) for g in genomes], self.fit + fit
        order = sorted(range(len(allg)), key=lambda i: allf[i], reverse=True)[: self.mu]
        self.pop, self.fit = [allg[i] for i in order], [allf[i] for i in order]

    def stats(self):
        """Base statistics plus the population's max, median and mean fitness."""
        return {**super().stats(), **(_pop_stats(self.fit) if self.fit else {})}


@register_algorithm("one_plus_lambda")
class OnePlusLambda(Algorithm):
    """(1 + lambda) with neutral drift: the best offspring replaces the parent if it is at least as fit."""

    def __init__(self, n_bits, seed=0, initial=None, lambda_=4, flips=2.0):
        """λ (``lambda_``, mutants per generation) and expected bit flips."""
        super().__init__(n_bits, seed, initial)
        self.lam, self.flips = lambda_, flips
        self.parent: list[int] | None = None
        self.pfit = float("-inf")

    def ask(self):
        """First call: one initial genome. Then: λ mutants of the parent."""
        with self.rand as R:
            if self.parent is None:
                return self.initial_population(R, 1)
            return [_mutate(self.parent, self.flips, self.n_bits) for _ in range(self.lam)]

    def _tell(self, genomes, fit, measures):
        """The best mutant replaces the parent if it is at least as fit (equal fitness also replaces: neutral drift
        lets the search wander across fitness plateaus)."""
        i = max(range(len(fit)), key=lambda j: fit[j])
        if self.parent is None or fit[i] >= self.pfit:
            self.parent, self.pfit = list(genomes[i]), fit[i]

    def stats(self):
        """Base statistics plus the parent's fitness."""
        return {**super().stats(), "parent": self.pfit}


@register_algorithm("tournament_ga")
class TournamentGA(Algorithm):
    """Generational GA: tournament selection (size k), crossover (cxpb, one_point|two_point|uniform), bit-flip
    mutation, ``elites`` best copied unchanged (not re-evaluated)."""

    def __init__(self, n_bits, seed=0, initial=None, pop=50, k=3, cxpb=0.5, flips=2.0, elites=1, crossover="two_point"):
        """Population size, tournament size ``k``, crossover probability and type, expected bit flips, number of
        elites."""
        super().__init__(n_bits, seed, initial)
        self.pop_size, self.k, self.cxpb, self.flips, self.elites = pop, k, cxpb, flips, elites
        self.cx = {"one_point": tools.cxOnePoint, "two_point": tools.cxTwoPoint}.get(crossover)
        self.crossover = crossover
        self.pop: list[list[int]] = []
        self.fit: list[float] = []
        self._kept: tuple = ([], [])

    def _tourn(self, R):
        """Tournament selection: the fittest of ``k`` uniformly drawn individuals."""
        best = None
        for _ in range(self.k):
            i = R.randrange(len(self.pop))
            if best is None or self.fit[i] > self.fit[best]:
                best = i
        return list(self.pop[best])

    def ask(self):
        """First call: the initial population. Then: offspring pairs from two tournaments each (crossover with
        probability ``cxpb``), mutated; the elites are kept aside, not re-evaluated."""
        with self.rand as R:
            if not self.pop:
                self._kept = ([], [])
                return self.initial_population(R, self.pop_size)
            order = sorted(range(len(self.pop)), key=lambda i: self.fit[i], reverse=True)[: self.elites]
            self._kept = ([list(self.pop[i]) for i in order], [self.fit[i] for i in order])
            off = []
            while len(off) < self.pop_size - self.elites:
                a, b = self._tourn(R), self._tourn(R)
                if R.random() < self.cxpb:
                    a, b = self.cx(a, b) if self.cx else tools.cxUniform(a, b, 0.5)
                off += [_mutate(a, self.flips, self.n_bits), _mutate(b, self.flips, self.n_bits)]
            return off[: self.pop_size - self.elites]

    def _tell(self, genomes, fit, measures):
        """New population = the kept elites (with their fitness) + the evaluated offspring."""
        self.pop = self._kept[0] + [list(g) for g in genomes]
        self.fit = self._kept[1] + fit

    def stats(self):
        """Base statistics plus the population's max, median and mean fitness."""
        return {**super().stats(), **(_pop_stats(self.fit) if self.fit else {})}


@register_algorithm("microbial")
class MicrobialGA(Algorithm):
    """Harvey's microbial GA on a ring: each generation pairs every individual at most once with a partner within
    ring distance ``radius``; the loser copies each locus of the winner with probability ``infection`` and is then
    mutated (``flips`` expected) and re-evaluated. Winners keep their fitness. (The user's suite: pop 32, ring,
    radius 2, infection 0.5, full generations.)"""

    def __init__(self, n_bits, seed=0, initial=None, pop=32, radius=2, infection=0.5, flips=2.0):
        """Population size, ring radius for partners, infection probability, expected bit flips."""
        super().__init__(n_bits, seed, initial)
        self.pop_size, self.radius, self.inf, self.flips = pop, radius, infection, flips
        self.pop: list[list[int]] = []
        self.fit: list[float] = []
        self._losers: list[int] = []

    def ask(self):
        """First call: the initial population. Then: pair every individual at most once with a partner within ring
        distance ``radius``; for each pair, the loser's replacement (genes copied from the winner with probability
        ``infection``, then mutated) goes into the batch."""
        with self.rand as R:
            if not self.pop:
                self._losers = []
                return self.initial_population(R, self.pop_size)
            n, used, pairs = self.pop_size, set(), []
            for a in R.sample(range(n), n):
                if a in used:
                    continue
                cand = [(a + d) % n for d in range(-self.radius, self.radius + 1) if d]
                cand = [b for b in cand if b not in used and b != a]
                if not cand:
                    continue
                b = R.choice(cand)
                used |= {a, b}
                pairs.append((a, b))
            self._losers, out = [], []
            for a, b in pairs:
                w, l_ = (a, b) if self.fit[a] >= self.fit[b] else (b, a)
                child = [self.pop[w][i] if R.random() < self.inf else self.pop[l_][i] for i in range(self.n_bits)]
                out.append(_mutate(child, self.flips, self.n_bits))
                self._losers.append(l_)
            return out

    def _tell(self, genomes, fit, measures):
        """First generation: the population with its fitness. Then: each evaluated child replaces the loser it came
        from; winners stay unchanged."""
        if not self.pop:
            self.pop, self.fit = [list(g) for g in genomes], fit
            return
        for i, g, f in zip(self._losers, genomes, fit):
            self.pop[i], self.fit[i] = list(g), f

    def stats(self):
        """Base statistics plus the population's max, median and mean fitness."""
        return {**super().stats(), **(_pop_stats(self.fit) if self.fit else {})}
