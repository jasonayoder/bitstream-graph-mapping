# Digital vs analog readout for the tone task — simulation (2026-11-28)

Script: `tone/readout_sim.py` (numpy, ~30 s). Question (user): how different will tone-discrimination
evolution be with the current digital readout vs the planned analog (RC/ADC) readout?

## Models (assumptions to verify on hardware)
- **Digital (current):** FPGA pin + trace = first-order low-pass τ = 1.5 ns (~100 MHz); RP2350 Schmitt
  input VT+ 1.85 V / VT− 1.35 V; sampled at 75 MHz **phase-locked to the tone** (PWM tone and PIO sampler
  share the crystal — true on our board), so every 500 ms segment repeats the same sample pattern.
- **Digital dithered (idea):** same, averaged over random sampling phases = a sampler not locked to the
  tone (e.g. a fractional PIO clock divider).
- **Analog (planned RC on ADC3):** true mean voltage (an RC preserves the mean); ADC noise 2 LSB rms per
  sample, 125k samples per segment; "bad analog" adds 1e-4 FS random drift between segments.
- Fitness: Thompson, |mean(1 kHz) − mean(10 kHz)| over 5 + 5 segments, k1 = k2 = 1.
Floors on fitness: analog ADC noise 8.7e-7; analog + drift 6.3e-5; digital locked = deterministic
quantisation, steps of 1.3e-4 per 10 kHz edge-sample (no averaging); dithered ~1e-6.

## Profiles (one tone period each; values = fraction of time high / mean voltage)
| Profile (stage) | digital locked 1k / 10k → fitness | dithered fitness | analog 1k / 10k → fitness | fitness ÷ floor (dig / analog / analog+drift) |
|---|---|---|---|---|
| P1 early: copy with rise/fall delays 8/3 ns | 0.5 / 0.5 → **0** | 5.1e-5 | 0.499995 / 0.499950 → 4.5e-5 | 0 / 52 / 0.7 |
| P2 early: 4 ns glitch per input edge | 0 / 0 → **0** | 3.8e-5 | 8e-6 / 8e-5 → 7.2e-5 | 0 / 82 / 1.1 |
| P2' early: runt glitch 1.5 V (sub-threshold) | 0 / 0 → **0** | **0** | 4e-6 / 3.6e-5 → 3.3e-5 | 0 / 37 / 0.5 |
| P3 600 MHz oscillation during 10 kHz | 0 / 0 → **0** | 0.36 | 0 / 0.5 → 0.5 | 0 / huge / huge |
| P3' same at 150 MHz (= 2 × sample rate) | 0 / 0 → **0** (aliased) | 0.5 | 0 / 0.5 → 0.5 | 0 / huge / huge |
| P4 middle: partial detector, clean edges | 0.68 / 0.050 → 0.630 | 0.630 | 0.68 / 0.050 → 0.630 | all ≫ 1 |
| P5 late: 3 ns glitches every 500 ns at 10 kHz | 1.0 / 0.0 → 1.000 | 0.994 | 1.0 / 0.006 → 0.994 | all ≫ 1 |
| P6 solved, clean | 1 / 0 → 1 | 1 | 1 / 0 → 1 | all ≫ 1 |

Mutation sweeps (how a gradually growing effect shows up):
- P1 delay asymmetry 0→40 ns: digital locked = **staircase** 0 (0-8 ns), 1.2e-4 (12-20), 2.4e-4 (24-36),
  3.6e-4 (40); analog = smooth line 3.6e-5 per 4 ns; dithered ≈ analog (with noise).
- P2 glitch width 0.5→12 ns: digital locked **0 up to 6 ns**, then 2.4e-4; analog linear (9e-6 per 0.5 ns);
  dithered sees ≥ 2 ns.

## Main factors and how big they are
1. **Size of early, frequency-dependent effects vs the digital step (~1.2e-4).** Early random circuits
   produce effects of 1e-5…1e-4 (ns timing shifts, short glitches). Digital locked reads exactly 0 for
   them → a flat landscape until an effect grows past ~13 ns; analog shows a smooth gradient 30-80×
   above its ADC noise. This is Thompson's "small incremental improvements" — the largest difference.
2. **Phase lock between sampler and tone/clock (digital).** No averaging → staircases and aliasing
   (P3' at exactly 2× the sample rate reads 0). Clocked FPGA designs share the same crystal, so this hits
   the clocked stepping stone too. **Cheap fix: dither / unlock the sampler** → recovers sub-sample
   resolution for every above-threshold timing effect (P1, P2, P3 become visible). Firmware-only.
3. **Sub-threshold amplitude** (runt pulses, very fast oscillations filtered by the pad): visible ONLY
   to analog (P2', P3 depending on pad bandwidth/thresholds, which are uncertain). Size: from ~3e-5
   (runts) up to 0.5 (an output that sits at mid-rail). Matters most for clockless (Thompson-like) circuits.
4. **Analog's own floor is drift, not ADC noise.** ADC noise averages to ~1e-6, but slow temperature /
   supply drift between segments (assumed 1e-4) makes the early-stage advantage only ~0.5-1× — i.e. the
   analog benefit for the tiniest effects depends on drift, which must be measured (repeat constant
   designs) and can be reduced (interleaving, reference segments, k1/k2 calibration, longer segments).
5. **Middle and late stages: both readouts agree** (P4-P6). Digital locked slightly *over*-rewards
   glitchy outputs (P5: 1.000 vs 0.994) because it misses short glitches, so the final clean-up of
   glitches (Thompson gen 2800-4100) gets weaker pressure.
6. **RC lag** (τ = 1 ms) costs ~0.2 % per tone switch; negligible. Raw ADC1 has none.

## Bottom line
- Clocked stepping stone (clean digital edges, like the hand-built detector): readout choice matters little.
- Clockless / Thompson-like evolution: the early phase is where digital (locked) is blind; dithered digital
  fixes the timing part cheaply; only analog sees sub-threshold effects; analog's benefit for the tiniest
  effects is limited by drift (to measure).

## Update 2026-11-28: dithering built and measured (docs/12)
Hardware confirms factor 2: locked readout gives 0/6.65/13.3/20 ns staircase readings that are
non-monotonic and jump between evaluations of the same circuit (random start phase); the dithered GPOUT
tone resolves edge pulses of 1.65-28 ns smoothly (~1.7 ns per LUT, repeatable within <1 ns).
