# Stage 7 log: first evolution (Thompson-cell mode) — issues, fixes, lessons for later modes

Started 2026-11-29 22:57. Configuration: docs/07 (stage 7 rows), mode details: docs/13 (mode 5).
Code: `tone/thompson.py` (genome, template, cell model), `tone/thompson_check.py` (offline checks,
report `THOMPSON_CHECK.md`), `tone/evolve.py` (DEAP loop), `tone/thompson_hw_controls.py`.

## Design as built
- Genome: 19 bits/cell (18 Thompson-level + register bit), 10 × 10 → 1,900 bits, raster order (left→right,
  bottom→top, as Thompson). Function unit modelled on the XC6200: F = Y2 if X1 else Y3, X1–X3 ∈ {N,S,E,W},
  Y2 ∈ {X2, ¬X2, 0, 1}, Y3 likewise (any 2-input function or a 2:1 mux). Outputs: F or one of the other
  three faces, then a fixed inversion (template option `inv`, default on: Thompson's "via an inversion").
- Roles: F = LC0, N/S/E/W-out = LC1–4; input buffer = LC6 in the input cell's tile.
- Placement: x 9–18, y 21–30. Input = pin 26 → LC6 @ (15,30) (cell u=6, top edge) via 4 switches, feeding
  that cell's N face; output = N-out LC1 @ (18,30) → pin 27 via 2 switches.
- Routing is a fixed template; a candidate only rewrites LUT and DFF bits (no routing per candidate).

## Issues found and fixed (keep for future modes)
1. **Pin 26 reaches only tiles (17..19, 30) directly.** An input cell further left needs a span route.
   Solution: a spare LC in the input tile is an input buffer (one LUT delay), routed collateral-free by
   `designs.route_from_pin`; its output feeds the cell's N face like any neighbour. Reusable for any mode.
2. **Per-candidate .asc must keep the `.comment` line** that `span_route.finish` inserts, or the .bin is
   4 bytes short (104,086 vs 104,090) and the interlock (S3/S4 size check) correctly refuses it.
   `thompson.write_bin` now inserts it.
3. **`icebox_colbuf -f` writes no output file when nothing needs fixing** ("No errors found"). Check
   invariance with `icebox_colbuf -c` and the message instead of diffing an output file.
4. **`graph_asc.decompile` asserts that every LC input comes from an LC output**; an input fed from an
   IO pin through spans crashes it. `thompson_check.decompile_ext` labels such inputs "ext". Consider
   moving this into graph_asc for all modes.
5. **Reporting bug (mine):** the test table folded interlock failures into the "sim mismatch" column,
   which hid the real cause (issue 2) for one iteration. Report each check separately.
6. **RP2350 temperature is not reported by the `tone` firmware** (decision 13 wanted it in the log).
   Needs a firmware change (user go-ahead) — not logged for now.
7. **Reserving right after a reservation ends returns `False`** (the device is not yet "available").
   `evolve.py` now retries every 10 s (up to 20 times); `health_check.sh` already polls the database.
8. **A killed run leaves its iCEFARM reservation active** (atexit does not run on SIGTERM/SIGKILL; the
   reservation then holds the board for 1 h). Fixed: SIGTERM → sys.exit so `client.stop()` runs. A stale
   reservation can be ended with `BaseAPI(url, <same client name>, logger).end([serial])`.
9. **Background tasks in this session are capped at 2 h**, so the overnight run is started detached
   (`setsid nohup tone/overnight_r1.sh &`) and monitored from the log files.

## Findings during run r1
- **Generation 0 is flat:** 48/50 random genomes give a constant output, 2 copy the input; all fitness
  values are at the noise floor (≈2e-6). Selection is drift until a frequency-dependent output appears.
  Thompson's first generations were also near zero, but his analogue integrator gave a graded signal.
- **Likely first gradient with the digital readout:** edge-pulse circuits (input XOR delayed input) have a
  high fraction ≈ 2·delay·f, larger at 10 kHz; a few ns of LUT delay → ~1e-5..1e-4, above the noise
  thanks to the dithered (0.8 ns) readout. Watch for fitness rising from ~1e-5.
- **Most random genomes contain oscillating combinational loops** (cell model, 300 genomes: 89 % never
  settle, 10 % constant, <1 % copy). On hardware these are ring oscillators somewhere in the grid that
  mostly do not reach the output. Expect extra power draw; health checks run between chunks.
- Timing: 323 s per generation of 50 (≈6.5 s per evaluation incl. verification and loading).
- **Clocked population drifts to clock-driven oscillators early** (gen 1–2: best individuals toggle at
  ~7.6 MHz, ~3.79 M edges per 500 ms segment, duty 0.6526 for both tones). Their "fitness" ~7–8e-5 is
  readout noise on a fast oscillating output, not discrimination: **noise floor ≈1e-4 for oscillating
  outputs vs ≈2e-6 for constant ones.** Re-evaluating every individual each generation (decision 12)
  keeps such lucky scores from persisting; a real detector must clear ~1e-4 consistently.
10. **iCEFARM reservations expire after 1 hour.** Run r1 lost its reservation at 00:16 (reserved 23:16);
    the next evaluation raised "Serials cannot be empty", evolve logged ANOMALY and stopped with the
    checkpoint intact, and the overnight script ran a health check and halted, as designed. Fixed:
    `client.extend([serial])` before every generation (anomaly if it fails); verified: extend sets the end
    to now + 1 h. Any long-running client
    (other modes too) must extend, or register icefarm's `ReservationExtender` event handler.
- **Noise bias in Thompson's fitness with the digital readout (important).** Fitness = |H_1k − H_10k| is
  always ≥ 0, so measurement noise counts as fitness, and it is not equal for all "null" circuits:
  constant-low = exactly 0; constant-high ≈ 2–3e-6 (high time rounds a hair above the duration);
  input copy ≈ 5e-5 (hardware controls); fast oscillators ≈ 1e-4..4e-4 (drift between segments).
  Result in r1: the clockless population drifted to 49–50/50 constant-high outputs by gen 3–10, the
  clocked one to ~10 MHz oscillators — selection follows the noise floor, not discrimination.
  Not changed mid-run (comparability). Options for the user:
  (a) dead-band: fitness' = max(0, fitness − floor) with floor ≈ 2e-4 (all null circuits tie at 0);
  (b) correct the rounding (use high_ns, clamp H to [0,1]) — removes the constant-high bias only;
  (c) noise-aware fitness: score = mean over segments of the tone difference minus k × its standard
      error across segments (a consistent difference beats a noisy one);
  (d) keep Thompson's raw fitness (faithful), accept drift, and run far longer (his runs: 5,000 gens);
  (e) add the analogue readout (ADC integrator, needs the site-visit wiring) for a graded signal.
- **A real (tiny) discriminator appeared and was lost to noise.** Clocked gen 12, individual 22: input
  copy whose high pulses are ~25 ns short every period (≈ one 48 MHz clock + gate delay, i.e. a register
  delays one edge) → high fraction 0.5 − 25 ns·f: 0.49975 at 10 kHz vs 0.50000 at 1 kHz, identical on
  all 10 segments (difference 2.5e-4, standard error 8e-6). Raw Thompson fitness ranked it only 8th
  (fast oscillators' noise scored up to 4e-4) and it did not survive. Re-scoring all 1,350 logged
  evaluations: raw > 1e-5 for 469; dead-band (a, floor 2e-4) > 0 for 56; **noise-aware (c, raw − 2·SE)
  ranks this individual first**. Recommendation for the next run: option (c), keeping raw Thompson
  fitness in the log for comparison.
- **Clocked gens 13–16: oscillators with a larger tone difference** (≈10 MHz, duty ≈0.47; raw 5–9e-4,
  between-segment SE 1–3e-4; 5–9 individuals per generation with raw − 2·SE > 1e-4). Either duty drift
  that happens to correlate with the tone order, or a real coupling effect (10× more input edges at
  10 kHz nudging the oscillator duty, Thompson-style physics). To be settled by re-testing the best
  bitstreams with repeats and fresh sequences after the run.
- **Clocked gen 25: best 0.0024 — probably drift aligned with a block-shaped sequence.** Sequence
  AAABBBBBAA; the ~10 MHz oscillator's duty is higher in the middle (B) block and declines through it
  (0.4728 → 0.4705), A at both ends ≈0.470. Policy C's random order allows such blocks, so any slow drift
  (warm-up after configuration, temperature) can score. A new sequence every generation keeps it from
  persisting; the post-run repeat test decides. Consider a sequence policy that balances position
  (e.g. ABBA-type counterbalancing) or detrending within an evaluation.

## Run r1 results (2026-11-29 23:16 → 2026-11-30 05:54)
- 72 generations (36 clocked, 36 clockless) × 50 = 3,600 hardware evaluations, 323 s per generation;
  3 chunks with a health check after each (all PASS); one interruption (reservation expiry, issue 10).
  Report: `build/evolve/r1/report.md`, `fitness.png`; all genomes/segments in `gens.jsonl`.
- Best raw fitness: clocked 0.0044 (gen 27), last-5 mean of best 0.0022; clockless 0.0006, last-5 0.0005.
  Both curves rise steadily (clocked mean 0 → 4–7e-4).
- **Confirmation (tone/evolve_confirm.py, 4 repeats × fresh sequences): none of the top 3 clocked or top 3
  clockless genomes discriminates** — the sign of H_1k − H_10k flips between repeats, spread 3–5e-4 ≈ the
  "signal". The wire control is the only consistent one: +4.6e-5 ± 1.3e-5 every repeat (a small systematic
  rise/fall edge asymmetry of the input path, ≈5 ns).
- **Interpretation: evolution selected for noise.** Thompson's |H_1k − H_10k| rewards variance: a noisier
  output has a larger expected absolute difference, so fitness "improves" by evolving fast oscillators
  with more segment-to-segment drift (and drift that lines up with block-shaped sequences). In ~36
  generations no frequency-dependent circuit was established (one appeared at clocked gen 12 and was
  lost, see above). Thompson needed ~220 generations for a copying circuit and ~4,100 for success, with an
  analogue integrator that gives graded signal; our digital readout makes the null circuits' noise the
  dominant selection signal.
- **Recommendations for the next run** (user to decide): noise-aware fitness (option c) or a dead-band;
  counterbalanced sequences (e.g. ABBA/BAAB per evaluation) or detrending; keep raw Thompson fitness in the
  log; longer runs; optionally re-evaluate the elite with a second sequence before it is kept.

## Process lessons (for every future mode / run)
- Check reservation lifetime and extension for any run > 1 h (issue 10); release reservations on every exit
  path (issue 8); retry reservation after a previous one ends (issue 7).
- `pkill -f <pattern>` inside a shell whose command line contains the pattern kills that shell (twice
  tonight, no harm done); use `pgrep`-and-check or a PID file instead.
- Verifying every bitstream costs 3.4 s; a 3-worker pool keeps it at ~1 s/candidate (decision kept: no
  bitstream is sent unverified; the firmware interlock checks again).
- matplotlib is not in `.venv312`; `tone/evolve_report.py` runs with the system `python3`.

## Fitness vs Thompson's eqn. 1 (checked against the page image, 2026-11-30)
- Thompson: fitness = (1/10)·|k1·Σ_{1 kHz} i_t − k2·Σ_{10 kHz} i_t|, k1 = 1/30730.746, k2 = 1/30527.973,
  i_t = analogue integrator reading over test tone t (reset each tone). **Absolute value: yes, same as ours.**
- Ours: |mean_1k(H) − mean_10k(H)| with H = high time / duration. For 5 tones per group this is exactly
  2 × Thompson's form with normalised i_t — a constant factor, same ranking. (The fitness.py docstring said
  1/5; corrected to 1/10.)
- **Difference: calibration.** Thompson tuned k1/k2 (0.66 % apart) so an input-copy circuit scores 0,
  because otherwise "small frequency-sensitive effects in the integration of the square-waves were found to
  make these useless circuits an inescapable local optimum". We ran with k1 = k2 = 1; the wire control
  shows exactly such an effect (+4.6e-5, consistent). `fitness.calibrate()` exists and should be applied
  from a measured wire for run r2.
- Thompson also notes that earlier experiments whose evaluation "only paid attention to whether the output
  voltage was above or below the logic threshold, met with failure" and that the evaluation must allow
  "very small incremental improvements" — consistent with r1: our digital high-time readout is graded in
  time but not in voltage, and its noise dominated selection.

## Calibration test (2026-11-30 08:2x, `tone/calibrate_wire.py`, health checks before/after PASS)
- Wire genome, 6 sequences per clock mode → k1/k2 (stored in `tone/calibration.json`):
  clk on k1 = 1.00000044, k2 = 1.00006780; clk off k1 = 0.99999924, k2 = 1.00007447 (k1/k2 − 1 ≈ −7e-5;
  Thompson's were 0.66 % apart because of his analogue integrator).
- Held-out test, 3 fresh sequences per clock mode (raw → calibrated):
  wire 4–5e-5 → 0.3–2e-5 (zeroed within noise); **inverted wire 3–6e-5 → 7–9e-5; constant-high ~1e-6 →
  7e-5**; constant-low 0 → 0.
- **Meaning:** multiplicative calibration cancels the copy's edge asymmetry but doubles the inverted copy's
  (opposite sign) and gives every constant-high output |k1 − k2| ≈ 7e-5. It reshuffles the null circuits
  rather than removing them — Thompson saw the same: his best gen-0 individuals "produced a constant +5V
  output at all times". The calibrated pilot (`build/evolve/calpilot`, pop 4) shows it live: constant-high
  individuals 1e-6 raw → 6.7e-5 calibrated.
- `evolve.py --calibrated` selects on calibrated fitness and logs raw fitness too (`raw_fitness` in
  gens.jsonl). Recommendation: if used, combine with the noise-aware score or a dead-band ≥ ~1.5e-4
  (above all null-circuit biases: copy, inverted copy, constant-high, all ≤ 9e-5).

## Two-board continuous runs (started 2026-11-30)
- User: Thompson experiment continuously, clocked on one board, clockless on another; check in every 6 h.
  Board A = C47D0549D1C3DCA2 (clocked, run `r2c`), board B = EFB54F1CAC02552B (clockless, run `r2n`).
- Fitness: **calibrated** (per board, `tone/calibration_<serial>.json`; user: "let's use the calibration"),
  raw fitness logged too. Board B calibration: clk0 k1/k2 − 1 = −6.9e-5 (A: −7.5e-5) — boards agree.
- Board B first use: health check, calibration, controls (12/12 PASS), health checks — all PASS.
- Runner: `tone/continuous.sh RUN SERIAL MODE` (3 h chunks, health check after each, stops on anomaly or
  failed check; `touch build/evolve/RUN/STOP` stops it gracefully). `evolve.py --modes`, `--workers`.
11. **`thompson_hw_controls.py` had no reservation retry**: right after a health check its reservation
    returned False and the script exited silently (grep hid the traceback). Retry added. Every hardware
    script must retry reservations and must not hide failures behind an output filter.
- **Check-in 2026-11-30 21:13** (5 gens each, ~360 s/gen, runners alive, no anomaly). r2n flat
  (calibrated best 7e-5 = constant-high bias, raw 3e-6). r2c gen 4 best 0.0174 (raw too) = **start-up
  transient**: first segment high fraction 0.334 vs 0.247 for the other nine → a free score for any circuit
  with a settling transient after configuration; evolution may exploit it. Fix candidate (user decision,
  not applied to live runs): header `settle_us` (firmware discards the start of every segment, e.g. 20 ms),
  or drop the first segment.
- **Check-in 2026-12-01 03:13** (65 gens each, runners alive, all chunk health checks PASS, no anomaly).
  r2n still flat (cal 7e-5 = constant-high bias, raw 3e-6). **r2c rose sharply**: best ever 0.21, last best
  0.087, median 2.7e-3 (raw ≈ calibrated). Not only the start-up transient: excluding segment 1 the best
  individuals still show |ΔH| ≈ 0.08, but with large segment-to-segment spread (gen 64: 1 kHz segments
  0.599 steady, 10 kHz 0.415–0.599). Could be partial discrimination or high variability → needs a repeat
  test (`tone/evolve_confirm.py r2c`) on a free board or at a pause of r2c (user decision).
- **Check-in 2026-12-01 09:13** (125 gens each, runners alive, 4/4 chunk health checks PASS per board, no
  anomaly). r2c keeps rising: last-10 mean of best 0.17, best ever 0.39, median 6.4e-3 (raw = calibrated).
  r2n still flat (cal 7e-5 bias, raw 2e-6). r2c's top genomes still need the repeat test (user decision).
- **Check-in 2026-12-01 15:13** (185 gens each, runners alive, 6/6 chunk health checks PASS per board, no
  anomaly). r2c plateau: last-10 mean of best 0.17 (unchanged since 09:13), best ever 0.39, median rising
  slowly (6.4e-3 → 9.6e-3). r2n flat (cal 7e-5, raw 3e-6). Repeat test of r2c top genomes still pending
  (board C free; user decision).
- **Diversity metrics added (2026-12-01, `tone/diversity.py RUN` → build/evolve/RUN/diversity.md/.png; read-only
  on gens.jsonl).** Both populations converged by ~gen 40 and stayed there: r2c pairwise Hamming 0.04–0.07,
  ~71 % of loci fixed, 47–49/50 individuals fast oscillators; r2n pairwise 0.06–0.19, 46→67 % loci fixed,
  50/50 constant-high (the calibration bias is the attractor). All 50 genomes remain distinct (mutation).
- **r2c re-tested on board C 0DD72323B12CBB01 (5 repeats × fresh sequences, health checks PASS):** the top
  5 genomes (board-A scores 0.15–0.30) give |ΔH| ≈ 1e-4 with varying sign on board C (one erratic: −0.046
  once); wire control identical to boards A/B (+5.2e-5 ± 1.4e-5). Either the board-A scores were
  drift/noise exploits, or the circuits are board-specific (Thompson's non-transfer). Deciding test:
  re-measure the same genomes on board A (needs a short pause of r2c).
- **Check-in 2026-12-01 21:13** (245 gens each, runners alive, 8/8 chunk health checks PASS, no anomaly).
  r2c: last-10 mean of best 0.21 (up from 0.17), median 2.2e-2 (rising); diversity: pairwise 0.064, 70 % loci
  fixed, 44 oscillators + 6 "other" (first non-oscillator outputs). r2n flat (cal 7e-5, raw 3e-6), pairwise
  0.085, 64 % fixed, 50/50 constant-high. Pending (user): pause for the `stream` image + r2c test on board A.
- **Pause 2026-12-01 21:32–21:50 (user-approved) for the `stream` image.** r2c stopped cleanly (SIGTERM →
  checkpoint gen 248, health check PASS); **r2n hung on the first SIGTERM** (blocked in its verifier pool, whose
  workers were killed too) and exited on a second SIGTERM (checkpoint gen 248 intact, health check PASS) →
  lesson 12: signal only the main evolve process (`pgrep -f "evolve[.]py --run X"` matches pool workers too),
  and use the STOP file when waiting for a chunk end is acceptable.
- **r2c deciding test on board A** (same 5 genomes as on board C, 5 repeats × fresh sequences): large but
  **sign-random** ΔH (±0.02…0.08; wire control +5.1e-5 as everywhere) → not discriminators on their own board
  either; board A makes them highly variable, board C quiet. r2c's fitness is selection on large variance that
  happens to align with each generation's sequence (the r1 noise problem, amplified).
- Image `bmc/icefarm:v2-tone5-stream1` applied 21:4x (8 ReadyState, health checks A/B/D PASS); r2c/r2n resumed
  at gen 249 (21:50).
