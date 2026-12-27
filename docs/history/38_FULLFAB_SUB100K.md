# 38 Steady sub-100 kHz oscillators on the full fabric: by design, and by evolution extending the design (2026-12-23 to 12-27)

WORKLOG item 22, after the 4-day study ([journal 36](36_QD4_STUDY.md)). The user: "Lets do 1 and 2. I want a full size
fabric … try tonevolve stable sub 100khz oscillators". Results:
[existence proof](../../results/2026-12-23_fullfab_divider_proof/README.md),
[evolution arms](../../results/2026-12-26_fullfab_evolution/README.md).

## What was built
- **Confirmation in MAP-Elites** (`confirm`, `confirm_spread`, `evict_spread`): nothing enters the map on one
  measurement; the runner hands the batch's metrics to the algorithm. **Block-copy mutation** (`block_copy`): a
  rectangle of nodes copied elsewhere, the output optionally following.
- **`tools/studies/divider_fabric.py`:** a divider-stage tile that chains by translation (4 × 6 nodes), the hand-built
  ring + 12 stages on the 22 × 30 fabric, the seed pools.
- **Safety mask versions 3 and 4** (user's approvals 2026-12-24 and 12-26): on the full fabric 12 output routes cross
  RAM column 19; routing switches and buffers between two span wires may change in RAM tiles, nothing else there.
  Mistakes on the way: a wait loop that matched its own command line hid the first build failure for two hours; the
  first rule change (switches only) was one kind of bit short.

## Results
- **Existence proof (7 boards):** stage 9 at 65–74 kHz, stage 12 at 8.1–9.3 kHz, ÷8.00 per three stages, spread
  0.014–0.07 %.
- **Arms, 10 h each:** A (gate_loops) slowest cell 1.8–4.5 MHz; B (divider blocks) and C (+ block-copy) ≈ 560 kHz,
  the slowest seeds; no elite below 100 kHz in any arm; two elites near 180 kHz are board-specific, not longer chains.
- **Confirmed maps are real:** 99–100 % of 2,055 elites confirmed on their own board (4-day study: 30 %), 54–65 % on
  another board (12 %).
- The user asked whether 3 % was too strict: only 1–6 live measurements per arm below 100 kHz lay between 3 % and
  20 %; the gap is in generating slow circuits, not in admitting them.

## Arm D (2026-12-26, boards A–F): evolution extends the chains below 100 kHz
The user's proposal (a 20 % gate, steadier circuits replace looser ones: `confirm_scale`) plus a stage duplication
(`block_stage`: repeat the block at the output one block to the right, output follows). Found while checking it: the
tile chains only rightward and the fabric is 22 columns wide, so the seeds of arms B and C (ring left of the tiles)
could never hold more than three stages; arm D's seeds have a flat ring under the tiles and room for five (no seed
below 100 kHz; slowest ≈ 193 kHz). Result: 32 elites below 100 kHz, 4–6 on every board, the slowest 47–51 kHz, each
steady 10 of 10 (spread 0.01–0.02 %) and all 32 confirmed on a neighbouring board; 938 elites in all, 91 % confirmed
on their own board. [`results/2026-12-27_fullfab_arm_d/`](../../results/2026-12-27_fullfab_arm_d/README.md).

## What it means
The honest map and the full fabric work as tools. Evolution keeps designed dividers, and — given a mutation that can
repeat a stage, room to grow and a tolerant gate — extends them into the sub-100 kHz range on every board; it did not
invent a divider. Which of arm D's three changes mattered most is not separated.
