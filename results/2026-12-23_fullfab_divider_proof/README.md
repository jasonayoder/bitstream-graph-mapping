# Existence proof: steady oscillation below 100 kHz on the full fabric, by a hand-built divider chain (2026-12-23)

**Question.** Before trying to evolve steady sub-100 kHz oscillators on the full fabric (WORKLOG item 22): do they
exist there at all? The 8 × 8 fabric has none (rings stop at 4.3 MHz; evolved slow circuits are erratic), and a ring
through all 660 nodes of the full fabric would still run near 0.4 MHz, so a slow steady output needs frequency
dividers.

**Setup.** Full fabric (mode `twoin` without preset: 22 × 30 = 660 nodes), own/0 inputs, pin gene, no input,
clockless. An 8-node ring and 12 divider stages (the master–slave toggle of
[the 8 × 8 divider test](../2026-12-16_divider_chain/README.md), as a 4 × 6 tile that chains by translation, in bands
of five with relays between the bands): 287 of the 660 nodes. In the timing simulation of the decoded genome every
stage halves (`simulation.txt`). Five genomes that differ only in the output pin gene: the ring and stages 3, 6, 9,
12. Boards A–F and I, each tap 10× in random order (edge counts on pin 27, 5 × 200 ms windows); every bitstream
passed the firmware interlock rules and the full pin check (there is no validated safety mask for this template yet);
health check passed on all seven boards. Tool: `tools/studies/divider_fabric.py chain | measure | report`.

## Result
| Tap | Frequency (7 boards) | Spread between windows | Ratio to the previous tap |
|---|---|---|---|
| ring | 33.2–38.0 MHz | 0.013–0.023 % | — |
| stage 3 | 4.15–4.75 MHz | 0.015–0.021 % | ÷8.00 on every board |
| stage 6 | 519–594 kHz | 0.014–0.025 % | ÷8.00 |
| **stage 9** | **64.9–74.3 kHz** | 0.014–0.025 % | ÷8.00 |
| **stage 12** | **8.1–9.3 kHz** | 0.05–0.07 % | ÷8.00 |

All 350 measurements alive. Per board: [`RESULTS.md`](RESULTS.md).

**Conclusion.** Steady oscillators below 100 kHz exist on the full fabric: 68 kHz and 8.5 kHz outputs, exact powers of
two below the ring, as steady as the ring itself, on every board. (At 8.5 kHz the spread is 0.05–0.07 %, which is the
resolution of counting ~1,700 edges per window.) This is a designed circuit; whether evolution can find, keep or
extend such structures is the next step (arms A–C of item 22). One chain layout, 10 repeats per board.

## Files
| File | What |
|---|---|
| `RESULTS.md` | per tap and board: frequency, spread, ratio to the previous tap |
| `simulation.txt` | the timing simulation of the decoded genome (ring and stages 1–9, three starts) |
| `circuits.json` | the five genomes (one per tap) |
| `measurements_<board>.jsonl` | every measurement: tap and the 5 window frequencies |
