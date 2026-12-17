# 33 The slow-oscillator search: pilot, random baseline, hand-built rings and dividers (2026-12-16)

WORKLOG item 19, the user's request: "I'd like to run a long-term varmax qd (map elites) to see if we can find more
stable low frequency circuits." The design was reviewed one decision at a time (all recorded in `WORKLOG.md`).
Results: [`results/2026-12-16_slow_osc_random_baseline/`](../../results/2026-12-16_slow_osc_random_baseline/README.md)
, [`results/2026-12-16_ring_oscillators/`](../../results/2026-12-16_ring_oscillators/README.md) and
[`results/2026-12-16_divider_chain/`](../../results/2026-12-16_divider_chain/README.md).

## The search as designed
- **Mode:** `twoin` 8×8, no input, clockless; edge counts on pin 27 (works on every board), 5 windows of 200 ms after
  100 ms settling; analog firmware v5 with patch uploads; one MAP-Elites archive per board, all nine boards.
- **Objective:** steadiness × slowness = 1 / (1 + spread / 3 %) × (1 kHz / f)^0.1, spread = max / min − 1 of the
  window frequencies (new `slowness_exp`, `slowness_ref_hz` options of the oscillation task).
- **Map:** frequency × loop tangle — the size of the largest strongly connected component (feedback loop) in the
  output's cone, bins 0, 1, 2, 3–4, 5–8, 9–16, 17–32, 33–64 (new descriptor `loop_tangle`).
- **Noise:** about 20 % of each batch re-measures archive elites; the worst score counts and an elite that moves to
  another cell is re-filed (new MAP-Elites option `reevaluate`).

## Pilot (1 h, 34 frequency bins)
The first frequency axis had fine bins below 100 kHz and a single bin above 3.16 MHz. Seven boards never went below
3.8 MHz (2–4 cells each): everything they found landed in the one top bin, so there were no stepping stones; board C
reached 89.8 kHz (15 cells) and board A 383 kHz. Re-measurement worked (27 elites changed cells on A and C). The
random start was only the first batch (32 genomes): the emitter mutates as soon as the archive is not empty.
Changes (user): 0.1-decade bins above 100 kHz (56 bins, `freq_bin_slow56`) and a configurable random phase
(`random_init`). Offline, over the pilot's 23,462 live circuits, a larger loop tangle goes with slower circuits (rank
correlation −0.29); board C's circuits are slow far more often (39 % below 1 MHz; B, D, E 0 %).

## Map initialization: random baseline (1 h, all nine boards)
A literature survey found that the size of the random start is not studied as such; biased or space-filling
sampling, frontier parent selection, exploration before quality, warm starts and confirming rare elites are. The user
chose a systematic, fair comparison of strategies (pure random S0, a larger random start S1, a steered random start
S1s, frontier parents S2; 3 h arms), starting with the pure-random baseline and "a graph of the percentage of occupied
locations in the grid over number of generated circuits".

- Every circuit a fresh random genome, ~2,950 per board: **4.5–11.8 % of the 448 cells** after an hour (C 11.8, D
  10.7, B 9.6, A 7.6, F 6.9, G 6.7, E 5.4, I 5.4, H 4.5 %), still rising slowly. New tool
  `tools/analysis/qd_coverage.py`.
- Only 11.3 % of random circuits oscillate. Offline, the loop tangle of random genomes is 0 in 32.6 %, 1 in 31.8 %,
  2 in 27.8 %, 3–4 in 6.4 %, 5–8 in 1.4 %, 9–16 in 0.08 % and never larger: half the grid is out of reach for random
  circuits.
- Three circuits below 100 kHz (1.5 kHz on D, 4.1 kHz on F, 12.7 kHz on E), all erratic (spreads 7,164 %, 67 %,
  372 %); of 51 between 100 kHz and 1 MHz, 37 on board C and only one steadier than 3 % (674 kHz, C).

