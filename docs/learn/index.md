# Learn: the ideas behind bgm, explained

**What this section is.** Short pages that explain one concept each, for students and anyone new to evolvable
hardware: the idea in plain words, a figure, a small worked example, where the concept appears in bgm (config keys,
code), and further reading. Reference pages such as [configs/README.md](../../configs/README.md) link here for the
background. Terms and codes are explained in the [glossary](../reference/glossary.md).

**First pages (for review; more follow):**

| Page | You will understand … |
|---|---|
| [Fabric modes](fabric-modes.md) | how a string of bits becomes a circuit on the FPGA: nodes, inputs, truth tables, registers, the five layouts |
| [Search algorithms](algorithms.md) | how evolution chooses which genomes to try next: ask/tell, the microbial GA, Thompson's GA, MAP-Elites, with pseudocode and papers |
| [The measurement path](measurement.md) | what happens to a genome on a real board, and how the two firmwares measure circuits (with timing diagrams) |

**Planned** (after your review of the first pages): hardware basics (the board, the FPGA, pins), encoding ideas (pin
gene, Gray code, clocked vs clockless, settling), tasks as timing diagrams, fitness ideas (balanced accuracy,
held-out tests, noise), behaviour space and descriptors, the evolvable-hardware background (Thompson and after).

**Reading path for a new student:** fabric modes → the measurement path → search algorithms → then the
[examples](../../examples/README.md) (run example 1 yourself) → the [architecture overview](../reference/architecture.md).

The figures are generated from bgm's code by `docs/learn/figures/make_figures.py`, so they stay true when the code
changes; every figure has a text description, and the text never relies on the figure alone.
