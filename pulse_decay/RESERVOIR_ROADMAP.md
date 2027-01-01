# Reservoir computing on the fabric: where it stands and what can come next (WORKLOG item 29)

What this file is: the user asked (2026-12-31) to "set up future ideas and code for other future work". It lists the
next steps of the reservoir work with, for each, why it matters, what already exists, how to start it and what has
to be decided first. The experiments so far are in `RESERVOIR_NOTES.md` (log) and in `results/2026-12-31_*` and
`results/2027-01-01_*` (reports).

## Where it stands (2027-01-01, 09:30)
- **The substrate works.** Unclocked networks of lookup tables with delay lines, played and sampled by the chip's
  48 MHz oscillator (`design5.py`), reproduce the reservoir of Haynes et al. 2015, compute every parity of up to
  five recent bits when wired for it, equalise a distorting channel better than a linear equaliser, and — as
  random Boolean networks — are repeatable when their functions lose information.
- **Search works, repeatably, and scales.** Mutation and selection judged on the chip took 24-node Boolean
  networks from a processing capacity of 7.3 (best random) to 19.6 of 24 in three hours, a second run to 20.8, and
  48-node networks to 30.9 of 48 in five hours, still rising (`evolve_res.py`; journals 42 and 44).
- **The tools below have all run on a chip** (2027-01-01 morning), and the configurable bitstream has a second
  generation whose signals survive all 24 nodes (step 12).
- **Open:** everything was measured on one board (C, the abnormal one); nothing is known about transfer to other
  chips, about drift over hours, or about tasks other than the yardstick the search optimised (a search on the
  equalisation task is running, step 4).

