# Search algorithms: which genomes to try next

**In one sentence.** An evolutionary algorithm keeps some genomes, tries variations of the good ones, and keeps
whatever does better; bgm offers a family of genetic algorithms (one best circuit) and quality-diversity algorithms
(many different good circuits).

## The idea: ask and tell
Every algorithm in bgm follows the same two-step rhythm. The algorithm never builds or measures a circuit itself —
the runner does that, in simulation or on a board — so any algorithm works with any task and any backend:

```mermaid
flowchart LR
    A["algorithm.ask()<br/>→ a batch of genomes"] --> B["runner: build and measure<br/>each circuit (sim or board)"]
    B --> C["task: a fitness<br/>for each circuit"]
    C --> D["algorithm.tell(genomes, fitness)<br/>→ update its population"]
    D --> A
```

Two operators make new genomes from old ones:

- **mutation** flips a few random bits (`flips` = the expected number of flipped bits per genome, e.g. 2 of 712);
- **crossover** builds a child from two parents, e.g. the first part of one and the rest of the other (one-point).

## Genetic algorithms: one population gets fitter
![A ring of 32 individuals; one (blue) has picked a partner within ring distance 2 (light blue); the loser (orange) receives genes from the winner](figures/microbial_ring.png)

**Microbial GA** (Harvey) — the default in our configs. Tournaments between neighbours on a ring:

```text
population: 32 genomes on a ring, each with its fitness
repeat every generation:
    pair individuals: each picks a partner at most `radius` (2) places away on the ring
    for each pair:
        winner, loser = the fitter one, the other one
        for each bit of the genome:
            with probability `infection` (0.5): loser's bit = winner's bit
        mutate the loser (`flips` expected bit flips)
        evaluate the loser again        # the winner keeps its fitness
```

Why it suits hardware: the winners are never thrown away and there is no global ranking, so one lucky noisy
measurement cannot take over the whole population at once; the ring keeps several lines of descent alive.

**Thompson's GA** (`thompson_ga`) — the generational GA of the 1996 experiment:

```text
repeat every generation:
    rank the population by fitness
    keep the best genome unchanged (the elite; re-measured each generation on noisy hardware)
    fill the rest by: pick parents with a rank-based chance (best ×2, worst ×0),
                      one-point crossover with probability `cxpb`, mutate
```

Also available: **tournament GA** (parents are the best of `k` randomly drawn genomes), **(μ + λ)** (λ offspring;
the μ best of parents and offspring survive) and **(1 + λ)** (one parent, λ mutants; a mutant at least as good
replaces it — "neutral drift" lets the search wander across plateaus of equal fitness).

## Quality diversity: many different good circuits
![A grid of behaviour cells, about half filled with coloured elites; one cell is highlighted: a new genome whose behaviour falls there enters if the cell is empty or replaces the elite if it is fitter](figures/map_elites.png)

Instead of one best circuit, keep the best circuit **for each kind of behaviour**. Two *behaviour descriptors*
(e.g. the output's frequency and the number of nodes wired to the output) span a grid; each cell keeps one elite.

**MAP-Elites** (Mouret and Clune):

```text
archive: a grid over the descriptors, every cell empty
repeat every generation:
    if the archive is empty: make random genomes
    else: pick elites at random from the archive; make children (crossover with probability `cxpb`, mutation)
    for each child:
        measure its fitness and its descriptors → which cell it falls in
        if that cell is empty or the child is fitter than its elite: the child becomes the cell's elite
```

The result is a *map*: which behaviours exist, and how good the best circuit of each is. Variants in bgm:
**CMA-MAE** (each cell's acceptance threshold rises gradually towards its best fitness), **novelty search**
(reward behaviour that is far from anything seen so far, no grid) and **dominated novelty search**.

## A worked example
Example 1 (`examples/01_sim_delay_line.yaml`) runs the microbial GA: 32 genomes, `radius: 2`, `infection: 0.5`,
`flips: 2.0`. The first generation evaluates all 32 genomes; after that each generation forms up to 16 pairs (14–16
in practice: an individual whose nearby partners are all taken sits out), so 14–16 losers are changed and
re-evaluated — the `batch` column of its `generations.jsonl`. Example 2 runs MAP-Elites over two descriptors
(`registered_fraction`, `toggle_rate`) with an 8×8 grid (`dims: [8, 8]`); its report shows how many of the 64 cells
are filled.

## Where it appears in bgm
- In a config: the `algorithm:` block (`name: microbial`, `params: {pop: 32, radius: 2, infection: 0.5, flips: 2.0}`)
  and, for quality diversity, `descriptors:` — every option in [configs/README.md](../../configs/README.md#algorithm).
- In the code: [`src/bgm/algorithms/`](../../src/bgm/algorithms/README.md) (`ga.py`, `qd.py`; the ask/tell
  interface in `base.py`); descriptors in [`src/bgm/descriptors/`](../../src/bgm/descriptors/README.md).

## Further reading
- I. Harvey (2011), *The Microbial Genetic Algorithm*, in Advances in Artificial Life (ECAL 2009), LNCS 5778,
  Springer.
- A. Thompson (1996), *An evolved circuit, intrinsic in silicon, entwined with physics*, Proc. ICES 1996, LNCS 1259.
- J.-B. Mouret and J. Clune (2015), *Illuminating search spaces by mapping elites*, arXiv:1504.04909.
- J. Lehman and K. O. Stanley (2011), *Abandoning objectives: evolution through the search for novelty alone*,
  Evolutionary Computation 19(2).
- M. C. Fontaine and S. Nikolaidis (2023), *Covariance Matrix Adaptation MAP-Annealing*, GECCO 2023.
- The libraries bgm builds on: DEAP (F.-A. Fortin et al., *DEAP: Evolutionary algorithms made easy*, JMLR 13, 2012)
  and pyribs (B. Tjanaka et al., *pyribs: A bare-bones Python library for quality diversity optimization*,
  GECCO 2023).
- In this repository: journal [18 — QD libraries and DEAP](../history/18_QD_LIBRARY_RESEARCH.md) (why these
  libraries), [21 — the task suite on hardware](../history/21_SUITE_ON_HARDWARE.md) (GA vs QD on a real task).
