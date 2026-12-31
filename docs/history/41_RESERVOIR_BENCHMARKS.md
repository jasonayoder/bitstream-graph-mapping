# 41 Reservoir benchmarks on board C: reliable capture, XOR networks, processing capacity by order (2026-12-31)

WORKLOG item 27 ("Continue on C and we can add the others after 01-02"), after journal 40. Results:
[`results/2026-12-31_reservoir_benchmarks/`](../../results/2026-12-31_reservoir_benchmarks/README.md); log:
`pulse_decay/RESERVOIR_NOTES.md`, part 2 (experiments 10–14).

## What was built
- `design5.py` / `frames5.py` (second generation): networks of XOR nodes (any node may read the input and delayed
  or direct outputs of others), several input channels prepared, block-RAM capture, the network's two driving
  registers on a second clock buffer; generators `random_net`, `layered_net`, `systematic_net`, `aligned_net`.
- `rdesign.py` so that the runner and the analyses serve both generations; `build.py` requires the shell to reach
  48 MHz with 10 % margin (and takes `PULSE_SEED`); `sim.py` models block RAM; `analyze_xwalsh.py` (capacity by
  order); two more simulation tests.

## What came out
1. **The capture fault of the first night** was a timing failure of the 48 MHz shell that the place-and-route tool
   hid: it counted the unclocked reservoir as a clocked path and neglected the real ones. Fixed by the second clock
   buffer; six placement seeds all pass (68–73 MHz, capture check 100 %).
2. **A lookup table of a delay line takes 2.6 ns** here: one input bit = 4 delay elements (the first night's notes
   assumed 3.4 ns per element; corrected).
3. **Random recurrent XOR networks are poor** (chaotic, memory capacity 0.4–1.7).
4. **A complete yardstick** for binary reservoirs: the parities of all subsets of the last 8 bits (information
   processing capacity by order).
5. **An aligned network** (`n9`: one delay chain, XOR nodes on direct wires, 197 lookup tables) reaches 62 of 162
   on it (8 / 20 / 30 / 4 by order) and does parity of three, four and five bits at 100 % on unseen sequences —
   the first night's best design reaches 12.

## Later the same night (02:18–03:21, experiments 15–18)
6. **The paper's own measure:** kernel quality 1.00 for all designs; generalisation rank 0.82 (damped feedback
   nodes), 1.00 (random XOR network), 0.33 (`n9`).
7. **Longer words:** `n9` classifies 64 six-bit words for 104 ns and 256 eight-bit words for 42 ns after the word.
8. **Recurrence with nodes that lose information** (random Boolean networks with AND, OR, …): repeatable in 17 of 20
   draws (XOR-only: chaotic), capacity 7–25 windowed, 5–10 strict — the baseline for a search over wirings.
9. **Strict against windowed readout:** capacities quoted so far used a 6-sample window, which supplies memory
   itself; with the present sample only `n9` has 24 of 162, not 62. Both are now reported.
10. **Channel equalisation** (`channel.py`, network `q2`, 4-bit input on four channels): the chip reaches the
    software bound of its structure at every noise level and beats the linear equaliser on the unquantised signal
    from 24 dB on (28 dB: 0.0001 against 0.0022).

## Things to remember
- The clock times first written into the notes of the first night were estimates and hours off; they were replaced
  by the data files' times. Look at the clock, do not estimate it.
- `n9`'s capacity is a wired dictionary, not recurrence; rich and repeatable recurrence is the open problem.
- A delay line that runs into the next logic column, or ends far from its node, is late by a fraction of a bit —
  it happened twice (`n8`, `q1`). Check every node against what it was wired for before trusting a network.
- Do not edit a file that queued runs import; do not write down a time without looking at the clock.
