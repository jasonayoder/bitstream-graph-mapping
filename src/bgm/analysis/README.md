# bgm/analysis — studying evolved circuits after a run

**What it does.** Tools to understand *how* an evolved circuit works. The main one is **ablation**: knock out one part
at a time (force a node's output to a constant, or cut one of its input connections), measure the circuit again, and
test statistically whether the behaviour changed. Nodes are also classified from the genome alone: `core` (the output
logically depends on it), `dead` (wired towards the output but without logical effect) and `unconnected`.

**Why it matters.** Evolved hardware circuits famously use parts that look irrelevant (Thompson's tone discriminator
needed cells that were not connected to the output). Ablation measures which parts matter on the real chip, and
"sham" knockouts (changes that should have no effect) control for measurement noise.

**How it connects.** Used by the ablation study tools in `tools/studies/` on genomes from finished runs; measures
through the same backends as a run (`varmax`, timed-analog-measurement, clocked-digital-stream), with the usual
bitstream safety checks.

| File | What it does |
|---|---|
| `ablation.py` | node classification, knockout construction (`twoin` and `thompson` modes), measurers per backend, statistics (permutation test, Benjamini-Hochberg correction for many tests), `analyze` |
| `__init__.py` | package marker |
