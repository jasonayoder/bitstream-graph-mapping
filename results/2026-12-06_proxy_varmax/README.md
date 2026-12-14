# Can the digital readout stand in for the analog one? (2026-12-06)

**Question.** The VarMax fitness is the variance of the output voltage, measured by the ADC — only possible on
board I, the one board with the analog wire. Every board can measure the output *digitally*: its rising-edge rate
(frequency) and duty cycle. Is the digital readout good enough to replicate experiments on all nine boards?

**Setup.** [`tools/studies/proxy_study.py`](../../tools/studies/proxy_study.py) in three parts. **Calibration** on board I: 45 known square waves from
1.5 kHz to 24 MHz (counter bits of a clocked test circuit), each read both ways. **Offline** from existing data: the
5,370 evaluations of [VarMax run 1](../2026-12-05_hw_varmax_noinput_clockless/README.md) (both readouts recorded),
179 knockouts of the [ablation](../2026-12-06_ablation_varmax_auto/README.md), and 2,090 repeats of one circuit.
Decision rule stated beforehand: rank correlation ≥ 0.9 and ≥ 90 % agreement on knockout effects.

## Result
![Calibration with known square waves: the digital edge rate equals the true frequency at every one of 45 frequencies; the analog variance swings between 0 and its maximum depending on how the frequency aliases against the 10 kS/s sampling, and reads almost nothing above 500 kHz](calib.png)

- **The digital edge counter is exact**: within 0.01 % of the true frequency at all 45 frequencies up to 24 MHz.
- **The analog variance at 10 kS/s is an aliasing comb**: 15 kHz → 4,091 counts, 30 kHz → 0.2, 37.5 kHz → 2,045;
  above ≈ 500 kHz almost 0. 23 of 45 frequencies read < 5 counts although the pin toggles rail to rail.

![Across the 5,370 circuits of the evolution run: edge rate and duty cycle against the analog variance](a1.png)

| Test | Result |
|---|---|
| circuits without digital edges that still had analog variance | 11 of 1,685 (up to 350 counts: slow or partial-swing signals) |
| rank correlation, edge rate vs analog variance | 0.82 over all circuits, 0.51 among the oscillating ones |
| prediction from edge rate + duty (k-nearest neighbours, cross-validated) | R² = 0.99, rank correlation 0.90 |
| knockout effect calls, digital vs analog | **97.2 % agree**; none seen only by the analog readout; 5 (the ≈ 1 % effects) only by the digital one |
| noise within one circuit | analog 2.45 %, edge rate 0.42 % (6× quieter) |

**Conclusion.** For "does this change alter the circuit's behaviour" — ablation, cross-board replication — **yes**:
the digital readout is the better instrument (exact frequency, 6× lower noise) and misses nothing the analog one
saw. For "what VarMax fitness would this circuit get" only roughly: the VarMax fitness depends on how the oscillation
aliases against the sampling rate, so it rewards frequencies near odd multiples of 5 kHz rather than "more
variation" — a property of the fitness itself. The digital readout then carried the
[cross-board study](../2026-12-07_cross_board/README.md). Full story:
[journal 24 — digital readout as a proxy for the analog readout](../../docs/history/24_DIGITAL_VS_ANALOG_PROXY.md).

## Files
| File | What |
|---|---|
| [`report.md`](report.md) | the study's full report (all numbers of parts A1–A3 and B) |
| [`calib.png`](calib.png), [`calib.json`](calib.json) | the calibration figure and data (45 frequencies, both readouts) |
| [`a1.png`](a1.png) | the across-circuits figure |
| [`offline.json`](offline.json) | the numbers of the offline parts A1–A3 |
