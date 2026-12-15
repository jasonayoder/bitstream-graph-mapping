# What each node of an evolved analog circuit carries, and what reading it changes (2026-12-15)

**Question.** The evolved input-free VarMax circuits are read at one node only, their output. What signal — and how
much noise — sits at the other nodes of the output's cone? And does the wire that reads a node change the circuit
itself? (The user's question, WORKLOG item 18.)

**Setup.** Board I (the only board with an analog readout: ADC1 on FPGA pin 27, no filter), the two circuits with
knockout studies: [run 1](../2026-12-05_hw_varmax_noinput_clockless/README.md) (a 2-node ring oscillator with 6
logically dead nodes in its cone; knockouts in [journal 23](../../docs/history/23_ABLATION_VARMAX.md)) and the
[replicate](../2026-12-08_hw_varmax_rep2/README.md) (8 nodes, all in combinational loops; knockouts in
[journal 25](../../docs/history/25_REP2_VARMAX_TEMP_ABLATION.md)). For each node of the output's cone, plus two nodes
not wired to the output (the nearest and the farthest) as controls, one at a time:

- **A, output moved:** the pin gene points at the node; pin 27 carries its signal (ADC variance and mean, edge rate,
  duty). The evolved output node loses its wire to the pin.
- **B, tap:** the evolved circuit unchanged plus one extra wire from the node to FPGA pin 18; pin 27 still carries the
  evolved output, so any change there is caused by the extra wire (timed-analog-measurement firmware).
- **C, digital read of the tap:** the same bitstreams on the edge-counter-10ch firmware: edges on pin 18 (the node)
  and pin 27 (the output) in the same 100 ms window.

Each variant 20 times followed by 20 measurements of the original, shams (the original re-uploaded) in between,
random order; statistics as in the knockout studies (permutation tests, false-discovery correction; an effect must be
significant **and** larger than every sham). Every bitstream passed the firmware interlock rules (S3), the full client
verifier (S4; pin 18 allowed only for taps) and a contention check before it was sent. Tool:
[`tools/studies/node_probe.py`](../../tools/studies/node_probe.py) ([`build`](../../build/), `analog`, `digital`, `report`,
`figure`); 2,240 evaluations, about 40 minutes; the board passed the health check after every stage.

## Result
![Two rows of three 8×8 fabric maps. Run 1: the output moved to each node and the node read through an extra wire give the same picture — four nodes oscillate at 17.4–17.6 thousand edges per ms, the others are static — except node (5,2), which oscillates at 20.3 thousand only when it drives pin 27 itself; extra wires on oscillating nodes speed the output up by 0.5–0.8 %. Replicate: four nodes oscillate fast (31–33 thousand edges per ms) when moved to the output, but two of them read 0 and one reads 6.8 thousand through an extra wire; extra wires change the output's edge rate between −26 % and +33 %](node_probe.png)

| | Run 1 (ring oscillator) | Replicate (8 nodes in loops) |
|---|---|---|
| the evolved output | 17,600 edges per ms, ADC variance 812, spread over repeats 0.24 % | 6,900 edges per ms, ADC variance 1,851, spread **20 %** |
| other nodes, output moved there (A) | 3 more nodes oscillate like the output (17,400–17,500; spread 0.2–0.3 %), 3 static; node (5,2) 20,300 edges per ms, spread 1.4 % | a fast steady loop: (4,5), (6,5), (7,4), (7,5) at 31,000–33,000 (spread 0.3–0.5 %, variance ≈ 260); (5,5) slow and erratic like the output (2,700; 21 %); 2 static |
| the same nodes through an extra wire (C) | the same, except (5,2): **static** | (6,5) the same (31,700); (4,5) and (7,5) **static**; (7,4) **6,800 and erratic (25 %)** instead of 31,500 steady |
| what the extra wire does to the output (B, analog; C, digital) | +0.5 to +1.1 % edge rate for every oscillating node; +0.2 to +0.4 % for two static ones (digital); shams ±0.2 % | −26 % to +37 %: (4,5) +33 % / +37 %, (5,5) −26 % / −8 %, (7,5) +17 %, (6,4) −12 %, (7,4) −12 % (digital); shams ±9.9 % |
| a node not wired to the output (control) | constant 0 and constant 1; wires on them do nothing on the edge rate | (4,4) is active and erratic (2,000 edges per ms, 14 %); a wire on it changes the output by −15 % (digital) |

**What it shows.**
1. **Where the noise is.** In run 1 every oscillating node carries the same steady ring-oscillator signal (≈ 0.2 %
   spread between repeats); the ADC variance the evolution maximised is the oscillation itself. The replicate holds
   two different things: a fast, steady loop (four nodes, ≈ 31 MHz, 0.3 % spread) and slow, erratic nodes (the
   output, its neighbour (5,5) and the unconnected (4,4): 2–7 thousand edges per ms, 14–21 % spread, the highest ADC
   variance). Its fitness comes from the erratic part — the "noise" evolution found.
2. **Reading a node changes the circuit.** In run 1 a wire on an oscillating node speeds the output up by about
   0.5–1 % — small but far beyond the measurement drift (shams ±0.2 %), and the same in the analog and the digital
   reading. In the replicate the same wire changes the output by up to a third, in either direction.
3. **What a node carries depends on how it is read.** Driving pin 27 from a node (A) and tapping it with a wire to
   pin 18 (C) are two different circuits: run 1's dead node (5,2) oscillates only when it drives pin 27, and in the
   replicate three of the four fast-loop nodes look entirely different through a tap (static, or slow and erratic).
   For this kind of circuit there is no neutral way to "look at" a node; the measurement is part of the circuit.

**Conclusion.** The signal at a node of an evolved analog circuit is not a fixed property of the node: the wire that
reads it is part of the circuit. In a robust oscillator (run 1) that costs about 1 % of its rate; in a sensitive,
erratic circuit (the replicate) a read can halve or speed up what it is meant to observe — consistent with the
knockout studies, where logically irrelevant nodes changed these circuits. Not shown: one board, one session; the
edge counter sees edges, not levels (a static node's level is unknown) and not frequencies above its limit; board I
has one analog channel, so the tapped node was read only digitally; moving the output (A) also removes the evolved
output's own wire. Next, if wanted: a second analog channel (ADC3 on board I, layout B of the wiring plan) to read a
tapped node's voltage; or taps on a second board to see how much of this is board-specific. Full story:
[journal 32 — node probe](../../docs/history/32_NODE_PROBE_VARMAX.md).

## Files
| File | What |
|---|---|
| [`node_probe.png`](node_probe.png) | the figure above (`node_probe.py figure`) |
| [`run1/RESULTS.md`](run1/RESULTS.md), [`rep2/RESULTS.md`](rep2/RESULTS.md) | per circuit: the tables of A, B and C with every number, p- and q-values, sham limits |
| [`run1/variants.json`](run1/variants.json), [`rep2/variants.json`](rep2/variants.json) | the output node, the cone, the controls and every variant (what was changed, route length) |
| `*/analog/plan.json`, `*/analog/measurements.jsonl` | stage A + B: the measurement order and every evaluation (ADC variance, ADC mean, edge rate, duty) |
| `*/digital/plan.json`, `*/digital/measurements.jsonl` | stage C: edge counts on pins 27 and 18 per 100 ms window |
