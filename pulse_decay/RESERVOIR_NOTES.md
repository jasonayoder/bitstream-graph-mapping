# Reservoir computing on the fabric: lab notes of the night of 2026-12-30/31 (WORKLOG item 26)

(Clock times in this file are the times of the data files; an earlier version carried estimated times that were
hours off — corrected on 2026-12-31.)

What this file is: the running record the user asked for ("give incremental reports on each experiment … research
more papers … be sure to record them"). Every experiment on board C, in order, with what was run, what came out and
what was decided next; and the papers read. Results with figures: `results/2026-12-31_pulse_ring_reservoir/`.

## The target: Haynes et al. 2015
N. D. Haynes, M. C. Soriano, D. P. Rosin, I. Fischer, D. J. Gauthier, "Reservoir computing with a single time-delay
autonomous Boolean node", Phys. Rev. E 91, 020801 (2015), arXiv 1411.1398 (read in full; the arXiv copy — no uploaded
file was found on yatima).
- **Circuit:** one unclocked logic element computing XOR of the input and of its own output fed back through two
  delay lines (T1, T2), on an Altera Cyclone IV. A delay line is a chain of "delay elements" = pairs of inverters
  (a pair, "to correct for an observed asymmetry between the rise and fall times"), 0.59 ns per element, 7–20
  elements (3.75–11.4 ns), fixed by hand to neighbouring logic elements.
- **Protocol:** the node is forced into its fixed point 0; an n-bit word plus a header bit 1 is played at 400 MHz
  (2.5 ns per bit); then the input is 0. The output is sampled at 400 MHz into on-chip memory.
- **Results:** (1) a word starts a long chaotic transient; (2) repeats of the same word agree for a **consistency
  window** of 30–300 ns (Boolean distance over 100 ns windows: same-word distance starts small, rises
  exponentially to the different-word distance; 145 ns for 8 and 11 elements, 215 ns for 20 and 7);
  (3) linear classifiers on 50 consecutive samples (trained by regression, one per word, highest score wins)
  recognise 2-bit words with less than 10 % error for about 70 ns although the word lasts 7.5 ns; error then
  rises to chance (75 %); 3- and 4-bit words similar but worse; 5-bit words not classifiable; (4) the best delays
  (by "effective computational dimensionality" from kernel quality and generalisation rank) were 20 and 7 elements,
  and performance depends strongly on the ratio of the delays.
- **Their reasons for XOR:** flipping any input flips the output (maximal sensitivity); balanced output (no drift
  to all 0 or all 1).

Other papers consulted (abstracts and summaries only):
- D. Canaday, A. Griffith, D. J. Gauthier, "Rapid time series prediction with a hardware-based reservoir computer",
  Chaos 28, 123119 (2018), arXiv 1807.07627: a network of such nodes, readout in clocked logic on the same FPGA,
  prediction of a chaotic series at up to 160 MHz; fading memory tested explicitly. Idea taken: several nodes in
  parallel; the clocked shell around an unclocked reservoir.

## Experiment 1 — the Phase 1 ring as a reservoir at the stream's 1 µs step (design `r1`, `reservoir.py`)
2026-12-30 23:55–23:58, board C, three health checks passed. Impulse stage (64 mixes × 2 polarities × 3 repeats),
drive stage at input densities 0.5 and 0.2.
- **Result: negative.** Perfectly repeatable (repeats disagree in 0.0 % of 2,000 steps) but no memory: on this board
  and bitstream a pulse dies within one step, fills the ring at once, or runs for ever (mixes 15, 29, 30, 40) —
  nothing in between; only one usable state was found (mix 0), memory capacity 1.0 (the present input), XOR and
  parity at chance. Numbers: `results/2026-12-31_pulse_ring_reservoir/summary.md`, figure `reservoir.png`.
- **Why:** the ring forgets within about a microsecond (some tens of laps), the stream firmware feeds one bit per
  microsecond. The reservoir must be driven and sampled on the chip, at its own speed.
- **Decision:** build the paper's circuit with a clocked shell on the chip's 48 MHz oscillator.

## The design for experiments 2 onward (`design4.py`, `frames4.py`, `xres.py`, `analyze_xres.py`)
Per reservoir: node `x = clear ? 0 : in xor a xor b` (one lookup table) and two delay lines of delay elements (two
lookup tables in consecutive logic cells each: inverter pair, or buffer pair). Several reservoirs side by side get
the same input. A shell on the chip's 48 MHz oscillator plays the word (20.8 ns per bit: the paper's 2.5 ns scaled by
the ratio of the gate delays, about 9: one bit is about 4 delay elements in both) and captures per reservoir the node's output and three earlier points of
delay line 1 (about 5, 10, 15 ns earlier) for 128 cycles (2.7 µs); the stream firmware only delivers commands and
fetches the captured bits. Checks: fixed cells and both feedback loops in place, firmware interlock rules, full pin
check. Two things had to be designed around the pin check, without touching it: pin 35 is used only as a clock (of
one toggling register whose toggles mark the stream cycles), and the oscillator's output is taken through ordinary
routing and an in-fabric global buffer (its dedicated route appears to the check as an input at an IO site).
nextpnr's "25 MHz" warning for the 48 MHz clock is the path through the unclocked delay lines themselves, not the
shell. Simulated first (small variant `x0`): no input → nothing; each word → its own transient; repeatable.

## Experiment 2 — the paper's delay pairs, 2-bit words (variant `x1`)
2026-12-31 00:00, 60 trials per word; repeated 00:05 with 100 per word (numbers below). Reservoirs (elements in line
1, line 2): (20, 7) — the paper's best —, (8, 11) — its Fig. 3 —, (17, 18) — its Fig. 2 —, (13, 9).
- All four are active (ones in 46–54 % of the samples) for the whole record: a sustained complex transient.
- **Consistency window:** same-word distance 0.000 at first, converging to the different-word distance (about 0.5)
  after 1,000 / 646 / 1,458 / 1,021 ns. The paper: 30–300 ns — in units of the delay element (0.59 ns there, about
  5.2 ns here, measured in experiment 11) the same range.
- **Classification (node only, 24-sample windows, half of the trials for training):** error below 10 % for classifiers
  starting up to 562 / 333 / 729 / 667 ns after the word's end (the word lasts 83 ns); then rising to chance.
  Figure: `x1_2bit_100.png`.
- **Verdict:** the paper's two results (its Figs. 3 and 5) are reproduced on the iCE40.

