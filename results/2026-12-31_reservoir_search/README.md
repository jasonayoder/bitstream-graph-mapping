# Searching over the wiring of a reservoir on the chip: mutation and selection triple the capacity of random Boolean networks (2026-12-31)

**Question.** The user (WORKLOG item 28): "Lets continue work on board C, mutating rand bns". Random 24-node Boolean
networks in unclocked logic are repeatable reservoirs but have a modest processing capacity
([benchmarks](../2026-12-31_reservoir_benchmarks/README.md): 5–10 of a possible 24 with a strict readout). Does a
search over wirings, judged by the chip, do better than drawing at random?

**Setup.** Board C through iCEFARM, production `clocked-digital-stream` firmware; `pulse_decay/evolve_res.py`,
2026-12-31 11:10–14:17 (3 hours), then repeat measurements 14:27–14:33; every health check passed (12 during the
search, 1 after). A network: 24 nodes, each a two-input function (AND, OR, the two "a and not b", the two copies,
XOR) of two other nodes one or two input bits earlier; some nodes XOR the input on. Score: **strict processing
capacity** measured on the chip — 700 fresh random 64-bit sequences at 48 Mbit/s, a linear readout of the present
sample of the 24 node outputs fitted on 60 % of the sequences and tested on the rest, the r² summed over the parities
of all 162 subsets of up to four of the last eight input bits; at most 24 (the number of signals). Search: four
parents; a child is a parent with one to three mutations (another source, another function, another delay, input on
or off); three children being built at any time, each measured when ready and kept if it beats the worst parent; the
best network measured again every eight measurements. Start and baseline: twelve random networks. Every candidate
is built by the normal toolchain and passes the same checks as every bitstream of this work (fixed cells and
connections, firmware interlock rules, full pin check, shell speed, capture check).

## Result
![Strict processing capacity against the number of measurements on the chip. Grey dots, every measurement; blue line, the best network so far. The twelve random start networks lie between 1.6 and 7.3. The best rises to 8 within 15 measurements, jumps to 12 at about 45, reaches 17 at 150, 18 at 240, 19 at 330 and 19.6 at the end of 687 measurements; the limit of 24 is drawn as a dashed line. Most later measurements lie between 14 and 19.5](search.png)

| | Strict capacity (of 24) | By order 1 / 2 / 3 / 4 | Windowed (6 samples) | Repeats differ |
|---|---|---|---|---|
| Twelve random networks | 1.6–7.3 (median 4.2) | — | 6–22 | 0.1–4.7 % |
| Best random network (`e0008`), measured 3 more times | 7.26 (7.21–7.31) | 3.7 / 2.4 / 0.9 / 0.3 | 21.6 | 0.2 % |
| **Four final parents**, each rebuilt and measured 5 more times | **19.4–19.6** (all 20 measurements: 19.26–19.71) | 6.1 / 7.5–7.9 / 4.2–4.4 / 1.4–1.5 | 42–43 | 0.4–0.5 % |

- **The search worked, quickly:** 687 measurements of 645 networks in three hours; the best so far passed the best
  random network at the 14th measurement and reached 12 after 50, 17 after 200, 19.2 after 400 and 19.65 at the end —
  2.7 times the best of twelve random networks, 82 % of the limit. 94 % of all mutated networks scored above the
  best random one.
- **It is real, not a lucky measurement:** rebuilt from their descriptions and measured five more times with fresh
  sequences, the four final parents gave 19.26–19.71; the random ones repeat just as tightly at 6.5–7.3
  (`search.md`).
- **What it built** (line of descent of the best: 33 steps from the best random network, 21 changes of a source,
  16 of a function, 13 of an input): more input nodes (8 instead of 4 — the most the search allowed), more copy
  nodes (7.5 instead of 3.4: these are delay lines), slightly more XOR, more two-bit delays, and fewer nodes in
  feedback loops (11 of 24 instead of 20) — but still loops: a 9-node and a 2-node loop that the input reaches.
  It moved towards the hand-made design (delay lines plus combinations) without giving up recurrence.
- **Standard tasks of the best network** (`e0643_stream.md`; 2,000 unseen sequences, 3-sample readout): the last
  seven bits recalled at 99.8–100 %, XOR of the bits 1, 2 back 98.9 %, of the bits 3, 4 back 90.6 %, parity of three
  62 %. For comparison, the hand-made aligned network `n9` (35 signals) has a strict capacity of 24.4 and does the
  three-bit parity at 100 %; per captured signal the evolved network is ahead (0.82 against 0.70).

**Conclusion.** A search over wirings, judged on the chip, beats random wiring by a wide margin within minutes and
ends near the limit of what 24 signals can carry: for this kind of reservoir, design by evolution works. **Limits:**
one search, one seed, one board (C); the score was the only goal, so the result is tuned to it (eight bits of
history, parities up to order four) and to this chip and this placement — transfer to other boards and to other
tasks is not tested; the search was still improving slowly when it stopped; the mutations act on the network
description, and the toolchain builds each candidate (about 40 s) — not yet on the bitstream as in bgm proper.
Journal [42](../../docs/history/42_RESERVOIR_SEARCH.md).

**Later (added 2027-01-01, nothing above changed):** a second seed and a 48-node search are in
[`2027-01-01_reservoir_search_2`](../2027-01-01_reservoir_search_2/README.md) — the second seed ends at 20.8 of 24
with the same kind of network; 48 nodes reach 30.9 of 48.

## Files
| File | What |
|---|---|
| `search.png`, `search.md` | progress of the search, final parents, line of descent, composition, repeat measurements (`analyze_evolve.py`) |
| `log.jsonl` | every measurement: network, parent, mutations, capacity by order (strict and windowed), repeatability |
| `genomes.json` | every network (`e0000`–`e0644`) as a `design5` variant: build with `PULSE_VARIANTS=<this file>` |
| `confirm.json` | the repeat measurements of rebuilt networks |
| `rescored.md`, `rescored.jsonl` | every measurement of the search under other yardsticks (`pulse_decay/rescore_res.py scores`; added 2026-12-31 evening): e.g. the parity of three bits is read out best by a random start network (r² 0.52), not by an evolved one |
| `drift_e0571.md` | a readout trained on a final parent's first measurement, judged on seven later ones within 36 minutes (`rescore_res.py drift`): it stays valid |
| `e0643_stream.md`, `.png`, `trials_e0643_stream.jsonl.gz` | the best network on 2,000 sequences: standard tasks |
