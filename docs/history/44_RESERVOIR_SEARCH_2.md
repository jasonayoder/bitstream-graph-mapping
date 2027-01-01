# 44 Two more reservoir searches, and the tools for the next steps on the chip (2027-01-01)

WORKLOG item 29 ("Yes, do that set up future ideas and code for other future work as well, go go go"), after journal
42. Results: [`results/2027-01-01_reservoir_search_2/`](../../results/2027-01-01_reservoir_search_2/README.md); log:
`pulse_decay/RESERVOIR_NOTES.md`, part 3 (experiments 20–24); plan: `pulse_decay/RESERVOIR_ROADMAP.md`.

## What was done
- **Two searches on board C overnight** (`evolve_res.py`, from a frozen copy of the code): 48 nodes for 5 hours,
  then a second seed of the 24-node search for 3 hours. Every health check passed (14 and 13).
- **In the morning, the tools written the evening before went on a chip for the first time:** the repeat/transfer
  measurement (`measure_res.py` on `boardpool.py`), the configurable bitstream (`design6.py`: one bitstream, many
  networks) with its calibration (`xres.py chain`, new `analyze_chain.py`), and three 12-minute searches with the
  new options (`start_item29_checks.sh`: configurations of one bitstream, a map of networks, a task as the score).
- **A second generation of the configurable cell** (`v2`) after what the calibration of the first showed.

## What came out
- **The first search was not luck.** Seed 2 ends at 20.83 of 24 (first search: 19.6), rebuilt and measured five
  more times each: 20.65–20.88. Same kind of network as the first time: all eight allowed input nodes, half the
  nodes copies (delay lines), 11 nodes in loops, no XOR.
- **48 nodes reach 30.9 of 48** (rebuilt: 30.68–31.10) and were still rising after 826 measurements. The gain over
  24 nodes is processing, not memory (orders 2 / 3 / 4: 12.0 / 9.5 / 3.6 against 8.3 / 6.0 / 0.4; order 1 stays at
  5.8), and the winners stay recurrent (36 of 48 nodes in loops, fewer copies than the random start).
- **A fault in the board runner, found by the first calibration.** `xres.Board.trials` used one variable for the
  configuration argument and for the per-trial fields; after the first upload batch the configuration was gone. Of
  the 200 trials of the first chain calibration only 42 had been configured — the rest ran the all-zero network —
  and the first reading of that data ("pulses erode to nothing by node 15") was mostly this. The same fault would
  have stopped the equaliser search at its second batch. Fixed; a test now runs the runner against a stand-in for
  the upload and fails on the old code. The overnight searches were not affected (they ran from a copy taken
  before the fault was written, and use neither a configuration nor per-trial fields).
- **Calibration of the first configurable bitstream (`v1`), three patterns.** Every node fed the input directly:
  18 of 24 exact copies. One hop (pairs): 9 of 12 copies exact, one sample later. A chain through all 24 nodes:
  half of the signal gone by node 8, nothing left at node 22; in the simulation (rising and falling edges equally
  fast) the same chain loses nothing. Two causes, both in the cell: eight tables in a row that all pass a rising
  edge more slowly than a falling one (journal 37's effect: every pulse gets shorter), and a function cell whose
  output drops for a moment when its second input falls (its two halves switch one table apart).
- **The second generation (`v2`), written, simulated, built and on the chip within the hour:** every stage inverts
  (an edge travels alternately rising and falling, as in the inverter pairs of the delay lines), the function is
  computed side by side. Same configuration bits, same candidate sources as `v1`. On the chip: 23 of 24 exact with
  direct input, 11 of 12 exact over one hop, and the chain carries the whole input to the last node (pulses grow by
  about 1 ns per hop instead of shrinking by several).
- **But a better wire is not yet a better reservoir.** Twelve random networks measured on both bitstreams have
  the same capacity on average (5.45 and 5.21). Whether a search gets further on `v2` is the question of the two
  2-hour searches queued behind the equaliser search (item 30).
- **The three 12-minute checks all ran:** configurations of one bitstream (60 measurements, 5 per minute, 8.9 →
  11.4), a map of networks (18 cells), equalisation as the score (error rate 0.59–0.74 → 0.31; 11 of 75 candidates
  refused by the build because the four-channel shell was too slow with both placement seeds).

## Things to remember
- **A stand-in must sit below the code under test.** The simulated board replaced the whole method that had the
  fault, so every simulation test passed. The new test stands in one level lower (the upload), and checks what
  every stream carries.
- **Look at single trials before believing an average.** The share of ones per trial was either about 60 % or
  exactly 0 — two populations, which the average (16 %) hid and a first explanation (erosion) happily fitted.
- **Whole-sample lags cannot tell the capture from the signal at one node.** A hop is about one sample, so edges
  arrive near the moment the capture register looks; "one sample shorter" at a node can be an exact copy seen at an
  unlucky moment. What settles it is the next node: it cannot show more than what feeds it.
- **The timing model is not the chip.** Hops of lookup tables with short wires are a little faster than
  nextpnr's numbers (24 ns measured against 25.6 ns), but the paths from the input registers over long wires to the
  capture registers behave about 4 ns slower than modelled (or the two clock buffers are further apart than the
  model's 0.8 ns): the five nodes of `v1` that are late on the chip are among the seven whose path the model puts
  at 16.5 ns or more, where one sample is 20.8 ns.
- **Build a design so that the chip's asymmetries cancel.** The first configurable cell was logically right and
  simulated right; it failed on the one property the simulation does not have. Where a signal has to survive many
  stages, make the stages invert in pairs.
- **The GitHub check had been failing since 2026-12-26 without being noticed.** One test (every descriptor must
  have a row in `configs/README.md`) failed for `loop_tangle11`, added with item 22. It went unseen because the
  full fast suite could not be run on yatima — two test files share a name, and where IceStorm is installed pytest
  stopped at collecting them — so only parts of it were run before pushing, and the result on GitHub was not
  looked at. Fixed in this commit: the row, and pytest's import mode (`pyproject.toml`) so that
  `pytest -m "not slow and not hw"` runs here exactly as in CI. Rule from now on: after every push, look at the
  result of the run (`gh run list --limit 3`). Running the whole slow suite in one go then showed a second clash
  of names: `pulse_decay/frames.py` and `timing/bram/loader/frames.py` — whichever a test imported first won, so
  19 pulse-decay tests failed after the loader's test (never seen: CI skips them for lack of the rebuilt nextpnr,
  and here they had only been run alone). The test file now loads its own folder's modules.
- **A number in a launcher is a claim.** The announced equaliser search said 1,000 sequences per measurement;
  working out the uploads (250 against 175) made 700 the better choice. Written into the launcher with the reason.
