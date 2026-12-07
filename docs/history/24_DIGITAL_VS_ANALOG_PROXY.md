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

## Next
- C (boards allowed by the user): digital metrics of the best circuit, the confirmed knockouts and ~50 varied genomes
  on boards A–H; board-to-board spread of the frequency and of the knockout effects.
- Consider a fitness for future VarMax runs that is not an aliasing artefact (e.g. edge rate within a target band, or
  variance at several sampling rates).
