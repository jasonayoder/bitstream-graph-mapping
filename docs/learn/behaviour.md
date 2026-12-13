# Behaviour space and descriptors: many different good circuits

**In one sentence.** A *behaviour descriptor* is a number that says *how* a circuit behaves (fast or slow, small or
large), so that quality-diversity search can keep the best circuit of every kind instead of only the best overall.

## The idea
A genetic algorithm asks one question: which circuit scores highest? Quality diversity (QD) asks two: what kinds of
circuit exist, and which is the best of each kind? To make "kind" precise, each circuit gets a few **descriptors**,
measured or computed after its evaluation. The descriptors span a **behaviour space**; MAP-Elites divides it into
cells and keeps one elite per cell ([search algorithms](algorithms.md)).

Good descriptors are things we care about but do not want to optimise directly — the frequency of an oscillator, the
size of a circuit — so the archive becomes a map: "here is the steadiest oscillator at 2 MHz with 5 nodes".

## The descriptors bgm has

| Name | Range | What it measures | Needs |
|---|---|---|---|
| `log_freq` | 3.0 – 7.6 | log₁₀ of the output frequency in Hz (1 kHz – 40 MHz) | a frequency measurement |
| `log_spread` | −4 – 2 | log₁₀ of how much the frequency varies between measurement windows | a frequency measurement |
| `cone_size` | 1 – 16 | number of nodes wired into the output (dead branches included) | the genome only |
| `toggle_rate` | 0 – 1 | fraction of cycles on which the output changes | the output stream |
| `duty` | 0 – 1 | fraction of cycles with output 1 | the output stream |
| `registered_fraction` | 0 – 1 | fraction of nodes that are registered | the genome only |
| `active_fraction` | 0 – 1 | fraction of nodes the output depends on | the genome only |
| `active_registered_fraction` | 0 – 1 | fraction of the output's nodes that are registered | the genome only |
| `comb_loops` | 0 or 1 | 1 if the circuit has a combinational loop | the genome only |
| `node_activity` | 0 – 1 | mean toggle rate of all nodes | per-node traces (simulation only) |

*Genome-only* descriptors cost nothing to compute and do not depend on noisy measurements; *measured* ones describe
what the circuit actually does.

## A worked example: placing an oscillator in the map
The oscillator map of 10 December used two descriptors: `log_freq` in 46 bins of 0.1 decade (each bin is 26 % higher
in frequency than the one below) and `cone_size` in 16 bins, 46 × 16 = 736 cells. A circuit measured at 2.5 MHz with 5
nodes wired into its output:

- log₁₀(2,500,000) = 6.398 → (6.398 − 3.0) ÷ 0.1 = 33.98 → frequency bin **33** (bins numbered 0–45, rounding down);
- cone size 5 → the bin for **5 nodes** (one bin per size, 1–16).

It enters that cell if the cell is empty or if its *consistency* (how steady its frequency is) beats the elite
already there. After 10,016 evaluations on board I, 591 of the 736 cells were filled — see the archive figures and the
validation that followed in the [results](../../results/2026-12-10_qd_oscillation_boardI/README.md).

**Why `cone_size` and not the size of the working core?** The core size turned out to correlate strongly with how
unsteady an oscillator is (r = 0.75 on 4,213 hardware circuits), so it would have duplicated the objective; the cone
size (r = 0.34) adds a genuinely different axis.

## Where it appears in bgm
- In a config: `descriptors:` (names and bins) with `algorithm: {name: map_elites}`
  ([configs/README.md](../../configs/README.md)).
- Code: [`src/bgm/descriptors/registry.py`](../../src/bgm/descriptors/README.md) — every descriptor is a small function
  registered with its name and range; adding one is a few lines.
- Plotting an archive: `tools/analysis/plot_qd_archive.py` ([tools](../../tools/analysis/README.md)).

## Further reading
- J.-B. Mouret, J. Clune (2015), *Illuminating search spaces by mapping elites*, arXiv:1504.04909.
- J. K. Pugh, L. B. Soros, K. O. Stanley (2016), *Quality diversity: a new frontier for evolutionary computation*,
  Frontiers in Robotics and AI 3:40.
- Journals [18 — QD library research](../history/18_QD_LIBRARY_RESEARCH.md) and
  [26 — pulse-count task, oscillation MAP-Elites](../history/26_PULSECOUNT_TASK.md).
