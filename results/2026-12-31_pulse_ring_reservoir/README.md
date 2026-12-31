# Reservoir computing in unclocked logic on the iCE40: the experiments of Haynes et al. 2015 reproduced, and a reservoir that works on a running input (2026-12-31)

**Question.** The user (WORKLOG item 26): is it "even remotely feasible" to build networks on the fabric that have
the echo state property and can be read out — and, for one night on board C, "see if you can produce a reservoir
capable of performing that same type of functionality as the first autonomous boolean network paper" (N. D. Haynes,
M. C. Soriano, D. P. Rosin, I. Fischer, D. J. Gauthier, "Reservoir computing with a single time-delay autonomous
Boolean node", Phys. Rev. E 91, 020801, 2015): a logic element computing XOR of its input and of its own output fed
back through two delay lines; a short input word kicks it into a complex transient that is repeatable for a while,
and linear classifiers tell from the transient which word was sent, long after the word ended.

**Setup.** Board C through iCEFARM, production `clocked-digital-stream` firmware; bitstreams built from generated
Verilog with Yosys / nextpnr / IceStorm, every one passing the check of its fixed cells and feedback loops, the
firmware interlock rules and the full pin check; a health check after every run (all passed). Nine experiments in one
night, each reported as it finished (`pulse_decay/RESERVOIR_NOTES.md` has the full log, including the dead ends).
- **The reservoir** (`pulse_decay/design4.py`): node `x = input xor a xor b`, one lookup table; `a` and `b` are `x`
  after two delay lines made of delay elements, each two lookup tables in neighbouring logic cells — a pair of
  inverters as in the paper, or a pair of plain buffers. Buffers keep the difference between rising and falling
  edges that this project measured in its pulse-decay work (it erodes pulses); the share of buffer pairs is this
  work's own knob for how fast the reservoir forgets.
- **The shell:** the chip's 48 MHz oscillator plays the input (one bit per 20.8 ns: the paper's 2.5 ns scaled by the
  ratio of the gate delays) and captures the node's output and points along the delay lines once per cycle; the
  stream firmware only delivers commands and fetches the captured bits.
- **A check on every build:** the node's first three samples must be 0, 0 and the first input bit. Two builds failed
  it (corrupted captures; with another placement seed the same design works) and were discarded; every number below
  is from builds that passed in 100 % of their trials.

## Result 1 — the paper's two findings, on this chip
![Top row, one panel per reservoir with 20 and 7, 8 and 11, 17 and 18, 13 and 9 delay elements: the Boolean distance between responses on a log scale against time. Between different words it is about 0.5 from the start; between repeats of the same word it starts at zero, rises steeply after 100 to 400 ns and reaches the different-word level after 650 to 1,460 ns. Bottom row: the error rate of word classifiers against the time at which their window starts: zero for the first 350 to 700 ns after the word, then rising to the chance level of 75 percent](x1_2bit_100.png)

Four reservoirs with the paper's delay pairs (inverter pairs only), 2-bit words with a header bit, 100 trials per
word (experiments 2 and 4; `x1_2bit_100.md`, `x1_3bit.md`, `x1_4bit.md`):

| | Haynes et al. (Cyclone IV) | Here (iCE40UP5K, board C) |
|---|---|---|
| Delay element | 0.59 ns | about 5.2 ns (2.6 ns per lookup table, measured in experiment 11; first written here as 3.4 ns from an older estimate) |
| Input bit, sampling | 2.5 ns (400 MHz) | 20.8 ns (48 MHz) |
| Transient after a word | long, complex | long, complex: ones in 46–54 % of the samples for the whole 2.7 µs record |
| Consistency window (repeats of a word agree) | 30–300 ns (51–508 delay elements) | 646–1,458 ns (about 125–280 delay elements) |
| 2-bit words: error below 10 % after the word's end | about 70 ns (word: 7.5 ns) | 333–729 ns (word: 83 ns) |
| 3-bit and 4-bit words | similar trend, worse | 229–604 ns and 104–521 ns (8 and 16 classes) |
| Late classifiers | chance | chance |

Each word starts its own transient (responses to different words differ in half of the samples from the first
nanoseconds); repeats agree exactly at first and then diverge exponentially, as the paper describes for a chaotic
transient; classifiers trained by linear regression on 24 consecutive samples of the node's output recognise the
word for several hundred nanoseconds after it ended, then fall to chance. The paper's results are reproduced, at
this chip's speed.

## Result 2 — the rise/fall asymmetry is a knob the paper did not use
Same delays (20 and 7 elements), buffer pairs in place of 0 / 25 / 50 / 100 % of the inverter pairs (experiment 3,
`x2_2bit.md`): activity falls from ones in 51 % of the samples to 12 %, 7 % and 4 %, every trial returns to the fixed
point by itself, and the consistency window goes 833 → 896 → 479 → 312 ns. The paper cancels the asymmetry with
inverter pairs; putting it back in doses turns the endless chaotic transient into a fading one.

## Result 3 — a reservoir computer on a running input
![Left: memory curves, the squared correlation between a linear readout and the input bit k steps back, on unseen sequences: the long reservoir stays above 0.9 for the last four bits and near 0.65 out to ten bits back; the short one falls from 0.7 to zero at ten; both together are slightly better. Middle: share correct on four nonlinear tasks: XOR of the bits one and two steps back about 79 percent, XOR of the bits three and four back 88 percent, both parities at 50 percent; a linear memory of the true inputs is at 50 percent on all four. Right: the share of samples in which repeats of the same sequence differ, rising to about 2 percent for the long reservoir and 6.5 percent for the short one while the input runs, falling after it ends](y12_stream.png)

