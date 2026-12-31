# Reservoir benchmarks on board C: a reliable capture shell, networks of XOR nodes, and processing capacity by order (2026-12-31)

**Question.** After the first night ([results](../2026-12-31_pulse_ring_reservoir/README.md)) the user asked how to
push the reservoir work forward and towards which benchmarks, and then: "Continue on C and we can add the others
after 01-02" (WORKLOG item 27). The agreed first steps: (1) find the fault that corrupted some captures, (2) go from
single nodes to networks and complete the binary benchmarks — the target was temporal parity of three bits, which no
design of the first night could do.

**Setup.** Board C through iCEFARM, production `clocked-digital-stream` firmware. Design `pulse_decay/design5.py`
(second generation): a variant is a network — any XOR node may read the input and the delayed outputs of other nodes
— with capture into block RAM. Every bitstream passed the check of its fixed cells and connections, the firmware
interlock rules, the full pin check and, new, a requirement that the clocked shell reaches 48 MHz with 10 % margin;
every run passed the capture check (first samples 0, 0, first input bit) in 100 % of its trials and the board health
check. Protocol as before: random 64-bit sequences at 48 Mbit/s, a linear readout fitted on 60 % of 2,000 sequences
and tested on the other 40 %. Log of the experiments (10–14): `pulse_decay/RESERVOIR_NOTES.md`, part 2.

## Result 1 — the capture fault: found, fixed, shown fixed
The place-and-route tool cannot be told that a path is untimed. It took "register → unclocked reservoir → capture
register" for a 48 MHz path that fails hopelessly and stopped optimising the shell's real logic, which in larger
builds then reached only 36–45 MHz: lost input bits and corrupted captures, depending on the placement. In `design5`
the two registers that drive the network sit on a second clock buffer of the same oscillator, so the tool times the
shell alone, and the build refuses a slow shell. Six placement seeds of one design: shell 68–73 MHz, capture check
100 % of 300 trials each. (The same reservoir in those six placements: memory capacity 6.5–8.0, one XOR task
between 50 % and 77 % — placement changes performance, most of all for single nonlinear tasks.)

