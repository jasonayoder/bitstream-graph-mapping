# Reproducing the firmware hang (2026-12-11)

**Question.** While validating the [oscillation MAP-Elites archive](../2026-12-10_qd_oscillation_boardI/README.md),
board I three times took a bitstream and never answered: the iCEFARM worker waited forever and the board had to be
recovered by restarting the worker. Before looking for a cause: can the hang be **reproduced** with the unchanged
system, and what does it depend on?

**Setup.** Board I, the unchanged worker image and tone3 firmware (today `timed-analog-measurement`), the long
held-out stimulus (100 ms lead + 10 × 500 ms windows). [`tools/debugging/hang_repro.py`](../../tools/debugging/hang_repro.py), three protocols:
**exact** — the two batches that hung, re-sent as they were; **soak** — constant 0 with very long and very short
result lines, 200 evaluations; **replay** — 100 rounds × 6 circuits in random order, one bitstream per upload
(600 evaluations): the two "hang genomes" (ranks 253, 391), a similar glitchy elite (rank 203), a steady 10 MHz
elite (rank 108), constant 0 and constant 1. Every hang was recovered automatically (worker restart, health check of
all 9 boards).

## Result
![Hangs on the upload after each circuit in the replay: 3 of 100 after rank 391, 1 of 99 after rank 253, none after the controls](replay_hangs.png)

| Protocol | Evaluations | Hangs |
|---|---|---|
| exact replay of the two hung batches | 20 | 0 |
| soak, constant 0, long and short result lines | 200 | 0 |
| replay, 6 circuits × 100 rounds | 600 | **4** — all on the upload **after** rank 391 (3) or rank 253 (1) |

- The circuit's own evaluation returned a normal result; the **next** upload hung (4 of 199 after the two hang
  genomes vs 0 of 396 after everything else; Fisher exact p ≈ 0.01).
- At every hang no worker thread was blocked writing to the board: the worker was waiting for the board's
  "ready for the next bitstream" line, which never arrived.

**Conclusion.** The hang was reproduced (3 % after rank 391, the baseline a fix had to beat) and pinned to the
upload after particular circuits. It looked like the circuit left running on the FPGA was to blame — the
[root-cause study](../2026-12-11_hang_rootcause/README.md) then showed it is not the circuit but the **length of the
result line** those circuits sometimes produce. Full story:
[journal 27 — firmware hang: evidence and plan](../../docs/history/27_FIRMWARE_HANG_PLAN.md).

## Files
| File | What |
|---|---|
| [`replay_hangs.png`](replay_hangs.png), [`make_figure.py`](make_figure.py) | the figure above and the script that draws it |
| [`exact.events.jsonl`](exact.events.jsonl) | exact replay of the two hung batches (session, every evaluation) |
| [`soak.events.jsonl`](soak.events.jsonl) | the constant-0 soak test |
| [`replay.events.jsonl`](replay.events.jsonl) | the 600-evaluation replay, with the diagnosis, worker restart and health check of every hang |
