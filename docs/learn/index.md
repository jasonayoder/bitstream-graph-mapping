# Learn: the ideas behind bgm, explained

**What this section is.** Short pages that explain one concept each, for students and anyone new to evolvable
hardware: the idea in plain words, a figure, a small worked example, where the concept appears in bgm (config keys,
code), and further reading. Reference pages such as [configs/README.md](../../configs/README.md) link here for the
background. Terms and codes are explained in the [glossary](../reference/glossary.md).

| Page | You will understand … |
|---|---|
| [Hardware basics](hardware.md) | the board, the FPGA's tiles, and the three pins every experiment uses |
| [Fabric modes](fabric-modes.md) | how a string of bits becomes a circuit on the FPGA: nodes, inputs, truth tables, registers, the five layouts |
| [Search algorithms](algorithms.md) | how evolution chooses which genomes to try next: ask/tell, the microbial GA, Thompson's GA, MAP-Elites, with pseudocode and papers |
| [The measurement path](measurement.md) | what happens to a genome on a real board, and how the two firmwares measure circuits (with timing diagrams) |
| [Encoding ideas](encoding.md) | the pin gene and Gray code, clamped input, clocked vs clockless circuits, settling loops |
| [Tasks as timing diagrams](tasks.md) | what each digital task asks for, training vs held-out episodes |
| [Fitness ideas](fitness.md) | balanced accuracy, held-out tests, and why noisy measurements must be repeated |
| [Behaviour space](behaviour.md) | behaviour descriptors and how quality diversity places circuits in a map |
| [Background](background.md) | evolvable hardware from Thompson's 1996 experiment to this project |

**Reading path for a new student:** background → hardware basics → fabric modes → encoding ideas → tasks → fitness
ideas → the measurement path → search algorithms → behaviour space → then the
[examples](../../examples/README.md) (run example 1 yourself) → the [architecture overview](../reference/architecture.md).

The figures are generated from bgm's code by `docs/learn/figures/make_figures.py`, so they stay true when the code
changes; every figure has a text description, and the text never relies on the figure alone.