## Result 2 — processing capacity by order, from single nodes to an aligned network
![Two panels of stacked bars, processing capacity by order for eight designs, left with a strict readout of the present sample, right with a readout of the last six samples. Strict: the first night's two damped feedback nodes reach 7, a random XOR network 4, the delay line with random XOR nodes 16, the two systematic networks 23 and 24, random Boolean networks 5 to 10. Windowed: 12, 11, 27, 49, 62 and 11 to 25; in the aligned network 8 of order 1, 20 of order 2, 30 of order 3 and 4 of order 4](capacity.png)

The yardstick (`analyze_xwalsh.py`): for a binary input every function of the last 8 bits is a weighted sum of the
parities of the subsets of those bits; the r² with which each parity can be read out, summed, is the reservoir's
information processing capacity, split by order (order 1 = the usual memory capacity; 162 parities up to order 4).

Two readouts are reported. **Strict:** the readout sees the present sample of every signal — the usual definition:
all memory must be in the reservoir. **Windowed:** it sees the last 6 samples, as the paper's classifiers see 50; the
window then supplies some memory itself (the first version of this report showed only this one).

| Design | Fixed lookup tables | Strict: order 1 / 2 / 3 / 4 | Strict total (of 162) | Windowed total | Repeats differ |
|---|---|---|---|---|---|
| `y12`: two damped feedback nodes (first night's best) | 266 | 5.6 / 1.4 / 0.2 / 0.0 | 7.2 | 12.0 | 0.9–4.2 % |
| `n4`: random 12-node XOR network (best of four) | 366 | 0.8 / 1.1 / 1.1 / 0.5 | 3.5 | 11.3 | 4–19 % |
| `n6`: delay line + ten random XOR nodes + one feedback node | 891 | 7.1 / 4.6 / 3.5 / 0.7 | 15.8 | 26.5 | 0–5 % |
| `n8`: every pair and triple within 6 bits, each on its own delay lines | 1,166 | 8.0 / 5.2 / 6.6 / 3.2 | 23.0 | 48.6 | 0–5 % |
| `n9`: the same on one aligned delay chain, direct wires | 197 | 8.0 / 5.3 / 10.1 / 1.0 | 24.4 | 62.2 (8 / 20 / 30 / 4) | 0.00 % (feedback node 4.7 %) |
| `b3`, `b5`: random Boolean networks, 24 nodes (AND, OR, … instead of XOR only) | 488, 480 | — | 5.0, 5.7 | 11.0, 18.3 | 0.0 %, 2.3 % |
| `s14b`: the best of 16 more random Boolean networks | 560 | 5.3 / 4.0 / 1.0 / 0.1 | 10.4 | 25.5 | 0.1 % |

- **The step's target is met:** `n9` reads out the parity of three, of four and of five consecutive bits at 100 % on
  unseen sequences, recalls each of the last eight bits at 100 %, and its feed-forward nodes repeat exactly
  (`n9_stream.md`).
- **Random recurrent XOR networks are poor** (`n2`–`n5`): chaotic unless strongly damped, and an XOR node scrambles
  what a linear readout could have recalled.
- **Recurrence becomes repeatable when nodes lose information** (experiment 17): random Boolean networks with AND
  and OR among their functions follow their input (17 of 20 draws with repeats differing in under 3 % of samples,
  several exactly), the same wiring with XOR only is fully chaotic (36 %). Their capacity is modest: 7–25
  windowed, 5–10 strict — the baseline that a search over wirings has to beat.
- **The paper's own measure** (kernel quality K and generalisation G as rank / 48, `kernel.md`): K = 1.00 for all;
  G = 0.82 for the damped feedback nodes, 1.00 for the random XOR network, 0.33 for `n9` — K − G = +0.18, 0.00, +0.67.
- **Longer words** (`n9_6bit.md`, `n9_8bit.md`): `n9` tells 64 six-bit words apart for 104 ns after the word and 256
  eight-bit words for 42 ns (error below 10 %); the paper's reservoir could not classify 5-bit words.
- **Alignment matters more than size:** `n8` wires the same combinations as `n9` with six times the logic, but half
  of its three-input nodes did not compute the parity they were wired for — their delay lines ran on into the next
  logic column or ended far from the node, and the copies arrived a fraction of a bit apart.
- **Measured on the way:** a lookup table of a delay line takes 2.6 ns on this chip (one input bit = 8 lookup tables
  = 4 delay elements); on half-buffer lines a signal is unrecognisable after about 55 lookup tables.

## Result 3 — channel equalisation: the reservoir beats the linear equaliser
![Symbol error rate against the channel's signal-to-noise ratio, log scale. Without an equaliser about 0.1 throughout. The linear equaliser on the real-valued signal falls from 0.02 at 16 dB to 0.0018 at 32 dB and flattens; the linear equalisers on the quantised input and on the bits alone are similar. The reservoir and the software bound of its structure lie on top of each other: 0.029 at 16 dB, 0.0065 at 20, 0.0014 at 24, 0.0001 at 28 and no error at 32 dB](equalisation.png)

A standard reservoir benchmark with a digital flavour (after Jaeger and Haas 2004; `pulse_decay/channel.py`): symbols
−3, −1, 1, 3 pass a linear channel with ten echoes, a distortion and noise; recover the symbol two steps back. The
channel output is quantised to 4 bits and fed in as four parallel bits per step. Network `q2` (102 nodes, 326 lookup
tables): an aligned 8-bit chain per input bit and, at six chain positions, XOR nodes over every subset of the four
bits — which lets a linear readout apply any function to each of the last six samples. Readout of the present state
only; 33,000 test symbols per noise level (`equalisation.md`).

| Equaliser | 16 dB | 20 dB | 24 dB | 28 dB | 32 dB |
|---|---|---|---|---|---|
| none | 0.138 | 0.108 | 0.094 | 0.089 | 0.087 |
| linear, real-valued input, 8 taps | 0.0202 | 0.0055 | 0.0028 | 0.0022 | 0.0018 |
| linear, input quantised to 4 bits | 0.0319 | 0.0095 | 0.0037 | 0.0020 | 0.0018 |
| software bound for the network's structure | 0.0283 | 0.0062 | 0.0014 | 0.0001 | 0.0000 |
| **the reservoir on the chip** | 0.0287 | 0.0065 | 0.0014 | 0.0001 | 0.0000 |

- The hardware reaches the software bound of its structure at every noise level; from 24 dB on it beats the linear
  equaliser that sees the unquantised signal (about 20 times fewer errors at 28 dB; none in 33,000 symbols at 32 dB).
  At 16–20 dB the 4-bit quantisation costs more than the nonlinearity gains.
- The first build (`q1`) was worse than its own input bits: one chain crossed a column boundary and ran a bit late,
  and all chains drifted late; 35 of 66 XOR nodes computed something else than wired
  (`equalisation_first_build.md`). Every chain in its own column and each node's table right behind its delay line
  fixed it (all chain nodes exact, 64 of 66 XOR nodes).

**Conclusion.** The capture is now reliable, there is a complete yardstick for binary reservoirs, and a 197-table
network reaches 24 of 162 on it with a strict readout (62 with a 6-sample window), including everything the first
night could not do; a 326-table network equalises a distorting channel at 48 million samples per second better than a
linear equaliser. **Limits, plainly:** the capacity
of `n9` is bought node by node — its feed-forward part is a fixed dictionary of XOR combinations with a memory as
long as its chain, not a recurrent reservoir; the one recurrent node adds little. Recurrence that is both
repeatable and rich (the paper's kind, and what evolving the wiring should look for) is still open: the random
recurrent networks failed. One board (C), one day; 64-bit sequences; readout on the PC. Journal
[41](../../docs/history/41_RESERVOIR_BENCHMARKS.md).

## Files
| File | What |
|---|---|
| `capacity.png`, `capacity.md` | processing capacity by order, strict and windowed readout (`analyze_xwalsh.py`) |
| `equalisation.png`, `.md`, `equalisation_first_build.md`, `trials_q*.jsonl.gz` | channel equalisation (`analyze_xeq.py`) |
| `kernel.md` | kernel quality and generalisation rank (`analyze_xkernel.py`) |
| `n1_4bit`–`n1_6bit`, `n9_4bit`, `n9_6bit`, `n9_8bit` `.md`, `.png` | word classification on the second-generation designs (`analyze_xres.py`) |
| `b1`–`b5_stream.*`, `boolean_scan_summary.json` | the random Boolean networks and the scan of 16 more |
| `n2`–`n9_stream.md`, `.png` | per variant: memory curve, standard XOR and parity tasks, repeatability, node by node (`analyze_xstream.py`) |
| `trials_n*_stream.jsonl.gz`, `trials_n1_seed<1–6>.jsonl.gz` | every trial (the first night's `y12` data are in its own results folder) |
| `manifest.json` | the bitstreams built and checked |