Random 64-bit sequences at 48 Mbit/s, no reset between bits; a linear readout of the last three samples of twelve
signals per reservoir, fitted on 60 % of the sequences and tested on the other 40 %, which it never saw
(experiments 5–7 and 9; `y*_stream.md`). The best pair, variant `y12` (4,000 sequences, 83,200 test points):

| Readout input | Repeats differ | Memory capacity | Recall 0 / 2 / 4 / 6 / 8 bits back | XOR of bits 1, 2 back | XOR of bits 3, 4 back | Parity of 3 / of 5 |
|---|---|---|---|---|---|---|
| Reservoir 17, 18 elements, half buffer pairs | 4.2 % | 4.7 | 91 / 89 / 87 / 78 / 69 % | 79 % | 75 % | 50 / 50 % |
| Reservoir 48, 49 elements, half buffer pairs | 0.9 % | 8.9 | 95 / 98 / 87 / 88 / 92 % | 50 % | 83 % | 50 / 50 % |
| Both | — | 9.4 | 95 / 98 / 94 / 90 / 91 % | 79 % | 88 % | 50 / 50 % |
| A perfect linear memory of the true inputs | — | 13 | 100 % | 50 % | 50 % | 50 / 50 % |

- **The fading knob decides whether this works at all.** With few buffer pairs the driven reservoir is chaotic:
  repeats of the same sequence differ in 18–27 % of the samples and the readout learns nothing (17, 18 elements with
  24 % buffers: capacity 1.0). From about a third of buffer pairs on it follows its input (35 %: 4.7 % differ,
  capacity 5.7; 50 %: 2.0 %, 6.0; 76 % and 100 %: about 2 %, 5.8 and 5.4).
- **Delays:** long and nearly equal delays are best (capacity 4.1 with 12 and 13 elements, 7.8 with 24 and 25, 9.0
  with 48 and 49); short or unequal pairs (8 and 11; 13 and 9; 20 and 7 — the paper's best for words) are poor here.
- **The nonlinearity is the node's XOR:** XOR of two earlier bits is read out at 79–90 %, where the linear memory
  has 50 %. Parity of three or five bits is at chance — a real limit of this readout.

## Result 4 — the echo state property, tested directly
![Two panels, one per reservoir of the best variant: the share of signal values that differ between two runs against the time since their inputs became the same. With a different past it starts at 35 to 45 percent and decays over several hundred nanoseconds to about 8 to 12 percent when the input ends; the floor, two runs with the same input throughout, stays at 1 to 2 percent for the long reservoir and rises to 7 percent for the short one](y12_esp.png)

400 pairs of sequences whose first 32 bits differ and whose last 32 bits are the same (experiment 8,
`y12_esp.md`, `y4_esp.md`, `y9_esp.md`). In the damped reservoirs the difference left by the different past decays:
for 48 and 49 elements from 42 % of the signal values to 20 % within 100–300 ns and 11 % within 300–600 ns (floor
between repeats: 1.6 %); in the lightly damped one (17, 18 elements, 24 % buffers) it stays at 45 %. So the property
holds where the fading knob is turned up, with a forgetting time of several hundred nanoseconds (some tens of input
bits) — slower than the 32 common bits of this test can show completely.

## What did not work
- **The Phase 1 pulse ring fed at the stream's 1 µs step** (experiment 1, `summary.md`, `reservoir.png`): perfectly
  repeatable, but no memory — the ring forgets within a microsecond. The reservoir had to be driven on the chip.
- **Two builds with corrupted captures** (see Setup). The cause — some placements break the 48 MHz capture shell —
  is not found; the per-build check is the safeguard.

**Conclusion.** Yes: an unclocked XOR node with delayed feedback on the iCE40 does what the first
autonomous-Boolean-network reservoir did — complex, word-specific transients, a consistency window, word
classification that fades — and, with the rise/fall asymmetry added back as a fading knob, it becomes a reservoir
with the echo state property that remembers about nine bits of a 48 Mbit/s input and computes XOR of earlier bits on
sequences it has never seen. **Limits:** one board (C, the one that is abnormal in small loops), one night, one
bitstream per configuration (the same nominal reservoir in two builds gave capacity 6.0 and 4.7: placement
matters); sequences of 64 bits after a reset, not an endless stream; the readout is computed on the PC; parity of
three bits fails; temperature and drift, which moved the pulse ring's balance by one step a day, were not looked at.
Full log: [`pulse_decay/RESERVOIR_NOTES.md`](../../pulse_decay/RESERVOIR_NOTES.md); journal
[40](../../docs/history/40_RESERVOIR_XOR_DELAY.md).

## Files
| File | What |
|---|---|
| `x1_2bit_100.*`, `x1_3bit.*`, `x1_4bit.*` | words of 2, 3, 4 bits on the paper's delay pairs: distance curves, classification error (`analyze_xres.py`) |
| `x2_2bit.*` | the same with graded shares of buffer pairs |
| `y1_stream.*`, `y4`–`y12_stream.*` | running input: memory curve, nonlinear tasks, repeatability (`analyze_xstream.py`) |
| `y4_esp.*`, `y9_esp.*`, `y12_esp.*` | echo state property: pairs of sequences with different pasts (`analyze_xesp.py`) |
| `summary.md`, `reservoir.png` | experiment 1: the pulse ring at the 1 µs step (`analyze_reservoir.py`) |
| `trials_*.jsonl.gz`, `runs_ring_probe.jsonl.gz`, `inputs_ring_probe.json` | every trial of every experiment |
| `manifest.json` | the bitstreams built and checked |
