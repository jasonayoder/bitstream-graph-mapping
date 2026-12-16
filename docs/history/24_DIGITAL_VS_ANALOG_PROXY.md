# 24 Digital readout as a proxy for the analog readout (2026-12-06)

Question: can the digital readout of pin 27 (edge rate, duty; every board) stand in for the analog one (ADC1 variance =
VarMax fitness; only the wired board I) for cross-board tests? Tool: `tools/proxy_study.py` (offline / calib / report;
no AI agent). Full report and data: `results/2026-12-06_proxy_varmax/`.

## B Calibration with known square waves (board I, clocked counter bits, 1.5 kHz – 24 MHz, 45 frequencies)
![Calibration](../figures/proxy_calibration.png)

- **Digital edge counter: exact.** It counts rising edges and equals the frequency within 0.01 % at all 45 frequencies
  up to 24 MHz; duty 0.50 throughout (0.49–0.51 above 4 MHz). (So the evolved oscillator's 17,100 edges/ms = 17.1 MHz.)
- **Analog variance at 10 kS/s (the VarMax fitness): an aliasing comb.** It swings between 0 and the maximum (4,095)
  depending on how the frequency relates to the sampling rate: e.g. 15 kHz → 4,091, 30 kHz → 0.2, 37.5 kHz → 2,045.
  Above ≈ 500 kHz it reads ≈ 0–2 counts (the ADC cannot follow); the 250 kS/s variance behaves the same way a decade
  higher. 23 of 45 frequencies read < 5 counts although the pin toggles rail to rail.
- Caveat: these test signals are locked to the same crystal as the ADC, which makes the nulls exact; a free-running
  oscillator drifts through them and averages (the evolved 17 MHz oscillator reads ≈ 780 counts with 2.4 % scatter).
- The ADC mean equals duty × 3.3 V (1,652 mV) except where sampling locks to the signal (e.g. 1,103 mV at 250 kHz).

## A Offline, from existing data
- **A1 across 5,370 circuits of the evolution run:** 1,685 have no digital edges, and all but 11 of those have no
  analog variance either; every circuit with edges has analog variance > 5 counts. Edge rate alone ranks the analog
  fitness with ρ = 0.82 over all circuits but only 0.51 among the oscillating ones; a prediction from edge rate + duty
  (k-NN, cross-validated) reaches R² = 0.99, rank ρ = 0.90.
- **A2 across 179 knockouts (ablation):** both readouts agree on 97.2 % of the effect calls; no effect was seen by the
  analog readout alone; 5 were seen by the digital readout alone (the ≈ 1 % effects: the edge rate is ≈ 6× less noisy).
  For partial effects, 1 % of edge rate ≈ 0.7 % of analog variance.
- **A3 within one circuit (2,090 repeats):** run-to-run fluctuations of the two readouts are nearly unrelated
  (r = 0.21); scatter: analog 2.45 %, edge rate 0.42 %.

![Across circuits](../figures/proxy_across_circuits.png)

## Verdict (rule stated in the plan: ρ ≥ 0.9 and ≥ 90 % agreement)
Knockout effect calls: 97.2 % (meets). Rank correlation across circuits: 0.898 (just below). In words:
- **For "does this change alter the circuit's behaviour" (ablation, cross-board replication): yes** — the digital
  readout is the better instrument (exact frequency, 6× lower noise) and misses nothing the analog one saw.
- **For "what VarMax fitness would this circuit get": only roughly** — the analog fitness is not a monotonic function of
  anything digital, because it depends on how the oscillation aliases against the 10 kS/s sampling. That is a property
  of the VarMax fitness itself: it rewards frequencies near odd multiples of 5 kHz, not "more variation".
- Not covered by the digital readout: slow or partial-swing signals that never cross the logic threshold (11 of 5,370
  circuits had analog variance without any digital edge, up to 350 counts).

## C Cross-board comparison with the digital readout (2026-12-06/07, boards A–I)
Same bitstreams on all nine boards; `tools/ablation.py run … --digital-only` (edge rate + duty only: the ADC pin floats
on unwired boards) and `tools/proxy_study.py cross`. Data: `results/2026-12-07_cross_board/`; tables:
`tools/cross_board_knockouts.py`, `tools/cross_board_genomes.py`.

**The evolved oscillator runs on every board, at very different speeds:**

| Board | A | B | C | D | E | F | G | H | I (wired) |
|---|---|---|---|---|---|---|---|---|---|
| Frequency (MHz) | 17.55 | 11.89 | 5.58 | 12.74 | 19.87 | 16.42 | 11.96 | 16.95 | 17.30 |
| Run-to-run sd (%) | 0.20 | 0.22 | 1.03 | 0.62 | 0.20 | 0.25 | 0.41 | 0.35 | 0.23 |
| Duty | 0.53 | 0.54 | 0.57 | 0.55 | 0.54 | 0.55 | 0.57 | 0.54 | 0.72 |

(Board I's duty differs: its pin 27 carries the wire to the ADC pad.)

**Knockout effects replicate on all nine boards** (change of the edge rate in %, k = 10 per block):

| Knockout (class) | A | B | C | D | E | F | G | H | I |
|---|---|---|---|---|---|---|---|---|---|
| node (7,0) → 0 (core) | −100 | −100 | −100 | −100 | −100 | −100 | −100 | −100 | −100 |
| node (6,1) → 0 (dead) | −13.1 | −13.8 | −41.0 | −19.3 | −12.0 | −16.3 | −22.0 | −14.4 | −11.5 |
| (6,1) input A cut (dead) | −13.0 | −13.6 | −42.3 | −19.4 | −12.1 | −16.0 | −22.0 | −14.6 | −11.5 |
| node (5,1) → 1 (dead) | −11.8 | −11.3 | −36.4 | −17.8 | −10.8 | −14.6 | −20.3 | −13.1 | −10.0 |
| node (6,1) → 1 (dead) | −14.7 | −17.2 | −37.7 | −25.0 | −13.4 | −10.8 | −23.1 | −15.7 | −8.7 |
| (6,0) ignored input B cut (core node) | −9.7 | −7.8 | −25.1 | −13.7 | −8.8 | −12.2 | −16.7 | −11.4 | −8.1 |
| node (5,0) → 0 (dead) | −0.7 | −0.9 | −3.9 | +0.1 | −0.5 | −0.7 | −0.5 | −0.4 | −0.8 |
| node (5,0) → 1 (dead) | −0.5 | −1.2 | −3.4 | −0.3 | −0.5 | −0.4 | −0.6 | −0.4 | −0.8 |
| (5,0) input A cut (dead) | −0.6 | −1.2 | −2.4 | −0.5 | −0.6 | −0.3 | −0.3 | −0.2 | −0.6 |
| (6,1) input B cut (dead) | −0.5 | −0.5 | −1.6 | +0.2 | −0.6 | +0.0 | +0.7 | +0.1 | −0.9 |
| 4 dead negative controls | within ±0.5 on A, B, E–I; up to −0.8 on C and D | | | | | | | | |
| 4 unconnected nodes | within ±0.4 on A, B, E–I; up to ±1.2 on C and D | | | | | | | | |
| 2 shams per board | within ±0.22 (C: −0.38) | | | | | | | | |

- The five large effects are present with the same sign on **every** chip (−8 … −42 %): the dependence on logically
  irrelevant components is a property of the design on this FPGA type, not of one chip. The slower the board, the
  larger the effect (C: −41 %, E: −12 %).
- The ≈ 1 % effects of node (5,0) have the same sign on 8 of 9 boards; the (6,1) input-B effect does not replicate.
- Negative controls and unconnected nodes stay within the noise (boards C and D are noisier).

**50 varied genomes of the evolution run** (frequencies 5–40 MHz on board I; above the 24 MHz range of the calibration):
all 50 oscillate on all nine boards. A genome's frequency differs between boards with a coefficient of variation of
33 % (median; 22–52 %); relative to board I the boards run at 0.94 (A), 0.67 (B), **0.23 (C)**, 0.67 (D), 1.15 (E),
0.92 (F), 0.65 (G), 0.96 (H). The ranking of the genomes by frequency is largely preserved (rank correlation with
board I 0.73–0.95). Repeat measurements on one board differ by 0.3–2 % (C: 5.7 %).

Not answered here: VarMax fitness on other boards (needs a wired board), and why board C is 4× slower (supply?
temperature? silicon lot?) — worth a look before using it for timing-sensitive runs.

## Next
- Why board C is 4× slower; whether evolved timing-dependent circuits transfer between boards at all. (Later, journal
  33: only in 1–2-node loops; in rings of 8–64 nodes board C is ~5 % faster.)
- Consider a fitness for future VarMax runs that is not an aliasing artefact (e.g. edge rate within a target band, or
  variance at several sampling rates).
