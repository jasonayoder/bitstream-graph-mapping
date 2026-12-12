# bgm/algorithms — search algorithms

**What it does.** The algorithms decide which genomes to try next. They all follow the **ask/tell** pattern: `ask()`
returns a batch of genomes (lists of 0/1), `tell(genomes, fitnesses, measures)` hands back their scores. They never
evaluate anything themselves, so the same algorithm works with the simulator and with boards.

Two families:
- **Genetic algorithms** (built on DEAP): one population that gets fitter. `thompson_ga` (generational GA with rank
  selection, as in Thompson 1996), `microbial` (Harvey's microbial GA on a ring: steady, robust on noisy hardware),
  `tournament_ga`, `mu_plus_lambda`, `one_plus_lambda`.
- **Quality diversity** (built on pyribs): instead of one best circuit, keep the best circuit for each kind of
  behaviour, in an archive indexed by descriptors (see `descriptors/`). `map_elites` (a grid of behaviour cells),
  `cma_mae` (MAP-Elites with a soft acceptance threshold), `novelty` (novelty search), `dns` (dominated novelty search).

**Why it matters.** Which search works best on real, noisy hardware is one of the research questions; plug-in
algorithms make that comparison a change of one config line. Every algorithm keeps its own random state, so a run is
reproducible from its seed and can be checkpointed (the algorithm object is saved whole) and resumed exactly.

**How it connects.** Created by `scheduler.Runner` through `get_algorithm(name, n_bits=…, seed=…, initial=…)`; `n_bits`
comes from the mode, `initial` from `seed_genomes` / `seed_references` in the config. Parameters:
[`configs/README.md#algorithm`](../../../configs/README.md#algorithm).

| File | What it does |
|---|---|
| `base.py` | the `Algorithm` interface (ask/tell, best genome, statistics), the registry (`register_algorithm`, `get_algorithm`), `PrivateRandom` (a private random state per algorithm) |
| `ga.py` | the genetic algorithms: `ThompsonGA`, `MicrobialGA`, `TournamentGA`, `MuPlusLambda`, `OnePlusLambda` |
| `qd.py` | the quality-diversity algorithms: `MapElites`, `CmaMae`, `Novelty`, `DNS`, and `DeapBitEmitter` (makes new bit-string genomes from archive members by crossover and bit flips) |
| `__init__.py` | exports `get_algorithm`, `ALGORITHMS` |
