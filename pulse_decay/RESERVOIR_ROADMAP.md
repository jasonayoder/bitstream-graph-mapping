# Reservoir computing on the fabric: where it stands and what can come next (WORKLOG item 29)

What this file is: the user asked (2026-12-31) to "set up future ideas and code for other future work". It lists the
next steps of the reservoir work with, for each, why it matters, what already exists, how to start it and what has
to be decided first. The experiments so far are in `RESERVOIR_NOTES.md` (log) and in `results/2026-12-31_*` (reports).

## Where it stands (2026-12-31)
- **The substrate works.** Unclocked networks of lookup tables with delay lines, played and sampled by the chip's
  48 MHz oscillator (`design5.py`), reproduce the reservoir of Haynes et al. 2015, compute every parity of up to
  five recent bits when wired for it, equalise a distorting channel better than a linear equaliser, and — as
  random Boolean networks — are repeatable when their functions lose information.
- **Search works.** Mutation and selection judged on the chip took 24-node Boolean networks from a processing
  capacity of 7.3 (best random) to 19.6 of 24 in three hours (`evolve_res.py`).
- **Open:** everything was measured on one board (C, the abnormal one); nothing is known about transfer to other
  chips, about drift over hours, or about tasks other than the yardstick the search optimised.

## Tools that exist (all in `pulse_decay/`)
| Tool | What it does | Tested |
|---|---|---|
| `evolve_res.py` | the search: network size, score (`strict`, `windowed`, `nonlinear`, `parity3`), a task instead of a score (`--task equal`), several boards at once with the lowest or mean board as the score (`--boards`, `--across`), start from networks of another search (`--seed-from`), a map of networks instead of one winner (`--qd`, see 7), configurations of one bitstream instead of builds (`--vrc`, see 12) | single board: on hardware (2026-12-31); everything else: on simulated boards (`--sim`), hardware test planned for 2027-01-01 on board C |
| `measure_res.py` | named networks of a search, rebuilt and measured again on one or several boards: confirmation and transfer | simulated boards; hardware test planned with the confirmation of item 29's searches |
| `boardpool.py` | one worker process per board, shared by both tools; the one measurement both use (capacity, or the equalisation task) | as above |
| `xres.py` (`SimBoard`) | a stand-in board on the timing simulation, so that the tools above can be run end to end without hardware | slow tests `test_reservoir_search_*` |
| `snapshot_run.sh` | runs a long job from a frozen copy of this folder | on hardware (item 29) |
| `analyze_evolve.py` | progress of a search, line of descent, composition, repeat measurements, the map of a `--qd` search | on the first search |
| `design6.py`, `frames6.py`, `evolve_res.py --vrc`, `xres.py chain` | one configurable bitstream instead of a build per candidate (step 12) | built and checked; simulated; not yet on the chip |

## Next steps, nearest first

### 1. Is the first result typical, and does it scale? (running)
Item 29: a 48-node search (5 h) and a second seed of the 24-node search (3 h) on board C, until about 07:15 on
2027-01-01; then confirmation on rebuilt bitstreams. Nothing to decide.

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
**How:** `evolve_res.py <out> --board C --task equal --snr 24 --nodes 48 --trials 1000 --hours 6`. The networks get
four input channels (the sample's bits); the score is −log10 of the symbol error rate.
**Decision:** none needed for board C (the user's standing instruction is to continue there); planned as the next
run on C after item 29 unless the user prefers step 7.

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
**Status:** coded and tested on simulated boards. **Decision:** none for board C; a candidate for the run after
item 29 instead of step 4.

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
**Still to do, on the chip:** (1) calibration — `xres.py chain <out> --variant v1`: is one hop one sample, and how
far does a chain stay in step? The wires between nodes are longer than inside a `design5` delay line; the number of
buffers per node (`pad`) may need changing. (2) A search: `evolve_res.py <out> --vrc v1 --hours 2` against the
same two hours of the build-based search (per candidate: about 12 s instead of about 16; with fewer input sequences
per measurement the gap grows, because no build has to keep up). (3) The same bitstream on other boards.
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
1. 2027-01-01 morning: analyse item 29's searches; confirm winners (first hardware run of `measure_res.py`).
2. 2027-01-01 on board C: step 4 (evolve an equaliser) or step 7 (the map) — six to eight hours.
3. 2027-01-02 evening, when item 25 ends: step 2 (transfer test, 10 minutes, all boards), then step 3 overnight.
4. Then, by interest: step 5 (drift), step 12 (one bitstream), step 13 (bgm mode).
