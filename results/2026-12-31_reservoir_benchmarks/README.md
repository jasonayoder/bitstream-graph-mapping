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
![Stacked bars of processing capacity by order for six designs. The first night's two damped feedback nodes reach 12, almost all of it order 1. A random 12-node network reaches 11 spread thinly over the orders. Two networks with a delay line and random XOR nodes reach 27 each. The systematic network on separate delay lines reaches 49, the same on one aligned chain 62, of which 8 are order 1, 20 order 2, 30 order 3 and 4 order 4](capacity.png)

The yardstick (`analyze_xwalsh.py`): for a binary input every function of the last 8 bits is a weighted sum of the
parities of the subsets of those bits; the r² with which each parity can be read out, summed, is the reservoir's
information processing capacity, split by order (order 1 = the usual memory capacity; 162 parities up to order 4).

| Design | Fixed lookup tables | Order 1 (of 8) | Order 2 (of 28) | Order 3 (of 56) | Order 4 (of 70) | Total | Repeats differ |
|---|---|---|---|---|---|---|---|
| `y12`: two damped feedback nodes (first night's best) | 266 | 7.4 | 4.3 | 0.3 | 0.0 | 12.0 | 0.9–4.2 % |
| `n4`: random 12-node network (best of four) | 366 | 2.7 | 3.9 | 3.3 | 1.4 | 11.3 | 4–19 % |
| `n6`, `n7`: delay line + ten random XOR nodes + one feedback node | 891, 949 | 8.0 | 8.2, 10.5 | 8.4, 7.5 | 1.9, 0.9 | 26.5, 26.9 | 0–5 % |
| `n8`: every pair and triple within 6 bits, each on its own delay lines | 1,166 | 8.0 | 16.9 | 15.9 | 7.7 | 48.6 | 0–5 % |
| `n9`: the same on one aligned delay chain, direct wires | 197 | 8.0 | 20.1 | 30.1 | 4.0 | 62.2 | 0.00 % (feedback node 4.7 %) |

- **The step's target is met:** `n9` reads out the parity of three, of four and of five consecutive bits at 100 % on
  unseen sequences, recalls each of the last eight bits at 100 %, and its feed-forward nodes repeat exactly
  (`n9_stream.md`).
- **Random recurrent XOR networks are poor** (`n2`–`n5`): chaotic unless strongly damped, and an XOR node scrambles
  what a linear readout could have recalled.
- **Alignment matters more than size:** `n8` wires the same combinations as `n9` with six times the logic, but half
  of its three-input nodes did not compute the parity they were wired for — their delay lines ran on into the next
  logic column or ended far from the node, and the copies arrived a fraction of a bit apart.
- **Measured on the way:** a lookup table of a delay line takes 2.6 ns on this chip (one input bit = 8 lookup tables
  = 4 delay elements); on half-buffer lines a signal is unrecognisable after about 55 lookup tables.

**Conclusion.** The capture is now reliable, there is a complete yardstick for binary reservoirs, and a 197-table
network reaches 62 of 162 on it, including everything the first night could not do. **Limits, plainly:** the capacity
of `n9` is bought node by node — its feed-forward part is a fixed dictionary of XOR combinations with a memory as
long as its chain, not a recurrent reservoir; the one recurrent node adds little. Recurrence that is both
repeatable and rich (the paper's kind, and what evolving the wiring should look for) is still open: the random
recurrent networks failed. One board (C), one day; 64-bit sequences; readout on the PC. Journal
[41](../../docs/history/41_RESERVOIR_BENCHMARKS.md).

## Files
| File | What |
|---|---|
| `capacity.png`, `capacity.md` | processing capacity by order for six designs (`analyze_xwalsh.py`) |
| `n2`–`n9_stream.md`, `.png` | per variant: memory curve, standard XOR and parity tasks, repeatability, node by node (`analyze_xstream.py`) |
| `trials_n*_stream.jsonl.gz`, `trials_n1_seed<1–6>.jsonl.gz` | every trial (the first night's `y12` data are in its own results folder) |
| `manifest.json` | the bitstreams built and checked |
