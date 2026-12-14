# A map of oscillators: quality diversity on board I (2026-12-10)

**Question.** The [pulse-count runs](../2026-12-10_pulsecount/README.md) could not reach 1 MHz: evolution stayed with
fast, stable oscillators. Instead of searching for one frequency, can a quality-diversity search collect **steady
oscillators at every frequency** from 1 kHz to 40 MHz, of every size — a map that later searches can start from?

**Setup.** Board I, timed-analog-measurement firmware (then tone3) as a hardware-timed edge counter (5 × 200 ms
windows). Mode `twoin` 8×8, own/0 inputs, pin gene, no input, clockless. Task `oscillation`: objective =
**consistency** 1 / (1 + spread / 0.01), spread = max/min − 1 of the window frequencies (a steady oscillator → 1;
dead or slower than 1 kHz → −1, never archived). MAP-Elites over two behaviour descriptors: log10 mean frequency
(46 bins of 0.1 decade, 1 kHz – 40 MHz) × nodes wired into the output (16 bins) = 736 cells. Warm start from 153
historical circuits, one per cell, re-measured ([`qd_seed_pool.json`](qd_seed_pool.json)). Batch 32; 10,016 evaluations in 7.9 hours.
Config: [`config.yaml`](config.yaml) ([`configs/hw_oscillation_me_fabric8_noinput_clockless.yaml`](../../configs/hw_oscillation_me_fabric8_noinput_clockless.yaml)).

## Result
![The archive after training: 591 of 736 cells filled; above about 3 MHz most elites are steady (consistency 0.6–1.0), below it consistency is low; coverage and QD score rise over the 10,016 evaluations](archive_unvalidated.png)

| | |
|---|---|
| cells filled | **591 / 736 (80 %)** |
| QD score (sum of objectives) | 146 |
| best consistency | 0.97 |

Small circuits (1–3 nodes in the output cone) never oscillate below about 3 MHz.

**Validation.** The 388 elites with training consistency ≥ 0.034 (spread up to ~30 %) were measured again with longer
windows (10 × 500 ms; [`tools/studies/validate_archive.py`](../../tools/studies/validate_archive.py)):

![The archive after validation: colours are the re-measured consistency, arrows mark elites that moved to another cell; above about 3 MHz the map holds, below it most elites move and their consistency collapses](archive_validated.png)

| Training frequency | Elites | Moved to another cell | Median consistency, training → re-measured |
|---|---|---|---|
| 10–40 MHz | 95 | 6 | 0.90 → 0.69 |
| 3–10 MHz | 70 | 27 | 0.67 → 0.30 |
| 1–3 MHz | 26 | 19 | 0.08 → 0.03 |
| 100 kHz – 1 MHz | 49 | 38 | 0.12 → 0.04 |
| 1–100 kHz | 148 | 128 | 0.07 → 0.02 |

- **Above ~3 MHz the archive is real**: frequencies reproduce (median ratio 0.99) and nearly all steady elites stay
  steady; consistency values shrink because selection kept the luckiest of noisy measurements.
- **Below ~3 MHz the elites are erratic**: most land in another cell when re-measured, and only one steady (< 3 %
  spread) circuit remains between 100 kHz and 3 MHz. The low-frequency half of the map is stepping stones, not results.
- Closest to 1 MHz after validation: 1.9–2.5 MHz circuits with 4.5–6 % spread (ranks 139, 147, 154).
- **Two elites hung the firmware** during the long validation measurement (ranks 253 and 391); their genomes are kept
  here. That led to the [hang investigation](../2026-12-11_hang_repro/README.md) — the cause turned out to be the
  length of the result line, not the circuits.

**Conclusion.** Quality diversity maps the fast half of the space reliably; slow, steady oscillators are rare or absent
in this fabric without a clock. The validated mid-MHz elites are the starting points for a stepping-stone pulse-count
run toward 1 MHz. Full story: [journal 26 — pulse-count task, oscillation MAP-Elites](../../docs/history/26_PULSECOUNT_TASK.md).

## Files
| File | What |
|---|---|
| [`config.yaml`](config.yaml), [`summary.json`](summary.json) | configuration and final numbers (best genome, held-out of the best elite, health) |
| [`generations.jsonl`](generations.jsonl) | statistics per generation (cells, QD score, best objective) |
| [`archive_unvalidated.png`](archive_unvalidated.png) | the archive as trained, with coverage and QD score over time |
| [`archive_validated.png`](archive_validated.png) | the archive after re-measuring 388 elites (arrows: elite moved to another cell) |
| [`validated.json`](validated.json) | the validation measurements of the 388 elites |
| [`qd_seed_pool.json`](qd_seed_pool.json) | the warm-start pool: 153 historical circuits, one per cell |
| [`hang_elite_rank253.json`](hang_elite_rank253.json), [`hang_elite_rank391.json`](hang_elite_rank391.json) | the two genomes measured just before the firmware hangs |