## Experiment 3 — the rise/fall asymmetry as a knob (variant `x2`)
2026-12-31 00:04, 100 trials per 2-bit word. Four reservoirs with (20, 7) elements; buffer pairs instead of inverter
pairs in 0 / 25 / 50 / 100 % of the elements.
| Buffer pairs | Ones | Trials back at the fixed point at the end | Consistency window | Error < 10 % until (node; all signals) |
|---|---|---|---|---|
| 0 % | 51 % | 0 % | 833 ns | 438; 562 ns |
| 25 % | 12 % | 100 % | 896 ns | 417; 583 ns |
| 50 % | 7 % | 100 % | 479 ns | 188; 375 ns |
| 100 % | 4 % | 100 % | 312 ns | 125; 146 ns |
- The paper cancels the asymmetry (inverter pairs); here it is put back in doses. It makes the transient fade and
  the reservoir return to its fixed point by itself; a quarter of buffer pairs costs no window. Figure `x2_2bit.png`.

## Experiment 4 — longer words (variant `x1`, 100 trials per word)
| Word | Classes | Chance error | Error < 10 % until, node only (reservoirs 0–3) | all four signals |
|---|---|---|---|---|
| 2 bits | 4 | 75 % | 562 / 333 / 729 / 667 ns | 625 / 375 / 938 / 688 ns |
| 3 bits | 8 | 88 % | 354 / 229 / 604 / 604 ns | 479 / 333 / 833 / 667 ns |
| 4 bits | 16 | 94 % | 271 / 104 / 396 / 521 ns | 417 / 250 / 625 / 604 ns |
- (Corrected 2026-12-31: these times count from the end of the word, which is one and two samples later for 3 and
  4 bits; the first version counted all from the 2-bit word's end and was 21 and 42 ns too long.)
- As in the paper, more bits are harder and held for a shorter time; unlike the paper's 5-bit limit, 16 classes are
  still separated here for about half a microsecond. Figures `x1_3bit.png`, `x1_4bit.png`.

## Experiment 5 — a running input (variant `y1`, `xres.py stream`, `analyze_xstream.py`)
2026-12-31 00:10. The design was extended: a go frame can carry a whole input sequence (64 bits, played at 48 Mbit/s),
no header. 2,000 random sequences, 100 of them five times; reservoirs (20, 7; 5, 2 buffer pairs), (17, 18; 4, 4),
(13, 9; 3, 2), (17, 18; none). Linear readout of the last three samples of the captured signals, fitted on 1,200
sequences, tested on the other 800.
- **Result: mostly negative.** Under a dense running input these lightly damped reservoirs are chaotic: repeats of
  the same sequence differ in 25–27 % of the samples while the input runs (growing with the time since the reset —
  no echo state property); recall of the last three bits about 57 % correct, XOR and parity at chance. The exception:
  (17, 18; 4, 4): 9 % of samples differ, recall 82–86 %, settles after the input. Figure `y1_stream.png`.
- **Decision:** more damping (more buffer pairs), and let the readout see points all along both delay lines.

## A failed measurement — variants `y2`, `y3` (4 reservoirs × 12 signals × 80 samples = 3,840 captured bits)
2026-12-31 00:14. The captures came back corrupted (whole signals zero, long runs of equal bits). Found with a new
sanity check in `xres.py`: the node's first three samples must be 0, 0 and the first input bit — true in 100 % of the
trials of every earlier experiment (re-checked), in 30–50 % for `y2`. Cause not established (the capture memory is
the only difference in size: 2,048 bits and 1,536 bits work, 3,840 do not; the chip is 81 % full). The data are
discarded; the variants are split in halves (`y4`, `y5`: 1,920 bits), which pass the check in 100 % of the trials.

## Experiment 6 — a running input, stronger fading, 12 signals per reservoir (variants `y4`, `y5`)
2026-12-31 00:20. Captured per reservoir: the node, 7 points along line 1, 4 along line 2. Same protocol as
experiment 5.
| Reservoir (elements; buffer pairs) | Repeats differ (input running) | Memory capacity | Recall 0 / 2 / 4 / 6 / 8 back | XOR of bits 1, 2 back | XOR of bits 3, 4 back | Parity of 3 |
|---|---|---|---|---|---|---|
| 17, 18; 4, 4 (24 %) | 17.8 % | 0.96 | 64 / 65 / 68 / 65 / 53 % | 51 % | 52 % | 50 % |
| 17, 18; 6, 6 (35 %) | 4.7 % | 5.74 | 90 / 95 / 93 / 87 / 66 % | 69 % | 84 % | 50 % |
| 17, 18; 9, 9 (50 %) | 2.0 % | 5.96 | 96 / 96 / 96 / 86 / 70 % | 85 % | 88 % | 46 % |
| 20, 7; 10, 4 (50 %) | 11.7 % | 1.02 | 68 / 68 / 65 / 60 / 54 % | 62 % | 53 % | 53 % |
| perfect linear memory of the inputs | — | 13 | 100 % | 50 % | 50 % | 50 % |
- **A working reservoir on a running input:** with half of the elements as buffer pairs the (17, 18) reservoir is
  driven by its input (2 % of samples differ between repeats), a linear readout tested on unseen sequences recalls
  the last five bits at 96 % and computes XOR of two earlier bits at 85–88 %, which no linear function of the inputs
  can (50 %). The fading knob moves the reservoir from chaos (24 % buffers) to input-driven (35–50 %).
- Parity of three bits is at chance: the node is XOR, so sums modulo 2 of two delayed inputs appear as signals, but
  the particular triple asked for does not within the three-sample window.
- The delay pair matters as in the paper: (20, 7) with the same share of buffers is much worse than (17, 18).
- Figures `y4_stream.png`, `y5_stream.png`.

## Experiment 7 — scan of delay pairs and fading on a running input (variants `y6`–`y9`)
2026-12-31 00:25–00:34, 2,000 sequences each.
| Reservoir (elements; buffer pairs) | Repeats differ | Memory capacity | XOR 1, 2 / 3, 4 back |
|---|---|---|---|
| 17, 18; 13, 13 (76 %) | 2.2 % | 5.83 | 56 / 79 % |
| 17, 18; 17, 18 (100 %) | 1.7 % | 5.41 | 69 / 77 % |
| 13, 9; 6, 4 (45 %) — second build | 17.8 % | 0.74 | 52 / 53 % |
| 13, 9; 13, 9 (100 %) — second build | 5.4 % | 1.95 | 76 / 68 % |
| 8, 11; 4, 5 (47 %) | 19.6 % | 0.63 | 69 / 53 % |
| 20, 19; 10, 10 (51 %) | 2.8 % | 4.57 | 50 / 75 % |
| 12, 13; 6, 6 (48 %) | 4.5 % | 4.11 | 80 / 77 % |
| 24, 25; 12, 12 (49 %) | 1.7 % | 7.75 | 84 / 87 % |
- Long, nearly equal delays with about half buffer pairs are best. Decision: longer still (experiment 9).
- **The capture failure again, and its nature:** the first build of `y7` returned all zeros (sanity check 48.6 % =
  coin flips). Rebuilt with nextpnr seed 2 (`PULSE_SEED=2`, new in `build.py`) the same design passes in 100 % of
  the trials. So the failure depends on placement and routing: some placements break the 48 MHz capture shell
  (which path is not found — nextpnr's timing report is dominated by the unclocked delay lines). The same very
  likely explains `y2` and `y3`. Rule from here on: a build counts only if the sanity check is 100 %.

## Experiment 8 — the echo state property, directly (`xres.py esp`, `analyze_xesp.py`)
2026-12-31 00:30 (variants `y4`, `y9`; 300 pairs each) and 00:40 (`y12`, 400 pairs). Pairs of sequences with
different first 32 bits and the same last 32 bits; the first of a pair run twice (floor).
| Reservoir | Differ before the inputs agree | 100–300 ns after | 300–600 ns after | Floor |
|---|---|---|---|---|
| 17, 18; 4, 4 (`y4`) | 47 % | 46 % | 45 % | 34 % |
| 17, 18; 9, 9 (`y4`) | 43 % | 14 % | 5.7 % | 2.5 % |
| 12, 13; 6, 6 (`y9`) | 44 % | 18 % | 11 % | 5.9 % |
| 24, 25; 12, 12 (`y9`) | 44 % | 15 % | 6.3 % | 1.8 % |
| 17, 18; 9, 9 (`y12`) | 45 % | 22 % | 15 % | 7.1 % |
| 48, 49; 24, 24 (`y12`) | 42 % | 20 % | 11 % | 1.6 % |
- Damped reservoirs forget a different past (time constant some hundreds of nanoseconds); the lightly damped one
  does not. The same nominal reservoir (17, 18; 9, 9) behaves differently in two builds (`y4`, `y12`): placement
  and routing matter, as everywhere in this project.

## Experiment 9 — longer delays (variants `y10`, `y11`), and the final pair (`y12`)
2026-12-31 00:37–00:40.
| Reservoir | Repeats differ | Memory capacity | Recall 8 back | XOR 1, 2 / 3, 4 back |
|---|---|---|---|---|
| 36, 37; 18, 18 | 1.5 % | 7.73 | 89 % | 50 / 50 % |
| 48, 49; 24, 24 | 1.1 % | 8.98 | 89 % | 51 / 87 % |
| both (`y10`) | — | 10.14 | 95 % | 51 / 90 % |
| 24, 25; 8, 8 (33 %) | 7.1 % | 2.63 | 64 % | 50 / 71 % |
| 24, 25; 24, 25 (100 %) | 0.9 % | 6.89 | 80 % | 52 / 80 % |
| `y12`: 17, 18; 9, 9 and 48, 49; 24, 24, 4,000 sequences | 4.2 / 0.9 % | 9.38 | 91 % | 79 / 88 % |
- Memory grows with the delay (the line simply holds more bits); the long lines lose the XOR of the two most recent
  bits (their captured points are further apart), which the short reservoir supplies — hence the final pair.

## Where this leaves the question
Feasible, shown on one board in one night: the paper's results reproduced; a fading knob the paper did not have;
the echo state property measured; nine bits of memory and XOR of earlier bits at 48 Mbit/s on unseen sequences.
Open: the capture shell's placement sensitivity; other boards; drift with temperature (the pulse ring's balance
moved by a step a day); endless input instead of 64-bit sequences; a readout on the chip (as Canaday et al.);
parity of three; and the project's own question — evolving the reservoir's wiring in the bitstream instead of
writing it in Verilog.


# Part 2 — foundations and benchmarks (WORKLOG item 27; 2026-12-31 from 01:00, board C)

## Experiment 10 — the capture-shell fault, found and fixed (`design5.py`)
- **Symptom pinned down:** a new shell with block-RAM capture lost the first input bit in the full-size build while
  the small build was right on the board and both were right in simulation — so not logic but timing.
- **Cause:** nextpnr cannot be told that a path is untimed. It took register → unclocked reservoir → capture
  register for a 48 MHz path that fails hopelessly, and stopped optimising the shell's real paths. With the reservoir
  paths out of the report, the first shell's logic reached only 36–45 MHz in the larger builds.
- **Fix:** the two registers that drive the network sit on a second global buffer of the same oscillator (paths
  between two clocks are not timed); block-RAM capture instead of a 3,840-flip-flop shift register; a flatter
  command parser; `build.py` refuses a bitstream whose shell does not reach 48 MHz with 10 % margin.
- **Evidence:** six placement seeds of variant `n1`: shell 68–73 MHz, capture check 100 % of 300 trials each.
- **The same reservoir in six placements** (300 sequences each, so less training data than before): memory capacity
  of both nodes together 6.5–8.0; repeats differ in 5.7–9.5 % (short node) and 0.8–2.0 % (long node); XOR of bits
  1, 2 back between 50 % and 77 %. Placement changes performance, most of all for single nonlinear tasks.

## Experiment 11 — the real delay of a lookup table
From the points captured along the first night's delay lines (variant `y12`) and along a plain inverter-pair line
(`n8`): the output appears one sample (20.8 ns) later every 8 lookup tables: **2.6 ns per lookup table, 5.2 ns per
delay element, one input bit = 4 elements** (earlier notes assumed 3.4 ns per element). On half-buffer lines the
signal is no longer recognisable after about 55 lookup tables (150 ns): the far half of the 48/49-element lines
carried little.

## Experiment 12 — random XOR networks of 12 nodes (variants `n2`–`n5`, 2,000 sequences each)
Mostly feed-forward (a quarter of the links may go backwards), and one with 60 % backward links; half buffer pairs.
- **Poor.** Repeats differ in 4–26 % of the samples (feedback without strong fading is chaotic); memory capacity
  0.4–1.7; recall of the present bit only about 70 %.
- **Why the memory is poor even where it is repeatable:** an XOR node scrambles its input with its other sources, and
  recovering the input from that is itself an XOR — which a linear readout cannot do.
- One network (`n4`) reads out the parity of three and of four bits at 73 %: the first design above chance there.

## Experiment 13 — structured networks (variants `n6`, `n7`, then `n8`)
A plain delay line with a captured point per bit (the memory), feed-forward XOR nodes on delayed copies of the
input (cannot be chaotic), one damped feedback node.
- `n6`, `n7` (ten XOR nodes with random delays): memory capacity 12.4 and 12.1 (the measure's maximum here is 13),
  every one of the last seven bits recalled at 99.9–100 %; XOR of two earlier bits at 100 % where a matching node
  exists, parity of three about 54 %: the readout can only use combinations the network wires up.
- `n8` (every pair with a gap of 1–5 bits and every triple within 6 bits, each on its own delay lines): pairs 100 %,
  parity of four 100 %, but parity of three only 72 %. Checked node by node: half of the triple nodes did not compute
  the parity they were wired for — a line that runs on into the next logic column, or ends far from its node, arrives
  a fraction of a bit late.

## The benchmark: processing capacity by order (`analyze_xwalsh.py`)
For a binary input every function of the last 8 bits is a weighted sum of the parities of the subsets of those bits,
and for a random input these are uncorrelated. So the r² with which each subset's parity can be read out, summed, is
the information processing capacity (J. Dambre, D. Verstraeten, B. Schrauwen, S. Massar, "Information processing
capacity of dynamical systems", Sci. Rep. 2, 514, 2012 — cited from memory, to be checked), split by order: order 1
is the memory capacity, orders 2–4 are nonlinear processing. Linear readout of the last 6 samples, unseen sequences.

## Experiment 14 — the aligned network (variant `n9`)
One chain carries the input: node k is node k − 1 one bit later (three inverter pairs and a buffer; with the node's
own table eight lookup tables); every XOR node reads chain nodes by direct wires. 29 nodes, 197 fixed lookup tables
(`n8`: 1,166).
| Variant | Order 1 (8 bits) | Order 2 (28 pairs) | Order 3 (56 triples) | Order 4 (70 quadruples) | Total (of 162) |
|---|---|---|---|---|---|
| `y12`: two damped feedback nodes (first night's best) | 7.4 | 4.3 (2 at ≥ 90 %) | 0.3 (0) | 0.0 (0) | 12.0 |
| `n4`: random network | 2.7 | 3.9 (0) | 3.3 (0) | 1.4 (0) | 11.3 |
| `n6` / `n7`: delay line + random XOR nodes | 8.0 | 8.2 (7) / 10.5 (10) | 8.4 (6) / 7.5 (5) | 1.9 (1) / 0.9 (0) | 26.5 / 26.9 |
| `n8`: systematic, separate delay lines | 8.0 | 16.9 (16) | 15.9 (9) | 7.7 (6) | 48.6 |
| `n9`: systematic, one aligned chain | 8.0 | 20.1 (20) | 30.1 (30) | 4.0 (4) | 62.2 |
- `n9` standard tasks: recall 100 % for all of the last eight bits; XOR of bits 1, 2 back 100 %; **parity of three,
  four and five consecutive bits 100 %** (the target of this step); the feed-forward nodes' repeats differ in 0.00 %
  of the samples, the feedback node's in 4.7 %.
- What this is and is not: the feed-forward part is a fixed dictionary of XOR combinations — reliable, finite
  memory, capacity bought node by node. The recurrent part (damped feedback) adds memory beyond the chain but
  little nonlinear capacity so far. Getting both from recurrence is the open problem (and the natural target for
  evolving the wiring).

## Experiment 15 — the paper's figure of merit: kernel quality and generalisation (`xres.py kernel`, `analyze_xkernel.py`)
2026-12-31 02:19–02:22. Per design 4 draws of 48 sequences that differ in their last 32 bits (kernel quality K) and
48 that differ only in their first 32 bits (generalisation G), each run three times (majority); state = all captured
signals at the last three samples; rank / 48.
| Design | K | G | Δ = K − G (plain rank) | Δ (effective rank) |
|---|---|---|---|---|
| `n1`: two damped feedback nodes | 1.00 | 0.82 | +0.18 | +0.31 |
| `n4`: random 12-node XOR network | 1.00 | 1.00 | 0.00 | +0.14 |
| `n9`: aligned network | 1.00 | 0.33 | +0.67 | +0.65 |
- All separate recent inputs completely; they differ in how much of the distant past is still in the state. The
  aligned network's remaining 0.33 is its one feedback node. (The paper's best: its effective dimensionality of about
  90 ns in a consistency window of 215 ns corresponds to Δ ≈ 0.4.)

## Experiment 16 — longer words (variants `n1`, `n9`; 60 trials per word, 8 bits: 30)
2026-12-31 02:23–02:31. Error below 10 % after the word's end, all captured signals:
| Words | Classes | `n1` (two damped feedback nodes) | `n9` (aligned network) |
|---|---|---|---|
| 4 bits | 16 | 125 / 271 ns (node 0 / node 1) | 125 ns |
| 5 bits | 32 | 104 / 250 ns | — |
| 6 bits | 64 | 0 / 0 ns | 104 ns |
| 8 bits | 256 | — | 42 ns |
- The damped designs trade the first night's long chaotic transient (4-bit words for 104–521 ns) for repeatability:
  an isolated word fades fast. `n9` still tells 256 words apart for two samples after the word, as long as the
  word is inside its 10-bit chain. The paper's reservoir could not classify 5-bit words at all.
- An accident on the way: a design file was edited while a background chain of runs was importing it; the chain
  broke after its first run and was restarted as one script. Rule: no edits to imported files while runs are queued.

## Experiment 17 — recurrence with nodes that lose information: random Boolean networks (variants `b1`–`b5`)
2026-12-31 02:31–02:39. 24 nodes, each a random two-input function of two random nodes one or two bits earlier
(delays aligned to the input bit: 8 or 16 lookup tables including the node), the first four XOR the input on;
functions drawn from the seven that keep the all-zero state fixed (AND, OR, the two "a and not b", the two copies,
XOR). 2,000 sequences each.
| Variant | Functions | Repeats differ (median over the nodes; range) | Capacity order 1 / 2 / 3 / 4 | Total |
|---|---|---|---|---|
| `b1` | all seven (draw 1) | 17.5 % (1.4–26.9) | 3.6 / 1.0 / 0.2 / 0.0 | 4.8 |
| `b2` | all seven (draw 2) | 1.3 % (0.0–5.9) | 8.0 / 0.6 / 0.0 / 0.0 | 8.6 |
| `b3` | all seven (draw 3) | 0.00 % (0.00–0.19) | 8.0 / 3.0 / 0.0 / 0.0 | 11.0 |
| `b4` | XOR only (wiring of draw 1) | 36.3 % (32.9–38.7) | 0 / 0 / 0 / 0 | 0.0 |
| `b5` | no XOR, no copies (wiring of draw 1) | 2.3 % (0.2–4.7) | 7.7 / 9.6 / 1.0 / 0.0 | 18.3 |
- **Recurrence can be repeatable:** with functions that lose information (AND, OR) a recurrent network follows its
  input — `b3` repeats exactly — while the same wiring with XOR only (`b4`) is fully chaotic. The node function
  decides, as the theory of random Boolean networks says (order for biased functions, chaos for sensitive ones).
- **But random recurrence is not rich:** capacities of 5–18 against 62 for the wired dictionary `n9`; nothing above
  order 2. These random networks are the baseline that a search over wirings has to beat.

**The scan (variants `s10a`–`s17b`, 2026-12-31 02:41–02:58, 1,200 sequences each):** sixteen more random Boolean
networks — eight with all seven functions ("a"), eight with AND/OR types only ("b").
| | Repeatable (repeats differ in < 3 % of samples) | Capacity: lowest / median / highest |
|---|---|---|
| all seven functions | 6 of 8 | 6.7 / 11.8 / 15.5 |
| AND/OR types only | 8 of 8 | 7.6 / 13.7 / 25.5 (`s14b`: 8.0 / 12.7 / 4.4 / 0.4 by order) |
So random wiring gives a repeatable recurrent network most of the time, with a capacity of 7–25 (windowed readout).

## A caveat on every capacity so far: the readout's window (found 2026-12-31 03:00)
The capacities above come from a readout that sees the last 6 samples of every signal (the standard tables: 3), as
the paper's classifiers see 50. A window supplies memory by itself: a signal that shows some combination of bits
shows the same combination of earlier bits one sample earlier. The usual definition lets the readout see only the
present state. `analyze_xwalsh.py` now gives both:
| Design | Strict (present sample): order 1 / 2 / 3 / 4, total | Windowed (6 samples): total |
|---|---|---|
| `y12`: two damped feedback nodes | 5.6 / 1.4 / 0.2 / 0.0 = 7.2 | 12.0 |
| `n4`: random XOR network | 0.8 / 1.1 / 1.1 / 0.5 = 3.5 | 11.3 |
| `n6`: delay line + random XOR nodes | 7.1 / 4.6 / 3.5 / 0.7 = 15.8 | 26.5 |
| `n8`: systematic, separate lines | 8.0 / 5.2 / 6.6 / 3.2 = 23.0 | 48.6 |
| `n9`: systematic, aligned chain | 8.0 / 5.3 / 10.1 / 1.0 = 24.4 | 62.2 |
| `b3`, `b5`: random Boolean networks | 5.0, 5.7 | 11.0, 18.3 |
| `s14b`: best of the scan | 5.3 / 4.0 / 1.0 / 0.1 = 10.4 | 25.5 |
The order of the designs is the same either way; the numbers to quote for "the reservoir alone" are the strict ones.

## Experiment 18 — channel equalisation (`channel.py`, `xres.py equal`, `analyze_xeq.py`; variants `q1`, `q2`)
2026-12-31 03:04–03:21. The benchmark of Jaeger and Haas (Science 304, 78, 2004; coefficients as commonly quoted,
from memory — to be checked against the source): symbols −3, −1, 1, 3 through a linear channel with ten echoes, a
distortion (q + 0.036 q² − 0.011 q³) and noise; recover the symbol two steps back. The channel output is quantised to
4 bits (uniform over ±5) and fed in as four parallel bits per step — the first use of several input channels.
- **The network** (102 nodes, 326 lookup tables): per input bit an aligned chain of 8 bits; at each of the chain
  positions 1–6, XOR nodes over all 11 subsets of two or more of the four bits. The parities of a sample's bits are
  a complete basis for the functions of that sample, so a linear readout can apply any function to each of the last
  six samples and add them up — the structure that inverts "linear filter, then distortion".
- **First build (`q1`): worse than its own input bits** (24 dB: error rate 0.0068 against 0.0046). Checked node by
  node: the fourth chain crossed a column boundary and ran a whole bit late from its third position on, and the
  chains drifted late along their length (each hop went forward nine cells and back seven); 35 of the 66 XOR nodes
  computed something else than wired. Fix (`q2`): every chain in its own column, and a node's table placed right
  behind its delay line (new options `newcol`, `lines_first`); then all 36 chain nodes are exact and 64 of 66 XOR
  nodes.
- **Result (`q2`; 1,500 stretches of 64 symbols per noise level, 33,000 test symbols; readout of the present state
  only):**
| Equaliser | 16 dB | 20 dB | 24 dB | 28 dB | 32 dB |
|---|---|---|---|---|---|
| none | 0.138 | 0.108 | 0.094 | 0.089 | 0.087 |
| linear, real-valued input, 8 taps | 0.0202 | 0.0055 | 0.0028 | 0.0022 | 0.0018 |
| linear, input quantised to 4 bits | 0.0319 | 0.0095 | 0.0037 | 0.0020 | 0.0018 |
| the input bits only | 0.0312 | 0.0091 | 0.0035 | 0.0018 | 0.0016 |
| software bound for this structure | 0.0283 | 0.0062 | 0.0014 | 0.0001 | 0.0000 |
| **reservoir on the chip** | 0.0287 | 0.0065 | 0.0014 | 0.0001 | 0.0000 |
- The reservoir reaches the software bound of its structure at every noise level, and from 24 dB on it beats the
  linear equaliser that sees the unquantised signal (2 times at 24 dB, about 20 times at 28 dB; at 32 dB no error
  in 33,000 symbols against 0.18 %). At 16–20 dB the 4-bit quantisation costs more than the nonlinearity gains.
- What it is: again a wired dictionary (chains and XOR nodes, no feedback), sized for the task; the benchmark shows
  that the unclocked hardware computes it exactly and at 48 million samples per second, not that a random reservoir
  would have found it.

# Part 3 — searching over wirings (WORKLOG item 28; 2026-12-31 from 11:00, board C)

## Experiment 19 — mutation and selection on random Boolean-network reservoirs (`evolve_res.py`)
User: "Lets continue work on board C, mutating rand bns". The search: 24-node networks as in experiment 17; score =
strict processing capacity (readout of the present sample; at most 24, the number of captured signals) measured on
the chip with 700 fresh random sequences; four parents, children with one to three mutations (another source,
another function, another delay, input on or off), three being built at any time, each measured when ready; the
best is measured again every eight measurements; twelve random networks as the start and baseline.
- Started 2026-12-31 11:10 for three hours (after three false starts within ten minutes, each ended with the board
  released and its health check passed: the running process did not know the new network's name; a bookkeeping
  slip dropped bitstreams waiting to be measured; a build worker read the list of networks while it was being
  written). About 12 s per measurement.
- First half hour: the twelve random networks score 1.6–7.3 (strict); after 34 measurements the best are at 8.0.
- **Ended 14:17 after 687 measurements of 645 networks** (12 health checks, all passed). Best so far: 8.0 after 25
  measurements, 12.2 after 50, 14.0 after 100, 17.2 after 200, 19.2 after 400, 19.65 at the end; 94 % of the mutated
  networks beat the best random one (7.3).
- **Confirmed 14:27–14:33** on rebuilt bitstreams with fresh sequences: the four final parents 19.26–19.71 in 20
  measurements (windowed 42–43, repeats differ 0.4–0.5 %); three random start networks 6.5–7.3.
- **Composition, random start → final parents:** input nodes 4 → 8 (the allowed maximum), copy functions 3.4 → 7.5,
  XOR 1.7 → 2.5, nodes in feedback loops 19.6 → 11 of 24, two-bit delays 14.5 → 20 of 48. Line of descent of the
  best: 33 steps from the best random network (21 source changes, 16 function changes, 13 input changes).
- **The best network on 2,000 sequences:** recall of the last seven bits 99.8–100 %, XOR of bits 1, 2 back 98.9 %,
  of bits 3, 4 back 90.6 %, parity of three 62 %.
- **Next candidates:** a second seed and a longer run (it was still creeping up); a larger network or more captured
  signals (the limit is the number of signals); other scores (windowed, a task such as equalisation); the other
  boards after 2027-01-02 (does a network evolved on C work on A?); mutating the bitstream directly.

## Item 29 (2026-12-31 23:08 onward): two more searches, and groundwork
- **Running on board C** from a frozen copy of the code (`snapshot_run.sh`, `start_item29.sh`): a 48-node search for
  5 hours (`runs/pulse_decay/evo_C48/`), then a second seed of the 24-node search for 3 hours
  (`runs/pulse_decay/evo_C_seed2/`). After 35 minutes the 48-node search stood at 18.1 (its twelve random networks:
  2.9–13.2; about 24 s per measurement).
- **Groundwork written while they run** (all tested on simulated boards, `xres.SimBoard`; on the chip since the
  morning of 2027-01-01, experiments 21–24 below): `boardpool.py` (a worker process per board) under `evolve_res.py`
  (several boards with the worst board as the score; start networks from another search; scores `nonlinear`,
  `parity3`, `windowed`; a task as the score: channel equalisation with four input channels; `--qd`: a map of
  networks over memory and nonlinearity; `--vrc`: configurations of one bitstream) and `measure_res.py` (the
  transfer test); `design6.py` / `frames6.py` (one bitstream, many networks: built, checked, simulated);
  `rescore_res.py` (a finished search under other yardsticks; a fixed readout on later measurements);
  `analyze_xwalsh.py` with span and order as options. Plan and status of every next step:
  `RESERVOIR_ROADMAP.md`.
- **Two things learnt without the board:** (1) a readout trained on the first measurement of a final parent of the
  first search stays valid on seven later measurements within 36 minutes (19.43–19.65 against 19.35–19.53 with
  their own readouts) — no drift on that scale; (2) a function mutation is a 4-bit patch of one logic tile of the
  bitstream, a source mutation changes 148 of 828 tiles (roadmap, step 13).

## Experiment 20 — the two searches of item 29 (`evolve_res.py`; board C, 2026-12-31 23:08 to 2027-01-01 07:10)
Results: `results/2027-01-01_reservoir_search_2/` (`nodes48.*`, `seed2.*`); journal 44.
- **48 nodes, 5 hours:** 826 measurements of 775 networks; random start 2.9–13.2 (median 6.5); best so far 16.9
  after 50, 25.2 after 200, 28.5 after 400, 30.94 at the end (limit 48), +1.0 in the last hour. Final parents
  30.8–30.9; by order 5.8 / 12.0 / 9.5 / 3.6; windowed 65–67; repeats differ 0.1–0.3 %. Winners: 16 input nodes (of
  16 allowed; start 8), 4.0 copy nodes (start 6.7), 36 of 48 nodes in loops (start 36.2) — recurrent, unlike the
  24-node winners.
- **24 nodes, seed 2, 3 hours:** 748 measurements of 702 networks; random start 1.4–13.7 (median 4.0; one lucky
  network at 13.7, ancestor of all winners); best 17.2 after 50, 19.7 after 200, 20.83 at the end (limit 24). By
  order 6.1 / 8.0–8.6 / 5.8–6.2 / 0.3–0.5; windowed 45.7. Winners: 8 inputs, 11.8 copies, 11 nodes in loops, no
  XOR — the same kind of network as seed 1 (19.6).
- 14 and 13 health checks passed, no failed measurement, no candidate refused by the build.

## Experiment 21 — repeat measurements with the new tool (`measure_res.py`, first run on a chip; 07:31–07:50)
Rebuilt from their descriptions, five measurements each with fresh sequences: the 48-node parents 30.68–31.10
(e0688 31.01, e0771 30.90, e0744 30.85, e0727 30.72), two of its random networks 7.6 and 13.2; the seed-2 parents
20.65–20.88, two random networks 4.8 and 13.7. Rebuilt bitstreams are bit-identical to the search's (SHA-256 of
e0744 and e0771 compared).

## A fault, found 2027-01-01 07:55 — the configuration reached only the first upload batch
`xres.Board.trials` used the name `extra` for the configuration argument and, inside its loop, for the per-trial
fields. After the first batch of 6 streams the configuration argument was an empty dictionary: the streams went
out without a configuration frame. Seen as: node 0's share of ones per trial was about 60 % in the first 42 trials
and exactly 0 in the other 158. With per-trial fields (the equalisation task) the second batch would have raised a
`TypeError`. Introduced 2026-12-31 23:42 with the configuration argument; the overnight searches ran from a copy
taken at 23:08. Fixed (two names), with a test that runs the runner against a stand-in for the upload
(`test_board_runner_sends_the_configuration_with_every_stream_of_every_batch`; it fails on the old code).

## Experiment 22 — calibration of the configurable bitstream (`xres.py chain --pattern …`, `analyze_chain.py`)
Per node: the number of samples after which a rising and a falling step of the input show (found by trying all
pairs), the overlap of the node's ones with that prediction, and the node's ones relative to the input's.
- **`v1`, pattern `inputs`** (every node passes the input on; 100 trials): 18 of 24 exact at sample 2; nodes 0, 6,
  7, 11 show the falling edge a sample late, node 16 both edges. These five are among the seven nodes with the
  longest modelled path from input register to capture register (15.3–16.0 ns before the register's set-up time;
  the others 12.8–15.0 ns): edges arrive about one sample period (20.8 ns) after they were launched.
- **`v1`, `pairs`** (one hop): 9 of 12 copies exact; they arrive one sample later, or two for nodes 5, 11, 17, 23
  (their hop crosses into the next column: 3.8–4.5 ns more wire in the model).
- **`v1`, `chain`** (200 trials): ones relative to the input 95 % at node 5, 71 % at nodes 6–7, 56 % at 8, 45 % at
  9, 21 % at 10, 13 % at 13, 2 % at 18, 0 at 22. No exact node. Rise lags 2, 4, 4, 6, 7, 8, … 17 at node 13: 1.15
  samples (24.0 ns) per hop; the model says 25.0 ns (25.6 with the two longer hops).
- **The same chain in the timing simulation** (2.3 ns per table, both edges alike): all 24 nodes keep about half
  ones; nodes 0, 1, 3, 4, 5 exact, later nodes differ in single bits — the function cell's gap (`q` = `p` or both
  inputs: when the second input falls while the first is 1, `p` rises one table later than the other half falls).
- **`v2`** (every stage inverts; function side by side; 912 cells; placement seed 2, shell 58 MHz): `inputs` 23 of
  24 exact (node 16: overlap 0.82); `pairs` 11 of 12 exact; `chain`: every node at 100–149 % of the input's ones,
  nodes 0–2 and 5–9 exact, from node 16 on every pulse one sample longer (so pulses grow by roughly 1 ns per hop);
  1.13 samples (23.5 ns) per hop over all 24 nodes.

## Experiment 23 — the same networks on both configurable bitstreams (`measure_res.py --also-vrc v2`; 08:57–09:04)
Twelve random networks (the start of the `v1` check) and the four final parents of that check, one measurement on
each bitstream, turn and turn about. Random: mean 5.45 on `v1`, 5.21 on `v2` (medians 5.1 and 5.1; `v2` higher in
4 of 12; single networks differ by up to 5.2). Evolved on `v1`: 11.4 on `v1`, 9.4 on `v2`. Repeats differ 2.2 % and
2.5 %. Carrying signals further does not by itself raise a random network's capacity.

## Experiment 24 — three 12-minute searches with the new options (`start_item29_checks.sh`; 08:15–08:54)
Tests of the tools on a chip. `--vrc v1`: 60 measurements, random 0.9–8.9, best 11.4, 69 % of the mutants above
the best random one. `--qd`: 47 measurements, 18 cells, best total 9.5. `--task equal` (24 nodes, 24 dB): 64
measurements, random error rates 0.59–0.74, best 0.31 (input bits alone 0.004, linear equaliser 0.003, software
bound 0.0015); 11 of 75 candidates refused by the build (shell 51.6–52.2 MHz with both seeds; 48-node random
networks with four channels: 9 of 9 built).

## Item 30 (2027-01-01 09:06–19:08 on board C, `start_item30.sh`)
A 6-hour search for a channel equaliser (48 nodes, 24 dB, 700 sequences per measurement), then a 2-hour search on
each configurable bitstream (`v2`, then `v1`) from the same twelve random networks: experiments 25–27 below.

## Experiment 25 — a search judged by a task: channel equalisation (`evolve_res.py --task equal`; 09:06–15:06)
Results: `results/2027-01-01_equaliser_search/`; journal 45.
- 48 nodes, 24 dB, 700 stretches per measurement (15,400 test symbols); 1,090 measurements of 1,023 networks, 19
  health checks passed, no candidate refused by the build.
- Error rate: random start 35–74 % (median 68 %); best so far 21 % after 50 measurements, 8.2 % after 200, 6.7 %
  after 400, 4.2 % after 800, 3.4 % from measurement 900 to the end. By the hour: 9.8 / 6.8 / 6.0 / 4.6 / 3.4 /
  3.4 %. Rebuilt and measured five more times: 3.4–3.6 % (random networks 36 % and 66 %).
- Yardsticks on the same stretches (means over the run): input bits of the last 8 steps alone 0.42 %, linear
  equaliser on the unquantised signal 0.30 %, software bound 0.15 %. Hand-made `q2` (102 nodes): 0.14 %.
- Winners: 16 input nodes (start 8), 6 copies, 32 AND-type and 10 OR nodes (start: 29 and 9), XOR 0.2 (start 3.8),
  37 nodes in loops.
- **Which bits the best network holds plainly** (`analyze_taps.py`, share of samples in which some node equals the
  bit; channel 0 = most significant): channels 0, 1, 2 at 0, 1, 2 steps back: 1.00; three steps back 0.94, 0.70,
  0.99; further back 0.58–0.75; channel 3: 0.85 at the present step, 0.52–0.71 otherwise. 9 of 32 plain copies;
  the best random network has 1 (channel 1, present step).
- Reading: an input node of `boolean_net` outputs (function of two other nodes) XOR (input bit); plain only if
  the function is silent. All five plain input nodes of the best network have AND-type functions.

## Experiment 26 — a search on each configurable bitstream (`evolve_res.py --vrc`; 15:07–19:08)
Results: `results/2027-01-01_configurable_bitstream_search/`; journal 45. Both from the twelve random networks of
the morning's check (`--seed-from … --random 0`), 2 hours, 582 measurements each (291 per hour).
- `v2`: start 1.5–8.1; best 11.6 after 50, 13.0 after 200, 15.8 after 400, 16.67 at the end; final parents
  16.5–16.7 (5.8–6.2 / 8.1–8.2 / 1.7–1.9 / 0.5–0.8; windowed 35).
- `v1`: start 0.9–8.9; best 11.4 / 15.2 / 17.9, 18.44 at the end; final parents 18.4 (6.0–6.3 / 8.5–8.8 / 3.1–3.6
  / 0.2–0.3; windowed 43–45).
- Built networks for comparison (best after 50 / 200 / 400; end): 12.2 / 17.2 / 19.2; 19.7 (first search) and
  17.2 / 19.7 / 20.4; 20.8 (second seed).

## Experiment 27 — each search's winners on both bitstreams (`measure_res.py --also-vrc`; 19:37–19:47)
Three measurements each. Found on `v1`: 18.35–18.45 on `v1`, 16.94–17.08 on `v2` (by order on `v1` 6.1 / 8.7 / 3.3 /
0.2, on `v2` 6.0 / 9.4 / 1.6 / 0.0; windowed 44 → 34). Found on `v2`: 16.41–16.71 on `v2`, 13.78–14.07 on `v1` (on
`v2` 5.9 / 8.2 / 1.8 / 0.6, on `v1` 4.9 / 6.6 / 1.7 / 0.6; windowed 36 → 34). The `v1` networks on `v2` beat what the
`v2` search found.

## Item 31 (started 2027-01-01 19:52 on board C, `start_item31.sh`)
A map of 24-node built networks over memory and nonlinear processing (`--qd`, 8 hours), then a second pair of
configurable-bitstream searches (`v1` with seed 2, then `v2` from the same twelve start networks; 2 hours each).
Ended 07:53:45 on 2027-01-02, all health checks passed: experiments 28–30 below.

## Experiment 28 — a map of 24-node networks (`evolve_res.py --qd`; 2027-01-01 19:52 to 2027-01-02 03:52)
2,196 measurements of 2,075 networks (121 repeats) in 8.0 hours; 37 health checks passed, no failed measurement. Cells:
memory (capacity of order 1) × nonlinear processing (orders 2–4), both rounded down; 90 cells filled.
- Random start (12 networks): lowest 1.69, median 4.20, highest 7.22. Best so far after 50 / 200 / 400 / 1,000
  measurements and at the end: 9.4 / 15.0 / 15.9 / 17.3 / 18.04. 66 % of the mutated networks beat the best random one.
- Best network e2032: 11 steps from the random network e0001 (4.49); the big jump, 6.0 → 14.4, came in one step.
- Highest nonlinear cell per memory value 0 to 7: 4, 8, 14, 13, 13, 11, 11, 10. The plain search with seed 2
  (experiment 20) had passed networks of 15.6 / 15.4 / 15.3 / 14.7 / 12.6 at memory 3 to 7.
- Nine networks rebuilt and measured five times with fresh inputs (08:24–08:33): e0582 5.52, e1213 10.99, e2067 16.77,
  e2047 17.34, e1823 17.87, e1781 17.02, e2032 18.09, e1999 17.37, e1457 18.02; every range at most 0.24 wide.
- Repeatability goes with the score: the two recordings of the same input differ in more than 1 % of the samples in
  72 % of the measurements below a capacity of 4, in 35 % between 4 and 12, in 0.7 % between 12 and 16, in none above.

## Experiment 29 — a second search on each configurable bitstream (`evolve_res.py --vrc`; 2027-01-02 03:52–07:54)
Two hours each from the same twelve new random networks, `v1` first; ten health checks passed in each.
- `v1`: 582 measurements; start 2.55 / 5.29 / 8.24 (lowest / median / highest), end 16.22 (windowed 39.0–40.1,
  repeats differ 0.08–0.14 %); best network 39 steps from e0011 (8.24). Winners: 6.2 input nodes, 3.0 copies, 2.2 XOR,
  18.0 nodes in loops.
- `v2`: 584 measurements; start 1.05 / 4.22 / 8.19, end 14.08 (windowed 28.4–29.5, repeats 0.00 %); best network 45
  steps from e0011 (8.19). Winners: 4.5 input nodes, 5.0 copies, 2.0 XOR, 18.5 nodes in loops. (Random start of both:
  4.0 / 3.6 / 0.8 / 17.5.)
- First pair (experiment 26) 18.4 and 16.7: `v1` ahead again, both ends about 2.4 lower.

## Experiment 30 — the winners on both bitstreams, and the clocked model (`measure_res.py --also-vrc`, `model_res.py`; 08:34–08:44)
Three measurements each; capacity by order 1 / 2 / 3 / 4, means over four networks, own bitstream → the other one:

| Winners of | Own bitstream | The other one | Windowed |
|---|---|---|---|
| `v1`, second pair | 5.21 / 7.23 / 2.93 / 0.79 | 3.58 / 2.70 / 0.53 / 0.09 | 39.3 → 19.0 |
| `v2`, second pair | 6.50 / 6.62 / 0.87 / 0.00 | 6.29 / 6.00 / 1.56 / 0.14 | 28.9 → 30.0 |
| `v1`, first pair | 6.14 / 8.68 / 3.33 / 0.24 | 5.95 / 9.39 / 1.64 / 0.00 | 44.1 → 34.1 |
| `v2`, first pair | 5.92 / 8.16 / 1.82 / 0.64 | 4.92 / 6.64 / 1.73 / 0.58 | 35.6 → 33.8 |

Against the clocked model (every link exactly one or two samples long) on the same inputs: 78–88 % of the samples are
as in the model. Chip / model on the own bitstream: `v1` second pair 16.1–16.2 / 9.8–14.7, `v2` second pair 14.0 / 12.0,
`v1` first pair 18.4 / 14.0–15.0, `v2` first pair 16.4–16.7 / 15.8–15.9. On the other bitstream the chip falls below
the model for the `v1` winners of the second pair (6.6–7.1) and the `v2` winners of the first (13.8–14.1).

## Item 33 (2027-01-02 from 08:41 on board C, `start_item33.sh`, `start_item33b.sh`)
Links that take the time they are meant to take ("matched links"): a check on the chip (08:41–09:16), then the 48-node
search continued. Plan, rule and predictions written down beforehand, and the outcome: WORKLOG item 33.
