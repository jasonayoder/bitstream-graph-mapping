# Evolving steady sub-100 kHz oscillators on the full fabric: three arms, and what the confirmed maps hold (2026-12-26)

**Question.** The user asked (WORKLOG item 22, verbatim): "Lets do 1 and 2. I want a full size fabric. Analysis can
come later. Propose a new experimental setup based on what we know to try tonevolve stable sub 100khz oscillators".
Steady oscillation below 100 kHz exists on the full fabric by design
([existence proof](../2026-12-23_fullfab_divider_proof/README.md): a hand-built ring + 9 divider stages gives a steady
68 kHz). Can MAP-Elites find, keep or extend such circuits, when only confirmed circuits may enter the map?

**Setup.** Full fabric (22 × 30 = 660 nodes), own/0 inputs, pin gene, no input, clockless; boards A–F and I, one
archive each; 10 hours per arm (about 28,400 measurements per board), 2026-12-24/25. Map: 56 frequency bins × 11
loop-size rows. **Confirmation:** a newcomer that would take a cell is measured twice more and enters only if all
three measurements are alive and all 15 windows agree within 3 %; a re-measured elite that died or drifted by more
than 6 % is removed (20 % of each batch re-measures elites). Arms: **A** 1,000 gate_loops circuits, bit-flips +
crossover; **B** starts with building blocks (a ring of 8–64 nodes followed by 1–3 hand-designed divider tiles; half
gate_loops), bit-flips + crossover; **C** as B plus the block-copy (duplication) mutation in 20 % of the offspring.
Afterwards every final elite (2,055) was measured 10× on its own board and 3× on a neighbouring board. All 21 board
runs and 42 elite measurements ended normally; every health check passed. Configs `configs/fullfab/`; safety mask
version 4 (`docs/guide/safety-checks.md`).

## Result
| Arm | Final elites (7 boards) | Slowest cell | Below 100 kHz | Confirmed on own board | Confirmed on another board |
|---|---|---|---|---|---|
| A: gate_loops, bit-flips | 616 | 1.8–4.5 MHz | **0** | 100 % (613) | 54 % |
| B: divider blocks, bit-flips | 704 | ≈ 560 kHz (one board: 164 kHz) | **0** | 100 % (704) | 65 % |
| C: divider blocks + block-copy | 735 | ≈ 560 kHz (one board: 199 kHz) | **0** | 99 % (731) | 64 % |

Confirmed = steady (spread < 3 %) in at least 8 of 10 repeats (3 of 3 on the other board) with the frequency within
one bin of the elite's cell. Per board and frequency band: [`elites_a.md`](elites_a.md), [`elites_b.md`](elites_b.md),
[`elites_c.md`](elites_c.md); figures `elites_<arm>.png`.

- **No arm produced a steady oscillator below 100 kHz.** In about 182,000 live measurements per arm only about 25
  were below 100 kHz at all, nearly all of them erratic (window spread above 100 %).
- **The confirmation rule works.** Essentially every elite is real on its own board (99–100 %, against 30 % in the
  4-day study without it), and 54–65 % keep their cell on another board (against 12 %). The maps are smaller (about
  90–105 cells per board instead of 250–320) and trustworthy.
- **Fabric size alone does not help (arm A):** without divider blocks nothing came below 1.8 MHz.
- **Seeded divider chains are kept, not extended (arms B, C).** The slowest seeds (a 64-node ring + 3 stages,
  ≈ 550 kHz) hold their cells on almost every board, and the 0.1–1 MHz elites carry over to another board (95 % in
  arm B, 78 % in arm C) — they are exact dividers, not board-specific effects. But no chain gained a stage: the
  block-copy mutation (arm C) gave slightly more cells (735 against 704) and nothing slower.
- **The two elites near 180 kHz are not longer chains.** Each is steady on its own board (10 of 10 repeats, spread
  1.2–1.6 %), but runs at a different frequency than its wiring predicts (the model gives 1.1 MHz for arm B's) and at
  another frequency on the neighbouring board (164 → 184 kHz, 199 → 294 kHz): board-specific analog behaviour.

**Conclusion.** With a full-size fabric and an honest map, evolution keeps hand-designed dividers but does not build or
extend them in 10 hours, and nothing else it found is steady below 100 kHz. The gap is in generating slow circuits,
not in admitting them: a looser admission (10–20 %) would have let in only a handful more measurements below 100 kHz
(1–6 per arm were between 3 % and 20 %). What could close the gap (the user decides): a wider gate with
consistency-based replacement, as the user proposed (more stepping stones in the 0.1–1 MHz range); a duplication
mutation aimed at whole stages (the random block-copy almost never copies exactly one tile to exactly the next
position with the output following); or seeds with longer chains, which shifts the question to "does evolution keep
them". Limits: one run per arm; arms ran one after another; analysis of the search dynamics (coverage curves,
lineages) is left for later, as the user asked.

## Files
| File | What |
|---|---|
| `elites_<arm>.md` | re-measured elites of arm a / b / c: alive, steady, in-bin and confirmed shares per board and frequency band, own board and other board |
| `elites_<arm>.png` | re-measured frequency against the cell's frequency, own board and other board |
| `elites_<arm>.csv` | one row per elite and set (own, cross) |
| `arms_progress.log`, `final_progress.log` | the launchers' logs: mask build, smoke test, arms, re-measurement, mask rebuild |