## Tools that exist (all in `pulse_decay/`)
| Tool | What it does | Tested |
|---|---|---|
| `evolve_res.py` | the search: network size, score (`strict`, `windowed`, `nonlinear`, `parity3`), a task instead of a score (`--task equal`), several boards at once with the lowest or mean board as the score (`--boards`, `--across`), start from networks of another search (`--seed-from`), a map of networks instead of one winner (`--qd`, see 7), configurations of one bitstream instead of builds (`--vrc`, see 12) | on hardware, one board: the plain search (three long runs), `--vrc`, `--qd`, `--task equal` (12-minute checks, 2027-01-01; a 6-hour `--task equal` run and two 2-hour `--vrc` runs under way). Only on simulated boards so far: `--boards` (several boards), `--seed-from` on built networks |
| `measure_res.py` | named networks of a search, rebuilt and measured again on one or several boards: confirmation and transfer | on hardware, one board (2027-01-01: the confirmations of item 29's searches; `--also-vrc`: the same networks on two configurable bitstreams); several boards: simulated only |
| `boardpool.py` | one worker process per board, shared by both tools; the one measurement both use (capacity, or the equalisation task) | as above |
| `xres.py chain`, `analyze_chain.py` | calibration of a configurable bitstream: test networks `inputs`, `pairs`, `chain`; per node the lags of rising and falling edges, how exact, how much of the input is left | on hardware (2027-01-01) |
| `xres.py` (`SimBoard`) | a stand-in board on the timing simulation, so that the tools above can be run end to end without hardware | slow tests `test_reservoir_search_*` |
| `snapshot_run.sh` | runs a long job from a frozen copy of this folder | on hardware (item 29) |
| `analyze_evolve.py` | progress of a search, line of descent, composition, repeat measurements, the map of a `--qd` search | on the first search |
| `design6.py`, `frames6.py` | one configurable bitstream instead of a build per candidate (step 12): `v1`, and the second generation `v2` | built, checked, simulated, calibrated on the chip (2027-01-01) |

## Next steps, nearest first

### 1. Is the first result typical, and does it scale? (done, 2027-01-01)
Yes and yes: a second seed reached 20.8 of 24 (first: 19.6) with the same kind of network; 48 nodes reached 30.9 of
48 in five hours and were still rising, as a different, recurrent kind of network. Confirmed on rebuilt bitstreams.
`results/2027-01-01_reservoir_search_2/`, journal 44. Open from it: a longer 48-node run (does it pass 35?), and
why large winners keep their loops while small ones become delay lines.

### 2. Transfer: does a network found on board C work on the other boards?
**Why:** a network is tuned to its chip's delays (Phase 1: the same bitstream balances differently on every board).
If winners do not transfer, every chip needs its own search — or the search must ask for transfer (step 3).
**How:** `measure_res.py results/2026-12-31_reservoir_search/genomes.json runs/pulse_decay/transfer_1 --names
e0643,e0633,e0597,e0571,e0008,e0011,e0003 --boards A,B,D,E,F,G,I,C --repeats 5` — about 10 minutes for all boards
together. **When:** after item 25 ends (2027-01-02 about 20:45). **Decision:** go-ahead to use the other boards.

### 3. A search that asks for transfer
**Why:** the project's old question — evolved circuits exploit the chip they grew on. Scoring a candidate by its
**worst** board selects networks that do not depend on one chip's quirks.
**How:** `evolve_res.py <out> --boards A,B,D,E,F,G,I,C --across min --hours 8` (through `snapshot_run.sh`). A
measurement takes as long as on one board (the boards work in parallel); the builds are the same.
**Variants worth a night each:** half of the boards for the search, the other half only for testing the winners (an
honest test of transfer to chips the search never saw); `--seed-from` the board-C winners (can a network be made
robust in an hour, starting from a specialist?). **Decision:** go-ahead, and which variant first.

### 4. A task instead of a yardstick: evolving an equaliser
**Why:** capacity is a yardstick; a task shows use. The hand-made equaliser network (`q2`, 102 nodes) reaches the
software bound (error rate 0.0014 at 24 dB); the input bits alone give 0.0035, a linear equaliser on the real signal
0.0028. Can a search find, in 48 nodes, a network that beats the bits alone — that is, invents useful nonlinear
combinations?
**How:** `evolve_res.py <out> --board C --task equal --snr 24 --nodes 48 --hours 6`. The networks get
four input channels (the sample's bits); the score is −log10 of the symbol error rate.
**Status:** running on board C since 2027-01-01 09:06 (WORKLOG item 30, `start_item30.sh`; 700 sequences per
measurement). The 12-minute check at 24 nodes showed where it starts: random networks are near chance (error rate
0.59–0.74; the best after 12 minutes 0.31) — a readout of the present state needs the recent samples kept in the
network, which random wiring does not do. About one candidate in seven was refused by the build at 24 nodes (the
four-channel shell misses its speed with both placement seeds); nine of nine random 48-node networks built.

### 5. Does a trained readout stay valid? Drift
**Why:** the pulse ring's balance moved with use (journal 43). A reservoir whose delays creep needs its readout
retrained; how often decides whether it is practical.
**How:** measure one network (an evolved one and the hand-made `n9`) every 10 minutes for a day with
`measure_res.py` in a loop; train the readout on the first measurement, apply it to the later ones:
`rescore_res.py drift <out.md> <first folder> <later folders …>`.
**First look (existing data, no new run):** a final parent of the first search (`e0571`) measured eight times within
36 minutes, the last five on a rebuilt bitstream: the readout of the first measurement gives 19.43–19.65 on the
later ones, their own readouts 19.35–19.53 (`results/2026-12-31_reservoir_search/drift_e0571.md`) — nothing moves
within half an hour. Hours and days, and a heavily used chip, are the open part.

### 6. Other scores, and looking again at searches already run
`--score nonlinear` (orders 2–4 only: processing without plain memory), `--score parity3` (one function the first
search's winner could not do: 62 %), `--score windowed`. Because every measurement's raw trials are kept
(`runs/pulse_decay/evo_*/`), any score can be computed afterwards for every network of a finished search —
`rescore_res.py scores <search folder> <results folder>` does that (the first search:
`results/2026-12-31_reservoir_search/rescored.md`).
**What it shows for the first search:** selecting for total capacity did not select for everything. The parity of
the bits 1, 2, 3 back is read out best (r² 0.52) by one of the twelve *random* start networks; the best evolved
network reaches 0.36, the winner far less. XOR of two neighbouring bits is exact in many early networks and was
partly given up later. So a search with `--score parity3` (or a score that adds such functions to the total) is a
real experiment, not a formality — a candidate for a night on board C.

### 7. A map instead of a winner: memory against nonlinearity (`--qd`)
**Why:** reservoirs trade memory for nonlinear processing; where this substrate's frontier lies is more
informative than one best network, and it is this project's own method (MAP-Elites, as in the oscillator studies).
**How:** `evolve_res.py <out> --qd --hours 8`: an archive over (order-1 capacity, capacity of orders 2–4) in steps
of one; each cell keeps its best network (by total capacity); parents are drawn from the cells.
**Status:** ran on the chip for 12 minutes (2027-01-01): 47 measurements, 18 cells, map and picture come out
(`results/2027-01-01_reservoir_search_2/check_qd_map.png`). A real run (8 hours) is a candidate for board C after
item 30.

### 8. Larger yardsticks
The yardstick asks for parities of up to four of the last eight bits (162 functions) — for 48 signals and more it
saturates in what it can tell. `analyze_xwalsh.capacity` now takes the span and the highest order as options;
**to do:** use them in the search's score for large networks, and longer input sequences for memory beyond ten
bits.

### 9. The standard analog benchmarks (NARMA-10, Mackey-Glass)
**Why:** comparison with published reservoirs (Canaday et al. predict Mackey-Glass with an FPGA Boolean network).
**Exists:** several input bits per step (`B > 1`: the equaliser feeds 4-bit samples). **To do:** the generators
and analyses (real-valued target, normalised error), and for prediction in closed loop a readout on the chip
(step 11).

### 10. An endless input
Today a trial is 64 input steps after a reset. **To do:** the input from block RAM (256 steps) or generated on the
chip (a shift-register sequence with a known seed), and capture of a window late in the run — the design has room
(`design5.py`, shell).

### 11. The readout on the chip
A trained linear readout of Boolean signals is a sum of weights — adders and a comparator in ordinary clocked logic
(Canaday et al.). Needed for closed-loop prediction and for a stand-alone demonstration (input pin to output pin at
full speed). **To do:** a generator for the readout from trained weights (quantised), built into the shell.

### 12. One bitstream, many networks (a "virtual reconfigurable circuit")
**Why:** today every candidate is built by the toolchain (40–70 s on three cores), and every build routes the wires
between nodes anew. With the network's choices — each node's sources, delays, function, input — made by multiplexers
and a configuration register inside ONE checked bitstream, a candidate is a few hundred configuration bits sent at
the start of a stream: no toolchain in the loop, identical wires for all candidates, one bitstream for all boards,
and a step towards a circuit that adapts itself.
**Prototype (2026-12-31, `design6.py`, `frames6.py`):** per node input a tree of multiplexers over K = 8 candidate
sources (fixed lists; the first candidate of a node's first input is the node before it) and a choice of one or two
bits of delay; the function from three configuration bits (the seven functions used now, and constant 0); the
multiplexers are part of the delay (3 + 1 + 3 tables and one buffer = 8 = one bit). Variant `v1`: 24 nodes, 864
fixed lookup tables, 288 configuration bits, built and checked (fixed cells and connections, firmware interlock
rules, full pin check, shell 54 MHz). In simulation the small variant does exactly what its configuration says
(copy, two-bit delay, XOR), and `evolve_res.py --vrc` runs a search with one build.
**On the chip (2027-01-01, journal 44):** (1) Calibration with three test networks (`xres.py chain --pattern
inputs | pairs | chain`, `analyze_chain.py`). `v1` copies a signal exactly over one hop (one sample later), but a
signal copied from node to node thins out — half gone after 8 hops, all after 22: its eight tables per hop all pass
a rising edge more slowly than a falling one, and its function cell has a gap when the second input falls. (2) A
**second generation, `v2`**: every stage inverts (the asymmetry cancels, as in inverter pairs) and the function is
computed side by side (no gap); same configuration bits and candidate lists, 912 tables. On the chip a copied
signal reaches the last of 24 nodes whole (pulses grow by about 1 ns per hop). (3) The search without the
toolchain runs (`--vrc v1`, 12 minutes: 60 measurements, 5 per minute, 8.9 → 11.4). (4) Twelve random networks
have the same capacity on both bitstreams (5.45 and 5.21).
**Running (item 30):** a 2-hour search on `v2` and one on `v1` from the same twelve random networks — does the
search get further where signals survive, and how far are both from built networks (19.6 and 20.8)?
**Still to do:** the same bitstream on other boards (the point of one bitstream: no build, identical wires);
capture registers placed next to their nodes (five of 24 nodes of `v1`, one of `v2`, have capture wires so long
that their edges arrive just as the register looks); trimming `v2`'s small growth of pulses; fewer input sequences
per measurement (the measurement, about 12 s, is now the whole cost of a candidate).
**Limits of the idea:** a node can only choose among its 8 + 8 candidates; a multiplexer costs tables (36 per node
instead of about 23) and every signal passes four of them.

### 13. The reservoir as a mode of bgm itself
**Why:** the point of the project is evolution in the bitstream. Here the search still mutates a description and
calls the toolchain. The bridge: a **template** that contains the clocked shell (input player, capture, readout —
built once by the toolchain) and leaves a region of the fabric to a bgm mode (`twoin`-like nodes whose genome bits
are written straight into the bitstream), with the shell's capture wired to the region's nodes.
**What it needs:** (a) a way to keep the toolchain's routing out of the region and to connect capture points to
region nodes (placeholder lookup tables at fixed cells whose tables and input choices bgm then rewrites); (b) a
task in `src/bgm/tasks` that sends the input sequences and scores capacity from the captured bits; (c) **a safety
mask for the new template, validated as `docs/guide/safety-checks.md` requires, and the user's approval of it** —
or the full pin check on every candidate (about 3 s each). **Decision:** whether to go this way at all; it is the
largest step on this list.
**First evidence (2026-12-31, no board):** three bitstreams of an 8-node network were built — the network, the same
with one node's function changed (AND → OR), the same with one source changed — and compared bit by bit.
- The function change differs in **one logic tile by 4 bits** (3 bytes of the file, two of them its checksum): a
  function mutation IS a small patch of the bitstream. But the stored table is not the written one: the
  place-and-route tool reorders a lookup table's inputs (0x0088 was stored as 0x0808), and it has no option to stop
  that. The order can be recovered per table by building the same network once more with a table that has no
  symmetry (0x0123 gives 24 different tables under the 24 input orders) — routing does not depend on the tables.
- The source change differs in **148 of 828 tiles, 8,188 bits**: the router lays everything anew. Rewiring by
  patching therefore needs wires that are there beforehand — which is either step 12 (multiplexers in the design) or
  bgm's own way (a template with the local wiring tables of `src/bgm/chip/tables.py`).
So a cheap half-step exists: function-only mutations of a `design5` network as bitstream patches (each checked by
the full pin check), no toolchain; rewiring stays with the toolchain or step 12 until the template exists.

### 14. Back to the project's question: mortality
The reservoir forgets because pulses erode; the pulse ring showed that this erosion drifts with use and differs
between chips. A reservoir whose memory length is a physical, ageing quantity is the "mortal" computer of the
project's starting point — step 5 (drift) and step 2 (transfer) are its first measurements.

## Proposed order
1. ~~2027-01-01 morning: analyse item 29's searches; confirm winners~~ — done (step 1).
2. 2027-01-01 on board C, running until about 19:15: step 4 (evolve an equaliser, 6 hours), then the two
   configurable bitstreams compared by a 2-hour search each (step 12).
3. 2027-01-01 night on board C (to be proposed with the evening's results): a longer search on the better
   configurable bitstream, or step 7 (the map).
4. 2027-01-02 evening, when item 25 ends (needs the user's go-ahead for the other boards): step 2 (transfer test,
   10 minutes, all boards — built networks and the configurable bitstream), then step 3 overnight.
5. Then, by interest: step 5 (drift), step 13 (bgm mode).