## Hand-built ring oscillators (all nine boards)
User: "let's try to hand design circuits that are loops of different length and see if they actually produce a
meaningful output?" New tool `tools/studies/ring_oscillators.py`: rings of 1, 2, 4, 8, 12, 16, 24, 32, 48, 64
nodes (one inverting node, the others copying; rectangular loops between grid neighbours), checked in the model and
by S3, mask and S4, each measured 10× on every board in random order. Health 9/9.

- **Rings of 8–64 nodes** follow f = 280 MHz / length on every board (1.78 ns per node), from ~35 MHz to
  **4.25–4.66 MHz at 64 nodes**, with window-to-window spreads of 0.01–0.03 %. Boards agree within ±5 %.
- My earlier estimate of ~0.5 MHz for 64 nodes assumed a delay per node about 8× too large. The steady floor of the
  8×8 clockless fabric is therefore ~4 MHz: a ring cannot use more than all 64 nodes.
- **1–4 nodes:** 1- and 2-node loops 7–34 MHz with 0.25–0.9 % spread; 4-node rings ~37 MHz instead of the 70 MHz
  the line predicts (probably the readout path's limit; not tested).
- **Board C** is 5–10× slower and least steady only in 1- and 2-node loops (2.6 and 1.4 MHz, spreads 7.1 and 3.1 %);
  for 8 nodes and more it is the fastest board by ~5 %. Its "4× slower oscillators" (journal 24) are a property of
  very short feedback loops.
- The measurement first hung for an hour with nine iCEFARM clients in threads of one process; one process per board
  (with results written every 10 measurements) fixed it.

## Hand-built frequency dividers (all nine boards)
The user chose to test a divider first ("Proceed with 2, no slides yet"); asked whether these runs are clockless and
input-free — yes, all of them (`no_input: true`, `clocked: false`); the dividers too, their "clock" being the ring's
own signal. New tool `tools/studies/divider_chain.py`:

- **Design:** each stage a master–slave toggle flip-flop of eight NAND-type nodes (b may read a, d may read c). With
  two inputs per node from N/S/E/W neighbours the eight nodes are forced into one 2 × 4 core, and the timing signal
  has to go around it; a whole-chip search with a one-delay skew rule found no layout. What worked: one stage per
  4 × 6 box, placed by simulated annealing under the two real race rules (slave output must not reach an open
  master gate, master output must not reach an open slave gate, with relays on those paths adding margin). 8-node
  ring + 2 stages = 47 of 64 nodes (23 relays).
- **Simulation:** an event-driven timing simulator of the decoded genome (1.78 ns per node, inertial, ring started
  at 0; it reproduces the measured rings of 8–64 nodes within ~3 %): 20/20 starts divide correctly with ±15, ±30
  and ±50 % node-delay differences; a broken control (stage 1's master gates 6× slower) fails 4/10.
- **Boards (10 repeats per tap, health 9/9):** ring 33.5–37.1 MHz, stage 1 16.8–18.5 MHz, stage 2 8.38–9.27 MHz;
  ÷2.00 per stage on every board (1.9994–2.0000); spread 0.013–0.027 % at every tap, no worse than the ring.
  [`results/2026-12-16_divider_chain/`](../../results/2026-12-16_divider_chain/README.md).

## What it means
Long rings give a clean, very steady output, but nothing steady below ~4 MHz exists as a plain ring in this fabric.
The slow circuits the searches find are short erratic loops, mostly on board C. Dividers built from feedback loops
work exactly and keep the ring's steadiness, at about 20 nodes per halving: 100 kHz from a 35 MHz ring needs
≈ 180 nodes and 1 kHz ≈ 310, against ≈ 2,800 for a 100 kHz ring — the case for the user's full-fabric follow-up. In
the 8×8 fabric two stages fit and end at ~8.7 MHz. Whether evolution can find such structures, and how to proceed
with the initialization study, is the user's decision (WORKLOG item 19).
