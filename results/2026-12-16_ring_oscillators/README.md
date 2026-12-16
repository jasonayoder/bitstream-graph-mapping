# Hand-built ring oscillators of 1 to 64 nodes on all nine boards (2026-12-16)

**Question.** The user asked (WORKLOG item 19, verbatim): "let's try to hand design circuits that are loops of
different length and see if they actually produce a meaningful output?" The slow-oscillator search on the 8×8
clockless fabric got stuck at several MHz, and random circuits almost never contain loops longer than 8 nodes. If a
ring's frequency falls as 1 / (2 × length × delay per node), a ring through all 64 nodes should be slow, so a
designed ring tells us whether slow, steady oscillators exist in this fabric at all and whether the search is
missing them.

**Setup.** Mode `twoin`, 8×8 fabric, own/0 inputs, pin gene, no input, clockless (the slow-oscillator search's mode).
Each ring is a loop around a block of R × C grid nodes (loops between grid neighbours always have an even number of
nodes), or a single node that reads its own output (length 1). Exactly one node inverts and the others copy their
input (a ring oscillates only with an odd number of inversions); each node's second input is constant 0; all other
nodes are constant 0; the output pin gene points at a ring node. Lengths 1, 2, 4, 8, 12, 16, 24, 32, 48, 64. Every
bitstream checked in the model (its loop is the ring, its cone is the ring) and by the firmware interlock rules
(S3), the safety mask and the full pin check (S4). All nine boards (A–I), each ring 10× in random order on each board,
timed-analog-measurement firmware edge counts on pin 27, 5 windows of 200 ms after 100 ms settling (the oscillation
task's windows); one process per board; health check passed on all nine boards afterwards. Tool:
`tools/studies/ring_oscillators.py build|measure|report`.

## Result
![Two panels against loop length on a log scale. Left, frequency in MHz: rings of 8 to 64 nodes fall on a dashed line f = 280 MHz / length, from about 35 MHz at 8 nodes to 4.3 MHz at 64, all nine boards on top of each other; 1- and 2-node loops are 7 to 34 MHz, board C much lower at 2.6 and 1.4 MHz; 4-node rings about 37 MHz. Right, window-to-window spread in percent: 0.2 to 7 percent for 1 to 4 nodes (board C highest), 0.01 to 0.03 percent for 8 nodes and longer](rings.png)

Every ring oscillates on every board (no dead ring in 900 measurements). Median frequency (MHz) / window-to-window
spread (max / min − 1) per board:

| Loop | Typical frequency | Spread | Board C |
|---|---|---|---|
| 1 node | 12.7–33.6 MHz | 0.25–0.9 % | 2.6 MHz, 7.1 % |
| 2 nodes | 7.2–16.3 MHz | 0.24–0.6 % | 1.4 MHz, 3.1 % |
| 4 nodes | 34.7–38.9 MHz | 0.2–0.6 % | 35 MHz |
| 8 nodes | 33.6–37.1 MHz | 0.015–0.031 % | in line |
| 16 nodes | 17.0–18.7 MHz | 0.010–0.021 % | in line |
| 32 nodes | 8.5–9.3 MHz | 0.010–0.020 % | in line |
| 64 nodes | **4.25–4.66 MHz** | 0.009–0.018 % | in line |

Full per-board table: [`RESULTS.md`](RESULTS.md).

- **Rings of 8 nodes and longer** follow f = 280 MHz / length on every board (period = 2 × length × 1.78 ns: one
  look-up table plus a neighbour-to-neighbour wire per node), and they are extremely steady: 0.01–0.03 % between
  windows, a hundred times steadier than anything evolution has found. The boards differ by only ±5 %.
- **The slowest steady ring is 4.3 MHz.** My expectation (0.5 MHz at 64 nodes) assumed a delay per node about 8×
  too large. In this fabric a ring cannot get slower: 64 nodes is every node.
- **Short loops (1–4 nodes) behave differently.** 1- and 2-node loops run at 7–34 MHz and are 10–100× less steady;
  a 4-node ring reads ~37 MHz instead of the 70 MHz the long-ring line predicts — probably the limit of the readout
  path (pin and edge counter), not tested here.
- **Board C is slow only in the tightest loops.** Its 1- and 2-node loops run 5–10× slower than the other boards'
  (and least steadily); from 8 nodes on it is the fastest board by ~5 %. The known "board C runs oscillators ~4×
  slower" (journal 24) is a property of very short feedback loops, not of its logic or wires in general.

**Conclusion.** Long loops do produce a meaningful output — a clean, steady square wave — but in the 8×8 clockless
fabric no ring can be slower than ~4 MHz. Every sub-MHz circuit the searches found so far is therefore something other
than a plain ring (short, erratic loops, mostly on board C). Steady oscillators below 100 kHz need either far more
nodes (≈ 2,800 per ring at this delay, half of the whole chip — the user's full-fabric follow-up) or a different
structure, for example a frequency divider built from feedback loops behind a fast ring. One fabric, one ring shape
per length (one inverter, rectangular loops), 10 repeats per board. Full story:
[journal 33 — the slow-oscillator search](../../docs/history/33_SLOW_OSCILLATOR_SEARCH.md).

## Files
| File | What |
|---|---|
| `rings.png` | the figure: frequency and spread against loop length, all nine boards |
| `RESULTS.md` | per-board table: median frequency and spread of every ring |
| `rings.json` | the ten ring genomes (genome bits, loop length, the output node) |
| `measurements_<board>.jsonl` | every measurement on board A … I: loop length and the 5 window frequencies |
