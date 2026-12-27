# Arm D: steady sub-100 kHz oscillators evolved on the full fabric (2026-12-27)

**Question.** Arms A–C found nothing steady below 100 kHz
([results/2026-12-26_fullfab_evolution](../2026-12-26_fullfab_evolution/README.md)). The user proposed a wider entry
gate with consistency-based replacement, and approved a duplication mutation aimed at whole divider stages (WORKLOG
item 22, verbatim: "Yes, go for it use 1 and 2 use 6 boards not including I."). With both, and seeds that leave room
to grow, can evolution extend divider chains below 100 kHz?

**Setup.** As arms A–C (full fabric, MAP-Elites with confirmation: three measurements before a circuit enters; 10
hours, about 28,500 measurements per board), on boards A–F, 2026-12-26. Changes: (1) the three measurements may
differ by up to 20 % (was 3 %), and the archive score is the worst objective / (1 + range of all windows / 3 %), so a
steadier circuit takes the cell from a looser one; (2) half of the duplication mutations (10 % of all offspring)
repeat the 4 × 6 block that ends at the output node one block to the right and move the output onto the copy — for a
divider chain this adds one halving; (3) seeds: a flat ring across the fabric (44–176 nodes) with 1–3 divider tiles
above it from the left edge, so that five stages fit (in arms B and C the ring sat left of the tiles and three stages
were the geometric maximum: their 550 kHz limit); half the seeds are gate_loops circuits. **No seed is below 100
kHz** (slowest ≈ 193 kHz measured). Afterwards all 938 final elites were measured 10× on their own board and 3× on a
neighbouring board. All runs ended normally; every health check passed. Config `configs/fullfab/d.yaml`.

## Result
![Two scatter plots of re-measured frequency against the frequency of the elite's map cell. On the board that found them nearly all points lie on the diagonal from 47 kHz to 40 MHz, 849 of 938 confirmed. On another board the points from 47 kHz up to about 1 MHz stay on the diagonal; scatter appears above 1 MHz](elites_d.png)

| Frequency of the elite's cell | Elites (6 boards) | Confirmed on own board | Confirmed on another board |
|---|---|---|---|
| **< 100 kHz** | **32** | **100 %** | **100 %** |
| 100 kHz – 1 MHz | 179 | 80 % | 80 % |
| 1 – 4 MHz | 204 | 79 % | 56 % |
| > 4 MHz | 523 | 98 % | 59 % |
| all | 938 | 91 % | 64 % |

- **Every board evolved steady oscillators below 100 kHz:** 4–6 per board (A 6, B 6, C 4, D 5, E 5, F 6), the slowest
  46.8–51.0 kHz, each steady in 10 of 10 repeats with a spread between windows of 0.01–0.02 % — as steady as the
  hand-built chain. All 32 are also confirmed on a neighbouring board, at nearly the same frequency (e.g. 46.8 → 47.9
  kHz): they are exact dividers, not board-specific effects.
- **They were made by evolution's stage copies:** the slowest seed runs at about 193 kHz; 47–65 kHz needs one or two
  added halvings on the slowest rings (176 nodes ÷ 2⁵ ≈ 50 kHz; 132 nodes ÷ 2⁵ ≈ 66 kHz).
- **The wider gate fills the map more** (134–175 elites per board against 90–105) at a cost: in the middle bands
  about 80 % are confirmed by the strict 3 % test instead of 99–100 %. Rejections at entry fell to 32–283 per board.

**Conclusion.** With an honest but tolerant map, a mutation that can repeat a stage, and seeds with room to grow,
MAP-Elites extends designed divider chains into the sub-100 kHz range on every board, and the results are steady
and transfer between boards. What this is and is not: evolution extended hand-designed building blocks with a
mutation built for that; it did not invent a divider. The floor it reached (≈ 47 kHz) is again geometric: five stages
in 22 columns behind the largest seeded ring. Which of the three changes mattered most is not separated (one arm,
all three at once). Full story: [journal 38](../../docs/history/38_FULLFAB_SUB100K.md).

## Files
| File | What |
|---|---|
| `elites_d.md` | re-measured elites: alive, steady, in-bin and confirmed shares per board and frequency band |
| `elites_d.png` | re-measured frequency against the cell's frequency, own board and other board |
| `elites_d.csv` | one row per elite and set (own, cross) |
| `progress_d.log` | the launcher's log: smoke test, the arm, the re-measurement |
