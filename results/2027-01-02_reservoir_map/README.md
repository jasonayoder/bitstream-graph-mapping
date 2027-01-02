# A map of 24-node reservoirs, memory against nonlinear processing: 90 cells filled, while the plain search had reached further in the middle (2027-01-02)

**Question.** The earlier searches kept one winner: the network with the highest total processing capacity. But a
reservoir can be good in different ways. It can mostly remember its input, or mostly combine several past input bits.
Which mixes of the two can a network of 24 unclocked logic nodes on this chip have, and where does more of one cost
the other? WORKLOG item 31, roadmap step 7 (`pulse_decay/RESERVOIR_ROADMAP.md`).

**Setup.** Board C through iCEFARM, production `clocked-digital-stream` firmware; `pulse_decay/evolve_res.py --qd`
for 8 hours from a frozen copy of the code (`start_item31.sh`), 2027-01-01 19:52 to 2027-01-02 03:52: 2,196
measurements of 2,075 networks, 37 health checks passed, no failed measurement. The method is MAP-Elites, as in the
project's oscillator studies: every measured network is sorted into a cell by two numbers, both rounded down —
**memory** (capacity of order 1: how well a linear readout of the 24 nodes at one moment gives back single input bits
of the last eight steps) and **nonlinear processing** (capacity of orders 2 to 4: the same for the parity of two,
three or four of those bits). Their sum is the strict processing capacity of the earlier searches, at most 24. Every
cell keeps its best network, and new networks are mutated copies of the holders of any cell, drawn alike. The start
was twelve random networks. Afterwards (08:24–08:33, health check passed) nine networks were rebuilt and measured
five more times with fresh inputs (`measure_res.py`): the network of the highest cell at every memory value, and one
more of the best four (e1457: 18.02).

## Result
![Map of the best network in every cell. Horizontal: memory capacity 0 to 7; vertical: nonlinear capacity 0 to 14; the number in a cell is the total capacity of its best network, from 2 at the bottom left to 18. The highest filled cell per memory value from 0 to 7 is 4, 8, 14, 13, 13, 11, 11, 10; the cells whose total rounds to 18 are at memory 4 with nonlinear 12 and 13 and at memory 6 with nonlinear 10 and 11](map_map.png)

| Memory (order 1) | Highest cell of nonlinear processing (orders 2–4) | Its network | Total in five fresh measurements: mean (range) | By order 1 / 2 / 3 / 4 | Samples that differ when an input is repeated |
|---|---|---|---|---|---|
| 0–1 | 4–5 | e0582 | 5.52 (5.47–5.55) | 0.9 / 4.1 / 0.3 / 0.1 | 16.3 % |
| 1–2 | 8–9 | e1213 | 10.99 (10.98–11.00) | 2.0 / 8.5 / 0.0 / 0.5 | 0.02 % |
| 2–3 | 14–15 | e2067 | 16.77 (16.62–16.86) | 2.7 / 8.0 / 4.7 / 1.3 | 0.37 % |
| 3–4 | 13–14 | e2047 | 17.34 (17.29–17.39) | 3.5 / 8.8 / 2.7 / 2.3 | 0.13 % |
| 4–5 | 13–14 | e1823 | 17.87 (17.81–17.97) | 5.0 / 7.0 / 4.7 / 1.3 | 0.14 % |
| 5–6 | 11–12 | e1781 | 17.02 (16.97–17.06) | 5.7 / 7.9 / 2.7 / 0.7 | 0.09 % |
| 6–7 | 11–12 | e2032 | 18.09 (18.04–18.12) | 6.3 / 7.4 / 4.1 / 0.2 | 0.04 % |
| 7–8 | 10–11 | e1999 | 17.37 (17.33–17.41) | 7.1 / 6.4 / 2.8 / 1.2 | 0.05 % |

The map against the two plain searches over the same kind of network (24 nodes, built one by one; they only looked at
the total): highest nonlinear capacity that any measured network had, per memory value.

| Memory (rounded down) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Map (2,196 measurements) | **4.5** | **9.0** | **14.1** | 13.8 | 13.0 | 11.4 | 11.7 | 10.3 |
| [Plain search, first](../2026-12-31_reservoir_search/README.md) (687) | 1.4 | 4.7 | 6.7 | 10.5 | 13.4 | 13.8 | 13.5 | – |
| [Plain search, seed 2](../2027-01-01_reservoir_search_2/README.md) (748) | 0.2 | 5.7 | 13.5 | **15.6** | **15.4** | **15.3** | **14.7** | **12.6** |

- **Up to a memory of about 3 the two abilities grow together; beyond it one costs the other.** The highest nonlinear
  cell rises from 4 to 14 and then falls slowly to 10, while the total stays at 17 to 18.
- **The edge of the map is not the limit of the chip.** The plain search with seed 2 had passed networks 1.8 to 3.9
  above the map's edge at every memory value from 3 to 7, with a third of the measurements. The map is ahead only at
  memory 0 to 2. Its best total after 748 measurements was 16.5, that of the plain search 20.8.
- **What the networks are made of does not tell them apart.** From memory 1 upwards every network along the edge has 6
  to 8 input nodes, 1 to 3 copy nodes, 21 to 23 AND/OR-type nodes, no XOR and 14 to 17 nodes in feedback loops. What
  makes one a memory network and another a nonlinear one is the wiring, not these counts. Only e0582 (memory below 1)
  differs: 6 copies, 3 XOR, 20 nodes in loops, much like the random start (3.4, 1.7, 19.6).
- **Good networks repeat themselves, poor ones often do not.** Every 20th input sequence is sent twice. The two
  recordings differ in more than 1 % of the samples in 72 % of the measurements with a capacity below 4, in 35 %
  between 4 and 12, in 0.7 % between 12 and 16 and in none above 16. e0582 is an unrepeatable one in every measurement
  (16–17 %), although its capacity hardly moves: a property of the network, not a fault of the run.

![All 2,196 measurements as dots, spread between 0 and 18 during the whole run. Best network so far (line): about 7 after 25 measurements, 14 after 100, 15 after 200, 17.4 after about 870, 18.0 from about 1,540 to the end. The twelve random start networks lie between 1.7 and 7.2; the limit is 24](map.png)

**Conclusion.** Networks of 24 unclocked nodes on this chip cover the range from almost no memory to a memory of about
seven input bits, and from a memory of 3 on they reach a total of 17 to 18 of 24 in very different mixes. A map is the
right tool for this overview, or when a task needs an unusual mix; for the highest total the plain search is better.
**Limits:** one board (C), one run, one set of start networks; only 121 of the 2,196 measurements were repeats, so some
cells rest on a single one; and the links of these networks take about 3 ns longer than the one or two input bits
they are meant to take (WORKLOG item 33), so the map belongs to this way of building them. Journal
[46](../../docs/history/46_RESERVOIR_MAP_AND_CONFIGURABLE_SEARCH_2.md).

## Files
| File | What |
|---|---|
| `map_map.png` | the map: one cell per combination of memory and nonlinear capacity, with the total of its best network (`analyze_evolve.py`) |
| `map.png` | every measurement in the order of the run, and the best network so far |
| `map.md` | the tables: progress, best four networks, line of descent, composition, repeat measurements, edge of the map |
| `map_log.jsonl` | every measurement: network, parent, mutations, capacity by order (strict and windowed), repeatability |
| `map_genomes.json.gz` | every network (sources, delays, functions, inputs) |
| `map_confirm.jsonl` | the 45 repeat measurements of the nine rebuilt networks (`measure_res.py`) |
