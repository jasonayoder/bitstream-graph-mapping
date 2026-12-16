# bgm/descriptors — behaviour measures for quality diversity

**What it does.** A descriptor turns one evaluated circuit into a number that describes *how* it behaves (not how
well): for example the output's toggle rate, its frequency on a log scale, or how many nodes are wired into the output.
Quality-diversity algorithms (`map_elites`, …) use one descriptor per archive axis and keep the best circuit in each
cell, so a run ends with a map of different working solutions instead of one.

| Descriptor | Range | Describes |
|---|---|---|
| `toggle_rate` | 0–1 | how often the sampled output changes |
| `duty` | 0–1 | fraction of time the output is 1 |
| `registered_fraction` | 0–1 | share of nodes that use their register (flip-flop) |
| `active_fraction`, `active_registered_fraction` | 0–1 | share of nodes wired into the output (and of those, registered) |
| `comb_loops` | 0 or 1 | whether the circuit has a combinational feedback loop (a loop without a register) |
| `node_activity` | 0–1 | how much the internal nodes toggle (simulation only: needs a trace) |
| `log_freq` | 3.0–7.6 | log10 of the output frequency in Hz (frequency tasks) |
| `log_spread` | −4–2 | log10 of the frequency spread over the measurement windows |
| `cone_size` | 0.5–16.5 | number of nodes wired into the output |
| `freq_bin_slow` | 0–34 | frequency bin, fine at the slow end (1–10 kHz in 0.05 decade … one bin above 3.16 MHz) |
| `freq_bin_slow56` | 0–56 | frequency bin, fine at 1–10 kHz (0.05 decade), 0.1 decade from 10 kHz to 40 MHz |
| `loop_tangle` | 0–8 | size of the output's loop tangle (largest strongly connected component of its cone), doubling bins |

**Why it matters.** Which behaviours an archive spreads over shapes what a QD run discovers; descriptors are plug-ins
so new ones can be added without touching the algorithms.

**How it connects.** Listed in the config (`descriptors: [log_freq, cone_size]`); `scheduler.Runner` builds a
`Context` per evaluation (the decoded phenotype, outputs, optional trace, task metrics) and calls `compute`, which
clamps each value into its declared range. Details: [`configs/README.md#descriptors`](../../../configs/README.md#descriptors).

| File | What it does |
|---|---|
| `registry.py` | `Descriptor`, `register_descriptor`, `get_descriptors`, `Context`, `compute`, and all built-in descriptors |
| `__init__.py` | exports the registry functions |
