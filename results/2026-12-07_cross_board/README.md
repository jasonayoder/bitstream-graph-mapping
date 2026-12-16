# The evolved oscillator and its knockouts on all nine boards (2026-12-06/07)

**Question.** The [ablation](../2026-12-06_ablation_varmax_auto/README.md) on board I found that logically "dead"
parts of the evolved oscillator change its speed. Is that a quirk of one chip, or a property of the design on this
FPGA type? And does an evolved circuit behave the same on other boards at all?

**Setup.** The same bitstreams on boards A–I, each through iCEFARM with the timed-analog-measurement firmware (then
tone2), read **digitally** (edge rate and duty — the ADC pin floats on boards without the analog wire; the
[proxy study](../2026-12-06_proxy_varmax/README.md) showed the digital readout is the better instrument for this).
Per board: the oscillator and its knockouts (k = 10 per block, between blocks of the original), 4 dead-node and 4
unconnected-node negative controls, 2 shams (`tools/studies/ablation.py run … --digital-only`); then 50 varied genomes
of the evolution run, each measured on every board (`tools/studies/proxy_study.py cross`).

## Result
![Table of knockout effects on the edge rate, knockouts × boards: the core knockout stops the oscillator everywhere; the five large dead-node effects appear on every board with the same sign (−8 to −42 %, largest on board C); the ≈ 1 % effects mostly replicate](cross_board_knockouts.png)

**The oscillator runs on every board, at very different speeds:**

| Board | A | B | C | D | E | F | G | H | I (wired) |
|---|---|---|---|---|---|---|---|---|---|
| Frequency (MHz) | 17.55 | 11.89 | 5.58 | 12.74 | 19.87 | 16.42 | 11.96 | 16.95 | 17.30 |
| Run-to-run sd (%) | 0.20 | 0.22 | 1.03 | 0.62 | 0.20 | 0.25 | 0.41 | 0.35 | 0.23 |

- **The five large knockout effects replicate on every chip**, with the same sign (−8 to −42 %): depending on
  logically irrelevant components is a property of the design on this FPGA type, not of one chip. The slower the
  board, the larger the effect (C: −41 %, E: −12 %).
- The ≈ 1 % effects of node (5,0) have the same sign on 8 of 9 boards; the (6,1) input-B effect does not replicate.
- Negative controls and unconnected nodes stay within the noise (±0.5 % on most boards; boards C and D are noisier);
  shams within ±0.22 % (C: −0.38 %).
- **50 varied genomes**: all oscillate on all nine boards; a genome's frequency differs between boards by 33 % (median
  coefficient of variation); relative to board I the boards run at 0.94 (A), 0.67 (B), **0.23 (C)**, 0.67 (D), 1.15
  (E), 0.92 (F), 0.65 (G), 0.96 (H); the ranking of genomes by frequency is largely preserved (rank correlation with
  board I 0.73–0.95).

**Conclusion.** The physical effects are real and general; the timing itself is board-specific — board C runs evolved
oscillators about 4× slower than the others (cause unknown; noted in [`lab/yatima/boards.yaml`](../../lab/yatima/boards.yaml)), so timing-sensitive
results should name their board and not be expected to transfer one to one. Full story:
[journal 24, part C — cross-board comparison](../../docs/history/24_DIGITAL_VS_ANALOG_PROXY.md). Later (2026-12-16): the
slowness is confined to very short feedback loops — in hand-built rings of 8–64 nodes board C is ~5 % faster than
the others ([results/2026-12-16_ring_oscillators](../2026-12-16_ring_oscillators/README.md)).

## Files
| File | What |
|---|---|
| [`cross_board_knockouts.png`](cross_board_knockouts.png), [`make_figure.py`](make_figure.py) | the figure above and the script that draws it from the per-board summaries |
| `abl_<serial>/` | one board's knockout run (board letters ↔ serials: [`lab/yatima/boards.yaml`](../../lab/yatima/boards.yaml)): plan, every evaluation, one summary row per knockout |
| [`knockouts.json`](knockouts.json) | the knockout set measured on every board |
| `cross_<serial>.json` | the 50 genomes measured on one board (edge rate, duty per repeat) |
| [`genomes.json`](genomes.json), [`genomes_summary.json`](genomes_summary.json) | the 50 genomes, and their frequencies and duty per board |
